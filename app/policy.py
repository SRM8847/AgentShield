from dataclasses import dataclass

import httpx

from app.auth import Principal
from app.registry import ToolSpec


OPA_URL = (
    "http://127.0.0.1:8181"
    "/v1/data/agentshield/authz/decision"
)


@dataclass(frozen=True)
class PolicyDecision:

    allow: bool
    reason: str
    available: bool = True


def unavailable_decision() -> PolicyDecision:

    return PolicyDecision(
        allow=False,
        reason="policy_unavailable",
        available=False
    )


def evaluate_policy(
    principal: Principal,
    spec: ToolSpec,
    *,
    action: str = "tool_request",
    requester: str | None = None
) -> PolicyDecision:

    valid_actions = {
        "tool_request",
        "approval_request",
        "approval_review",
        "approval_decide",
        "approval_execute"
    }

    if action not in valid_actions:
        return unavailable_decision()

    if action != "tool_request":
        if not isinstance(requester, str) or not requester.strip():
            return unavailable_decision()

    payload = {
        "input": {
            "subject": {
                "id": principal.subject,
                "role": principal.role
            },
            "tool": {
                "name": spec.name,
                "permission": spec.permission,
                "risk": spec.risk,
                "approval_required": spec.approval_required
            }
        }
    }

    if action != "tool_request":
        payload["input"]["action"] = action
        payload["input"]["approval"] = {
            "requester": requester
        }

    try:

        response = httpx.post(
            OPA_URL,
            json=payload,
            timeout=2.0,
            trust_env=False,
            follow_redirects=False
        )

        response.raise_for_status()

        body = response.json()

        if not isinstance(body, dict):
            return unavailable_decision()

        result = body.get("result")

        if not isinstance(result, dict):
            return unavailable_decision()

        allow = result.get("allow")
        reason = result.get("reason")

        if type(allow) is not bool:
            return unavailable_decision()

        if allow and reason != "authorized":
            return unavailable_decision()

        if not allow and reason not in (
            "insufficient_permissions",
            "approval_not_configured"
        ):
            return unavailable_decision()

        return PolicyDecision(
            allow=allow,
            reason=reason
        )

    except (httpx.HTTPError, ValueError):

        return unavailable_decision()
