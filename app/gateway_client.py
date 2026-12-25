import os

import httpx
from app.config import SETTINGS

from app.approval_protocol import validate_pending_approval


GATEWAY_URL = SETTINGS.gateway_url


def auth_headers():

    token = os.environ.get("AGENTSHIELD_TOKEN")

    if not token:
        return {}

    return {"Authorization": f"Bearer {token}"}


def fetch_tool_schemas() -> list[dict]:

    try:
        with httpx.Client(
            base_url=GATEWAY_URL,
            timeout=5.0,
            trust_env=False,
            headers=auth_headers()
        ) as client:

            response = client.get("/v1/tools")

            response.raise_for_status()

            tools = response.json()["tools"]

            if not isinstance(tools, list):
                raise ValueError("Invalid tool catalog.")

            return tools

    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise RuntimeError(
            "AgentShield tool catalog is unavailable."
        ) from exc


def request_remote_approval(
    name: str,
    arguments: dict
) -> dict:

    try:

        with httpx.Client(
            base_url=GATEWAY_URL,
            timeout=httpx.Timeout(30.0, connect=2.0),
            trust_env=False,
            headers=auth_headers()
        ) as client:

            response = client.post(
                "/v1/approvals",
                json={
                    "tool_name": name,
                    "arguments": arguments
                }
            )

            if response.status_code == 201:

                result = validate_pending_approval(
                    response.json()
                )

                if result is not None:
                    return result

                return {
                    "status": "denied",
                    "reason": "invalid_approval_response"
                }

            reasons = {
                401: "unauthenticated",
                403: "insufficient_permissions",
                422: "invalid_arguments",
                429: "rate_limit_exceeded",
                503: "approval_unavailable"
            }

            return {
                "status": "denied",
                "reason": reasons.get(
                    response.status_code,
                    "gateway_error"
                )
            }

    except (httpx.HTTPError, ValueError):

        return {
            "status": "denied",
            "reason": "approval_request_unconfirmed"
        }


def execute_remote_tool(
    name: str,
    arguments: dict
) -> dict:

    if name == "simulate_service_restart":

        return request_remote_approval(
            name,
            arguments
        )


    try:
        with httpx.Client(
            base_url=GATEWAY_URL,
            timeout=httpx.Timeout(30.0, connect=2.0),
            trust_env=False,
            headers=auth_headers()
        ) as client:

            response = client.post(
                "/v1/tools/execute",
                json={
                    "tool_name": name,
                    "arguments": arguments
                }
            )

            if response.status_code == 429:

                return {
                    "status": "denied",
                    "reason": "rate_limit_exceeded"
                }

            if response.status_code == 401:
                return {
                    "status": "denied",
                    "reason": "unauthenticated"
                }

            if response.status_code in (
                200, 403, 404, 422, 503
            ):
                result = response.json()

                if (
                    isinstance(result, dict)
                    and result.get("status") in ("ok", "denied")
                ):
                    return result

            return {
                "status": "denied",
                "reason": "gateway_error"
            }

    except (httpx.HTTPError, ValueError):

        return {
            "status": "denied",
            "reason": "gateway_unavailable"
        }
