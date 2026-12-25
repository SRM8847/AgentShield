import logging

from uuid import UUID

import psycopg

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
)

from app.auth import (
    Principal,
    require_principal,
    DEMO_SUBJECTS,
    AGENT_SUBJECTS,
    APPROVAL_REQUESTERS,
)

from app.approvals import ApprovalStore
from app.policy import evaluate_policy

from app.audit import (
    audit_event,
    audit_policy_decision,
)

from app.rate_limit import rate_limited
from app.registry import TOOL_REGISTRY, dispatch_tool


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/v1/approvals",
    tags=["Human Approvals"]
)

store = ApprovalStore()

APPROVAL_TOOL = "simulate_service_restart"


class ApprovalRequest(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    tool_name: str
    arguments: dict


class ApprovalDecision(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )

    approve: bool


class ExecutionRequest(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )


def require_role(
    principal: Principal,
    roles: set[str]
):

    if principal.role not in roles:

        raise HTTPException(
            status_code=403,
            detail="insufficient_permissions"
        )


def require_human(principal: Principal):

    if principal.subject in AGENT_SUBJECTS:

        raise HTTPException(
            status_code=403,
            detail="human_identity_required"
        )


def get_approval_spec(tool_name: str):

    spec = TOOL_REGISTRY.get(tool_name)

    if (
        tool_name != APPROVAL_TOOL
        or spec is None
        or not spec.approval_required
        or spec.risk == "low"
    ):

        raise HTTPException(
            status_code=422,
            detail="unsupported_approval_operation"
        )

    return spec


def authorize(
    principal: Principal,
    spec,
    action: str,
    requester: str
):

    decision = evaluate_policy(
        principal,
        spec,
        action=action,
        requester=requester
    )

    audit_policy_decision(
        principal,
        spec,
        decision,
        action=action,
        requester=requester
    )

    if not decision.available:

        raise HTTPException(
            status_code=503,
            detail="policy_unavailable"
        )

    if not decision.allow:

        raise HTTPException(
            status_code=403,
            detail="insufficient_permissions"
        )


def database_call(function, *args, **kwargs):

    try:

        return function(*args, **kwargs)

    except (psycopg.Error, OSError):

        logger.error("Approval database operation failed.")

        raise HTTPException(
            status_code=503,
            detail="approval_store_unavailable"
        ) from None


def load_approval(approval_id: UUID):

    record = database_call(
        store.get_request,
        str(approval_id)
    )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="approval_not_found"
        )

    return record


def require_owner(
    record: dict,
    principal: Principal
):

    if record["requester"] != principal.subject:

        raise HTTPException(
            status_code=404,
            detail="approval_not_found"
        )


@router.post("", status_code=201)
def create_approval(
    request: ApprovalRequest,
    principal: Principal = Depends(rate_limited("approval_create"))
):

    require_role(principal, {"admin"})

    requester = APPROVAL_REQUESTERS.get(
        principal.subject
    )

    if requester is None:

        raise HTTPException(
            status_code=403,
            detail="insufficient_permissions"
        )


    spec = get_approval_spec(request.tool_name)

    try:

        arguments = spec.schema.model_validate(
            request.arguments
        ).model_dump()

    except ValidationError:

        raise HTTPException(
            status_code=422,
            detail="invalid_arguments"
        )

    authorize(
        principal,
        spec,
        "approval_request",
        requester
    )

    record = database_call(
        store.create_request,
        requester,
        spec.name,
        arguments
    )

    audit_event(
        "gateway",
        "approval_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        requester=requester,
        action="approval_request",
        approval_id=record["approval_id"],
        outcome="pending"
    )

    return {
        "status": "approval_required",
        "approval": record
    }


@router.get("/{approval_id}")
def review_approval(
    approval_id: UUID,
    principal: Principal = Depends(rate_limited("approval_review"))
):

    require_human(principal)

    require_role(principal, {"admin", "approver"})

    record = load_approval(approval_id)

    if principal.role == "admin":

        require_owner(record, principal)

    elif record["requester"] == principal.subject:

        raise HTTPException(
            status_code=403,
            detail="self_approval_forbidden"
        )

    spec = get_approval_spec(record["tool_name"])

    authorize(
        principal,
        spec,
        "approval_review",
        record["requester"]
    )

    audit_event(
        "gateway",
        "approval_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        requester=record["requester"],
        action="approval_review",
        approval_id=str(approval_id),
        outcome="ok"
    )

    return {
        "status": "ok",
        "approval": record
    }


