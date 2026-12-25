import os
import unittest

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app.approvals import ApprovalStore


@unittest.skipUnless(
    os.environ.get("AGENTSHIELD_EPHEMERAL_CI") == "1",
    "Requires a disposable PostgreSQL CI database.",
)
class TestApprovalConcurrency(unittest.TestCase):

    def test_only_one_concurrent_consumer_succeeds(self):

        store = ApprovalStore()

        arguments = {
            "service_name": "authentication",
        }

        tool = "simulate_service_restart"

        request = store.create_request(
            "admin",
            tool,
            arguments,
        )

        approval_id = request["approval_id"]

        self.assertTrue(
            store.decide(
                approval_id,
                "approver",
                True,
            )
        )

        barrier = Barrier(2)

        def consume():

            independent_store = ApprovalStore()

            barrier.wait(timeout=5)

            return independent_store.consume(
                approval_id,
                "admin",
                tool,
                arguments,
            )

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            first = executor.submit(consume)

            second = executor.submit(consume)

            results = [
                first.result(timeout=10),
                second.result(timeout=10),
            ]

        self.assertEqual(
            sorted(results),
            [False, True],
        )

        self.assertFalse(
            store.consume(
                approval_id,
                "admin",
                tool,
                arguments,
            )
        )


if __name__ == "__main__":

    unittest.main()
