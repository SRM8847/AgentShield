from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from app.config import SETTINGS

from psycopg.types.json import Jsonb

from app.registry import ServiceArgs


def approval_connection():

    password = (
        SETTINGS.config_dir / "db-approval-password"
    ).read_text().strip()

    return psycopg.connect(
        host=SETTINGS.database_host,
        port=SETTINGS.database_port,
        dbname="agentshield",
        user="agentshield_approval_writer",
        password=password,
        connect_timeout=5,
        options="-c statement_timeout=3000"
    )


class ApprovalStore:

    def __init__(self, connection_factory=None):

        self._connect = (
            connection_factory or approval_connection
        )

    def create_request(
        self,
        requester: str,
        tool_name: str,
        arguments: dict,
        ttl_seconds: int = 300
    ) -> dict:

        if not requester:
            raise ValueError("Requester required.")

        if tool_name != "simulate_service_restart":
            raise ValueError("Unsupported approval tool.")

        if (
            type(ttl_seconds) is not int
            or not 1 <= ttl_seconds <= 600
        ):
            raise ValueError("Invalid approval lifetime.")

        arguments = ServiceArgs.model_validate(
            arguments
        ).model_dump()

        approval_id = uuid4()

        with self._connect() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    INSERT INTO approvals (
                        approval_id,
                        requester,
                        tool_name,
                        arguments,
                        expires_at
                    )

                    VALUES (
                        %s, %s, %s, %s,
                        clock_timestamp()
                        + make_interval(secs => %s)
                    )

                    RETURNING status, expires_at
                """, (
                    approval_id,
                    requester,
                    tool_name,
                    Jsonb(arguments),
                    ttl_seconds
                ))

                status, expires_at = cur.fetchone()

        return {
            "approval_id": str(approval_id),
            "status": status,
            "expires_at": expires_at.isoformat()
        }

    def decide(
        self,
        approval_id: str,
        approver: str,
        approve: bool
    ) -> bool:

        if not approver or type(approve) is not bool:
            raise ValueError("Invalid approval decision.")

        status = "approved" if approve else "denied"

        with self._connect() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    UPDATE approvals

                    SET
                        status = %s,
                        decided_by = %s,
                        decided_at = clock_timestamp()

                    WHERE approval_id = %s

                    AND status = 'pending'

                    AND requester <> %s

                    AND expires_at > clock_timestamp()

                    RETURNING approval_id
                """, (
                    status,
                    approver,
                    UUID(approval_id),
                    approver
                ))

                return cur.fetchone() is not None

    def consume(
        self,
        approval_id: str,
        requester: str,
        tool_name: str,
        arguments: dict
    ) -> bool:

        with self._connect() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    UPDATE approvals

                    SET
                        status = 'consumed',
                        consumed_at = clock_timestamp()

                    WHERE approval_id = %s

                    AND requester = %s

                    AND tool_name = %s

                    AND arguments = %s

                    AND status = 'approved'

                    AND expires_at > clock_timestamp()

                    RETURNING approval_id
                """, (
                    UUID(approval_id),
                    requester,
                    tool_name,
                    Jsonb(arguments)
                ))

                return cur.fetchone() is not None

    def get_request(self, approval_id: str):

        with self._connect() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        requester,
                        tool_name,
                        arguments,

                        CASE
                            WHEN status IN (
                                'pending', 'approved'
                            )
                            AND expires_at <= clock_timestamp()
                            THEN 'expired'
                            ELSE status
                        END,

                        decided_by,
                        expires_at

                    FROM approvals

                    WHERE approval_id = %s
                """, (UUID(approval_id),))

                row = cur.fetchone()

        if row is None:
            return None

        return {
            "approval_id": approval_id,
            "requester": row[0],
            "tool_name": row[1],
            "arguments": row[2],
            "status": row[3],
            "decided_by": row[4],
            "expires_at": row[5].isoformat()
        }
