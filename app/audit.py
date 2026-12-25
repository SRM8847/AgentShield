import json
import logging
import os

from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Lock
from uuid import UUID

from app.metrics import record_gateway_event


REQUEST_ID = ContextVar(
    "audit_request_id",
    default=None
)

RUN_ID = ContextVar(
    "agent_run_id",
    default=None
)

COMPONENTS = {"gateway", "agent"}

EVENTS = {
    "http_request",
    "tool_outcome",
    "runtime_block",
    "approval_outcome",
    "authorization_decision"
}

ROLES = {"viewer", "admin", "approver"}

SUBJECTS = ROLES | {
    "agent-viewer",
    "agent-admin"
}

TOOLS = {
    "get_service_status",
    "list_services",
    "simulate_service_restart",
    "search_documents"
}

OUTCOMES = {
    "ok",
    "denied",
    "approval_required",
    "approved",
    "consumed",
    "pending",
    "error",
    "incomplete"
}

REASONS = {
    "unauthenticated",
    "unknown_tool",
    "invalid_arguments",
    "invalid_request",
    "insufficient_permissions",
    "approval_not_configured",
    "approval_unavailable",
    "invalid_approval_response",
    "approval_request_unconfirmed",
    "approval_boundary_reached",
    "policy_unavailable",
    "gateway_error",
    "gateway_unavailable",
    "retrieval_unavailable",
    "prompt_injection_detected",
    "sensitive_data_in_query",
    "dlp_unavailable",
    "duplicate_tool_request",
    "duplicate_boundary_reached",
    "tool_budget_exceeded",
    "model_budget_exceeded",
    "prompt_size_limit",
    "rate_limit_exceeded",
    "rate_limit_boundary_reached",
    "request_body_too_large",
    "request_body_timeout",
    "invalid_request_body",
    "gateway_concurrency_limit",
    "model_transport_error"
}

ROUTES = {
    "health",
    "tool_catalog",
    "tool_execution",
    "approval_creation",
    "approval_review",
    "approval_decision",
    "approval_execution",
    "other"
}

METHODS = {
    "GET",
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
    "HEAD",
    "OPTIONS"
}

EVENTS.update({
    "authentication",
    "security_screening"
})

REASONS.update({
    "authorized",
    "authentication_unavailable",
    "approval_granted",
    "approval_rejected",
    "approval_store_unavailable",
    "approval_not_executable",
    "approval_not_pending_or_expired",
    "approval_not_found",
    "self_approval_forbidden",
    "invalid_approver",
    "approved_execution_failed"
})

ACTIONS = {
    "tool_request",
    "approval_request",
    "approval_review",
    "approval_decide",
    "approval_consume",
    "approval_execute"
}


_loggers = {}

_logger_lock = Lock()


class PrivateRotatingFileHandler(RotatingFileHandler):

    def _open(self):

        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_APPEND
            | os.O_NOFOLLOW
        )

        descriptor = os.open(
            self.baseFilename,
            flags,
            0o600
        )

        os.fchmod(descriptor, 0o600)

        return os.fdopen(
            descriptor,
            "a",
            encoding="utf-8"
        )


def get_logger(component):

    directory = Path(
        os.environ.get(
            "AGENTSHIELD_AUDIT_DIR",
            str(
                Path.home()
                / ".local"
                / "state"
                / "agentshield"
            )
        )
    )

    key = (component, str(directory))

    with _logger_lock:

        if key in _loggers:

            return _loggers[key]

        directory.mkdir(
            mode=0o700,
            parents=True,
            exist_ok=True
        )

        path = directory / f"audit-{component}.jsonl"

        logger = logging.Logger(
            f"agentshield.audit.{component}"
        )

        logger.setLevel(logging.INFO)
        logger.propagate = False

        handler = PrivateRotatingFileHandler(
            path,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
            delay=True
        )

        handler.setFormatter(
            logging.Formatter("%(message)s")
        )

        logger.addHandler(handler)

        _loggers[key] = logger

        return logger


def valid_uuid(value):

    if not isinstance(value, str):

        return None

    try:

        return str(UUID(value))

    except (ValueError, TypeError):

        return None


def _write_event(component, record):

    get_logger(component).info(
        json.dumps(
            record,
            separators=(",", ":"),
            ensure_ascii=True
        )
    )


def audit_event(component, event, **fields):

    if component not in COMPONENTS:

        return

    if event not in EVENTS:

        return

    record = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "component": component,
        "event": event
    }

    request_id = valid_uuid(REQUEST_ID.get())
    run_id = valid_uuid(RUN_ID.get())

    if request_id:

        record["request_id"] = request_id

    if run_id:

        record["run_id"] = run_id

    approval_id = valid_uuid(
        fields.get("approval_id")
    )

    if approval_id:

        record["approval_id"] = approval_id

    allowed_values = {
        "subject": SUBJECTS,
        "requester": ROLES,
        "action": ACTIONS,

        "role": ROLES,
        "tool": TOOLS,
        "outcome": OUTCOMES,
        "reason": REASONS,
        "route": ROUTES,
        "method": METHODS
    }

    for field, permitted in allowed_values.items():

        value = fields.get(field)

        if isinstance(value, str) and value in permitted:

            record[field] = value

    for field in ("status_code", "duration_ms"):

        value = fields.get(field)

        if type(value) is int and value >= 0:

            record[field] = value

    record_gateway_event(record)

    try:

        _write_event(component, record)

    except (OSError, ValueError):

        logging.getLogger(
            "agentshield"
        ).error("Security audit logging unavailable.")


def audit_policy_decision(
    principal,
    spec,
    decision,
    action="tool_request",
    requester=None,
    approval_id=None
):

    audit_event(
        "gateway",
        "authorization_decision",
        subject=principal.subject,
        role=principal.role,
        tool=spec.name,
        action=action,
        requester=requester,
        approval_id=approval_id,
        outcome="ok" if decision.allow else "denied",
        reason=decision.reason
    )
