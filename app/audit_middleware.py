import re
import time

from uuid import uuid4

from app.audit import (
    REQUEST_ID,
    audit_event,
)


def route_category(path):

    static_routes = {
        "/health": "health",
        "/v1/tools": "tool_catalog",
        "/v1/tools/execute": "tool_execution",
        "/v1/approvals": "approval_creation"
    }

    if path in static_routes:

        return static_routes[path]

    match = re.fullmatch(
        r"/v1/approvals/[^/]+(?:/(decision|execute))?",
        path
    )

    if match:

        action = match.group(1)

        if action == "decision":

            return "approval_decision"

        if action == "execute":

            return "approval_execution"

        return "approval_review"

    return "other"


class AuditMiddleware:

    def __init__(self, app):

        self.app = app

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] != "http"
            or scope.get("path") == "/metrics"
        ):

            await self.app(scope, receive, send)

            return

        request_id = str(uuid4())

        token = REQUEST_ID.set(request_id)

        started = time.monotonic()

        status_code = None

        completed = False

        async def audit_send(message):

            nonlocal status_code, completed

            if message["type"] == "http.response.start":

                status_code = message["status"]

                headers = [
                    (key, value)
                    for key, value in message.get(
                        "headers", []
                    )
                    if key.lower() != b"x-request-id"
                ]

                headers.append((
                    b"x-request-id",
                    request_id.encode("ascii")
                ))

                message = {
                    **message,
                    "headers": headers
                }

            await send(message)

            if (
                message["type"] == "http.response.body"
                and not message.get("more_body", False)
            ):

                completed = True

        try:

            await self.app(
                scope,
                receive,
                audit_send
            )

        finally:

            duration = int(
                (time.monotonic() - started) * 1000
            )

            state = scope.get("state", {})

            if not completed:

                outcome = "incomplete"

            elif status_code is not None and status_code >= 500:

                outcome = "error"

            elif status_code is not None and status_code >= 400:

                outcome = "denied"

            else:

                outcome = "ok"

            try:

                audit_event(
                    "gateway",
                    "http_request",
                    subject=state.get("audit_subject"),
                    role=state.get("audit_role"),
                    method=scope.get("method"),
                    route=route_category(
                        scope.get("path", "")
                    ),
                    status_code=status_code,
                    duration_ms=duration,
                    outcome=outcome
                )

            finally:

                REQUEST_ID.reset(token)
