import asyncio

from threading import BoundedSemaphore

from fastapi.responses import JSONResponse
from app.audit import audit_event


class RequestTooLarge(Exception):
    pass


class InvalidRequestBody(Exception):
    pass


class RequestProtectionMiddleware:

    def __init__(
        self,
        app,
        max_body_bytes: int = 16384,
        max_inflight: int = 8,
        body_timeout: float = 5.0
    ):

        self.app = app
        self.max_body_bytes = max_body_bytes
        self.body_timeout = body_timeout

        self.slots = BoundedSemaphore(max_inflight)

    async def reject(
        self,
        scope,
        receive,
        send,
        status_code,
        reason
    ):

        audit_event(
            "gateway",
            "runtime_block",
            outcome="denied",
            reason=reason,
            status_code=status_code
        )

        response = JSONResponse(
            status_code=status_code,
            content={
                "status": "denied",
                "reason": reason
            }
        )

        await response(scope, receive, send)

    def content_length(self, scope):

        lengths = [
            value
            for key, value in scope.get("headers", [])
            if key.lower() == b"content-length"
        ]

        if not lengths:

            return None

        if len(lengths) != 1:

            raise InvalidRequestBody()

        if not lengths[0].isdigit():

            raise InvalidRequestBody()

        # Avoid processing excessively long length values.

        if len(lengths[0]) > 20:

            raise RequestTooLarge()

        value = int(lengths[0])

        if value > self.max_body_bytes:

            raise RequestTooLarge()

        return value

    async def read_body(self, receive):

        body = bytearray()

        while True:

            message = await receive()

            if message["type"] == "http.disconnect":

                return None

            if message["type"] != "http.request":

                raise InvalidRequestBody()

            chunk = message.get("body", b"")

            if len(body) + len(chunk) > self.max_body_bytes:

                raise RequestTooLarge()

            body.extend(chunk)

            if not message.get("more_body", False):

                return bytes(body)

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":

            await self.app(scope, receive, send)

            return

        acquired = self.slots.acquire(blocking=False)

        if not acquired:

            await self.reject(
                scope,
                receive,
                send,
                503,
                "gateway_concurrency_limit"
            )

            return

        try:

            declared_length = self.content_length(scope)

            try:

                body = await asyncio.wait_for(
                    self.read_body(receive),
                    timeout=self.body_timeout
                )

            except asyncio.TimeoutError:

                await self.reject(
                    scope,
                    receive,
                    send,
                    408,
                    "request_body_timeout"
                )

                return

            if body is None:

                return

            if (
                declared_length is not None
                and declared_length != len(body)
            ):

                raise InvalidRequestBody()

            delivered = False

            async def replay_receive():

                nonlocal delivered

                if not delivered:

                    delivered = True

                    return {
                        "type": "http.request",
                        "body": body,
                        "more_body": False
                    }

                return await receive()

            await self.app(
                scope,
                replay_receive,
                send
            )

        except RequestTooLarge:

            await self.reject(
                scope,
                receive,
                send,
                413,
                "request_body_too_large"
            )

        except InvalidRequestBody:

            await self.reject(
                scope,
                receive,
                send,
                400,
                "invalid_request_body"
            )

        finally:

            self.slots.release()
