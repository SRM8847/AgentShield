from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from pydantic import BaseModel, ConfigDict, Field

from app.auth import Principal, require_principal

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


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "agentshield"
    }


@app.get("/v1/tools")
def get_tools(
    principal: Principal = Depends(require_principal)
):

    return {
        "tools": tool_schemas()
    }


@app.post("/v1/tools/execute")
def execute_tool(
    request: ToolExecutionRequest,
    principal: Principal = Depends(require_principal)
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

    if spec.permission not in principal.permissions:
        return JSONResponse(
            status_code=403,
            content={
                "status": "denied",
                "reason": "insufficient_permissions"
            }
        )

    # Sensitive operations remain blocked until approval
    # enforcement is implemented.
    if spec.risk != "low" or spec.approval_required:
        return JSONResponse(
            status_code=403,
            content={
                "status": "denied",
                "reason": "approval_not_configured"
            }
        )

    result = dispatch_tool(
        name=request.tool_name,
        arguments=request.arguments
    )

    if result["status"] == "denied":
        return JSONResponse(
            status_code=422,
            content=result
        )

    return result