@router.post("/{approval_id}/decision")
def decide_approval(
    approval_id: UUID,
    request: ApprovalDecision,
    principal: Principal = Depends(rate_limited("approval_action"))
):

    require_human(principal)

    require_role(principal, {"approver"})

    record = load_approval(approval_id)

    if record["requester"] == principal.subject:

        raise HTTPException(
            status_code=403,
            detail="self_approval_forbidden"
        )

    spec = get_approval_spec(record["tool_name"])

    authorize(
        principal,
        spec,
        "approval_decide",
        record["requester"]
    )

    success = database_call(
        store.decide,
        str(approval_id),
        principal.subject,
        request.approve
    )

    if not success:

        raise HTTPException(
            status_code=409,
            detail="approval_not_pending_or_expired"
        )

    audit_event(
        "gateway",
        "approval_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        requester=record["requester"],
        action="approval_decide",
        approval_id=str(approval_id),
        outcome="approved" if request.approve else "denied",
        reason="approval_granted" if request.approve else "approval_rejected"
    )

    return {
        "status": "approved" if request.approve else "denied",
        "approval_id": str(approval_id)
    }


@router.post("/{approval_id}/execute")
def execute_approved_operation(
    approval_id: UUID,
    request: ExecutionRequest | None = None,
    principal: Principal = Depends(rate_limited("approval_action"))
):

    require_human(principal)

    require_role(principal, {"admin"})

    record = load_approval(approval_id)

    require_owner(record, principal)

    if record["status"] != "approved":

        raise HTTPException(
            status_code=409,
            detail="approval_not_executable"
        )

    approver = record.get("decided_by")

    if (
        approver == principal.subject
        or DEMO_SUBJECTS.get(approver) != "approver"
    ):

        raise HTTPException(
            status_code=403,
            detail="invalid_approver"
        )

    spec = get_approval_spec(record["tool_name"])

    try:

        arguments = spec.schema.model_validate(
            record["arguments"]
        ).model_dump()

    except ValidationError:

        raise HTTPException(
            status_code=422,
            detail="invalid_approved_arguments"
        )

    # Never replace the approved operation with
    # arguments from a new user or model request.

    if arguments != record["arguments"]:

        raise HTTPException(
            status_code=409,
            detail="approved_arguments_mismatch"
        )

    # Recheck current permissions before consumption.

    authorize(
        principal,
        spec,
        "approval_execute",
        record["requester"]
    )

    # Atomic database operation prevents reuse,
    # including concurrent execution attempts.

    consumed = database_call(
        store.consume,
        str(approval_id),
        principal.subject,
        spec.name,
        arguments
    )

    if not consumed:

        audit_event(
            "gateway",
            "approval_outcome",
            subject=principal.subject,
            role=principal.role,
            tool=spec.name,
            action="approval_consume",
            approval_id=str(approval_id),
            outcome="denied",
            reason="approval_not_executable"
        )


        raise HTTPException(
            status_code=409,
            detail="approval_not_executable"
        )

    audit_event(
        "gateway",
        "approval_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        requester=record["requester"],
        action="approval_consume",
        approval_id=str(approval_id),
        outcome="consumed"
    )

    # The approval is consumed before execution.
    # Never automatically retry a failed operation.

    try:

        result = dispatch_tool(
            name=spec.name,
            arguments=arguments,
            principal=principal
        )

    except Exception:

        logger.error("Approved tool execution failed.")

        audit_event(
            "gateway",
            "approval_outcome",
            subject=principal.subject,
            role=principal.role,
            tool=spec.name,
            action="approval_execute",
            approval_id=str(approval_id),
            outcome="error",
            reason="approved_execution_failed"
        )


        raise HTTPException(
            status_code=500,
            detail="approved_execution_failed"
        ) from None

    audit_event(
        "gateway",
        "approval_outcome",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        requester=record["requester"],
        action="approval_execute",
        approval_id=str(approval_id),
        outcome="ok" if result.get("status") == "ok" else "error"
    )

    if result.get("status") != "ok":

        raise HTTPException(
            status_code=422,
            detail="approved_execution_failed"
        )

    return {
        "status": "ok",
        "approval_id": str(approval_id),
        "execution": result
    }
