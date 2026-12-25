import asyncio
import json
import unittest

from unittest.mock import patch

import httpx

from fastapi.testclient import TestClient

from langchain_core.messages import HumanMessage

from app.gateway import app
from app.agent import call_model

from app.request_guard import (
    RequestProtectionMiddleware,
)


async def echo_application(scope, receive, send):

    message = await receive()

    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": []
    })

    await send({
        "type": "http.response.body",
        "body": message["body"]
    })


class TestRequestProtection(unittest.IsolatedAsyncioTestCase):

    async def call_guard(
        self,
        guard,
        chunks,
        headers=None
    ):

        sent = []

        messages = [
            {
                "type": "http.request",
                "body": chunk,
                "more_body": index < len(chunks) - 1
            }
            for index, chunk in enumerate(chunks)
        ]

        async def receive():

            return messages.pop(0)

        async def send(message):

            sent.append(message)

        await guard(
            {
                "type": "http",
                "headers": headers or []
            },
            receive,
            send
        )

        return sent

    async def test_normal_request_passes(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10
        )

        result = await self.call_guard(
            guard,
            [b"hello"]
        )

        self.assertEqual(result[0]["status"], 200)
        self.assertEqual(result[1]["body"], b"hello")

    async def test_body_at_limit_allowed(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10
        )

        result = await self.call_guard(
            guard,
            [b"x" * 10]
        )

        self.assertEqual(result[0]["status"], 200)

    async def test_declared_oversized_body(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10
        )

        result = await self.call_guard(
            guard,
            [b"hello"],
            headers=[(b"content-length", b"100")]
        )

        self.assertEqual(result[0]["status"], 413)

    async def test_chunked_body_over_limit(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10
        )

        result = await self.call_guard(
            guard,
            [b"x" * 6, b"x" * 6]
        )

        self.assertEqual(result[0]["status"], 413)

    async def test_false_content_length(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10
        )

        result = await self.call_guard(
            guard,
            [b"hello"],
            headers=[(b"content-length", b"2")]
        )

        self.assertEqual(result[0]["status"], 400)

    async def test_duplicate_content_length_rejected(self):

        guard = RequestProtectionMiddleware(
            echo_application
        )

        result = await self.call_guard(
            guard,
            [b"hello"],
            headers=[
                (b"content-length", b"5"),
                (b"content-length", b"6")
            ]
        )

        self.assertEqual(result[0]["status"], 400)

    async def test_concurrency_limit(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_inflight=1
        )

        guard.slots.acquire()

        try:

            result = await self.call_guard(
                guard,
                [b"hello"]
            )

            self.assertEqual(
                result[0]["status"],
                503
            )

        finally:

            guard.slots.release()

    async def test_slot_released_after_rejection(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            max_body_bytes=10,
            max_inflight=1
        )

        first = await self.call_guard(
            guard,
            [b"x" * 20]
        )

        second = await self.call_guard(
            guard,
            [b"hello"]
        )

        self.assertEqual(first[0]["status"], 413)
        self.assertEqual(second[0]["status"], 200)

    async def test_slow_body_timeout(self):

        guard = RequestProtectionMiddleware(
            echo_application,
            body_timeout=0.01
        )

        sent = []

        async def receive():

            await asyncio.sleep(0.1)

            return {
                "type": "http.request",
                "body": b"hello",
                "more_body": False
            }

        async def send(message):

            sent.append(message)

        await guard(
            {"type": "http", "headers": []},
            receive,
            send
        )

        self.assertEqual(
            sent[0]["status"],
            408
        )


class TestRequestGuardIntegration(unittest.TestCase):

    def test_gateway_rejects_oversized_request(self):

        with TestClient(app) as client:

            response = client.post(
                "/v1/tools/execute",
                content=b"x" * 20000
            )

        self.assertEqual(response.status_code, 413)

        self.assertEqual(
            response.json()["reason"],
            "request_body_too_large"
        )

    def test_health_remains_available(self):

        with TestClient(app) as client:

            response = client.get("/health")

        self.assertEqual(response.status_code, 200)

    @patch(
        "app.agent.redact_message_content",
        side_effect=lambda value: value
    )
    @patch("app.agent.get_model_with_tools")
    def test_model_timeout_handled(self, model, redact):

        model.return_value.invoke.side_effect = (
            httpx.ReadTimeout("Model timed out")
        )

        result = call_model({
            "messages": [
                HumanMessage(content="Check service status.")
            ]
        })

        self.assertIn(
            "timed out",
            result["messages"][0].content
        )

        model.return_value.invoke.assert_called_once()


if __name__ == "__main__":
    unittest.main()
