from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse

from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST
from app.metrics import render_metrics

from fastapi.exceptions import RequestValidationError

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.auth import Principal, require_principal
from app.approval_api import router as approval_router
from app.policy import evaluate_policy

from app.audit import (
    audit_event,
    audit_policy_decision,
)

from app.rate_limit import rate_limited
from app.request_guard import RequestProtectionMiddleware
from app.audit_middleware import AuditMiddleware
from app.guardrails import screen_text
from app.dlp import DLPError, redact_text

from app.registry import (
    TOOL_REGISTRY,
    tool_schemas,
    dispatch_tool,
)


app = FastAPI(
    title="AgentShield Security Gateway",
    version="0.1.0",
    description="Controlled execution gateway for AI agents.",
)


app.include_router(approval_router)

app.add_middleware(
    RequestProtectionMiddleware,
    max_body_bytes=16384,
    max_inflight=8,
    body_timeout=5.0
)



app.add_middleware(AuditMiddleware)


class ToolExecutionRequest(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    tool_name: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[a-z][a-z0-9_]*$"
    )

    arguments: dict


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "status": "denied",
            "reason": "invalid_request"
        }
    )


@app.get("/metrics", include_in_schema=False)
def metrics_endpoint():

    return Response(
        content=render_metrics(),
        headers={
            "Content-Type": CONTENT_TYPE_LATEST
        }
    )


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "agentshield"
    }


@app.get("/v1/tools")
def get_tools(
    principal: Principal = Depends(rate_limited("catalog"))
):

    return {
        "tools": tool_schemas()
    }


@app.post("/v1/tools/execute")
def execute_tool(
    request: ToolExecutionRequest,
    principal: Principal = Depends(rate_limited("tools"))
):

    spec = TOOL_REGISTRY.get(request.tool_name)

    if spec is None:
        return JSONResponse(
            status_code=404,
            content={
                "status": "denied",
                "reason": "unknown_tool"
            }
        )

    try:
        arguments = spec.schema.model_validate(
            request.arguments
        ).model_dump()

    except ValidationError:
        return JSONResponse(
            status_code=422,
            content={
                "status": "denied",
                "reason": "invalid_arguments"
            }
        )

    if request.tool_name == "search_documents":

        screening = screen_text(arguments["query"])

        if screening.blocked:

            audit_event(
                "gateway",
                "security_screening",
                subject=principal.subject,
                role=principal.role,
                tool=spec.name,
                outcome="denied",
                reason="prompt_injection_detected"
            )

            return JSONResponse(
                status_code=403,
                content={
                    "status": "denied",
                    "reason": "prompt_injection_detected",
                    "findings": list(screening.findings)
                }
            )

    if request.tool_name == "search_documents":

        try:

            dlp_result = redact_text(
                arguments["query"]
            )

        except DLPError:

            audit_event(
                "gateway",
                "security_screening",
                subject=principal.subject,
                role=principal.role,
                tool=spec.name,
                outcome="denied",
                reason="dlp_unavailable"
            )


            return JSONResponse(
                status_code=503,
                content={
                    "status": "denied",
                    "reason": "dlp_unavailable"
                }
            )

        if dlp_result.count > 0:

            audit_event(
                "gateway",
                "security_screening",
                subject=principal.subject,
                role=principal.role,
                tool=spec.name,
                outcome="denied",
                reason="sensitive_data_in_query"
            )


            return JSONResponse(
                status_code=403,
                content={
                    "status": "denied",
                    "reason": "sensitive_data_in_query",
                    "categories": list(
                        dlp_result.categories
                    )
                }
            )

    decision = evaluate_policy(principal, spec)

    audit_policy_decision(
        principal,
        spec,
        decision
    )


    if not decision.available:
        return JSONResponse(
            status_code=503,
            content={
                "status": "denied",
                "reason": "policy_unavailable"
            }
        )

    if not decision.allow:
        return JSONResponse(
            status_code=403,
            content={
                "status": "denied",
                "reason": decision.reason
            }
        )

    # Defense in depth: sensitive actions remain disabled
    # until human approval enforcement is implemented.
    if spec.approval_required or spec.risk != "low":
        return JSONResponse(
            status_code=403,
            content={
                "status": "denied",
                "reason": "approval_not_configured"
            }
        )

    result = dispatch_tool(
        name=request.tool_name,
        arguments=arguments,
        principal=principal
    )

    audit_event(
        "gateway",
        "tool_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        outcome=result.get("status"),
        reason=result.get("reason")
    )

    if result.get("reason") == "retrieval_unavailable":
        return JSONResponse(
            status_code=503,
            content=result
        )

    if result["status"] == "denied":
        return JSONResponse(
            status_code=422,
            content=result
        )

    return result
