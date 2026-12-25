import time
import unittest

from contextlib import nullcontext

from app.approvals import (
    ApprovalStore,
    approval_connection,
)


class TestApprovalStore(unittest.TestCase):

    def setUp(self):

        self.conn = approval_connection()

        self.store = ApprovalStore(
            connection_factory=lambda: nullcontext(
                self.conn
            )
        )

        self.arguments = {
            "service_name": "authentication"
        }

        self.tool = "simulate_service_restart"

    def tearDown(self):

        self.conn.rollback()
        self.conn.close()

    def create(self, ttl_seconds=300):

        result = self.store.create_request(
            "admin",
            self.tool,
            self.arguments,
            ttl_seconds=ttl_seconds
        )

        return result["approval_id"]

    def approve(self, approval_id):

        return self.store.decide(
            approval_id,
            "approver",
            True
        )

    def test_pending_request_cannot_execute(self):

        approval_id = self.create()

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

    def test_self_approval_denied(self):

        approval_id = self.create()

        self.assertFalse(
            self.store.decide(
                approval_id,
                "admin",
                True
            )
        )

    def test_approved_exact_operation(self):

        approval_id = self.create()

        self.assertTrue(
            self.approve(approval_id)
        )

        self.assertTrue(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

    def test_approval_cannot_be_replayed(self):

        approval_id = self.create()

        self.approve(approval_id)

        self.assertTrue(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

    def test_different_requester_denied(self):

        approval_id = self.create()

        self.approve(approval_id)

        self.assertFalse(
            self.store.consume(
                approval_id,
                "viewer",
                self.tool,
                self.arguments
            )
        )

    def test_modified_arguments_denied(self):

        approval_id = self.create()

        self.approve(approval_id)

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                {"service_name": "database"}
            )
        )

    def test_different_tool_denied(self):

        approval_id = self.create()

        self.approve(approval_id)

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                "another_tool",
                self.arguments
            )
        )

    def test_denied_request_cannot_execute(self):

        approval_id = self.create()

        self.store.decide(
            approval_id,
            "approver",
            False
        )

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

    def test_approval_decision_cannot_be_changed(self):

        approval_id = self.create()

        self.assertTrue(
            self.approve(approval_id)
        )

        self.assertFalse(
            self.store.decide(
                approval_id,
                "approver",
                False
            )
        )

    def test_expired_request_denied(self):

        approval_id = self.create(ttl_seconds=1)

        self.approve(approval_id)

        time.sleep(1.2)

        self.assertFalse(
            self.store.consume(
                approval_id,
                "admin",
                self.tool,
                self.arguments
            )
        )

        request = self.store.get_request(
            approval_id
        )

        self.assertEqual(
            request["status"],
            "expired"
        )

    def test_database_role_permissions(self):

        with self.conn.cursor() as cur:

            cur.execute("""
                SELECT
                    has_column_privilege(
                        current_user,
                        'approvals',
                        'status',
                        'UPDATE'
                    ),

                    has_column_privilege(
                        current_user,
                        'approvals',
                        'arguments',
                        'UPDATE'
                    ),

                    has_table_privilege(
                        current_user,
                        'approvals',
                        'DELETE'
                    ),

                    has_table_privilege(
                        current_user,
                        'documents',
                        'SELECT'
                    )
            """)

            status, args, delete, documents = (
                cur.fetchone()
            )

        self.assertTrue(status)
        self.assertFalse(args)
        self.assertFalse(delete)
        self.assertFalse(documents)


if __name__ == "__main__":
    unittest.main()
