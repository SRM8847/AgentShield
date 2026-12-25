from pathlib import Path

import psycopg

from dotenv import dotenv_values
from psycopg import sql


ROOT = Path(__file__).resolve().parents[1]


def main():

    config = dotenv_values(ROOT / ".env")

    password = (
        Path.home()
        / ".config"
        / "agentshield"
        / "db-approval-password"
    ).read_text().strip()

    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        user="postgres",
        dbname="agentshield",
        password=config[
            "AGENTSHIELD_DB_ADMIN_PASSWORD"
        ],
        connect_timeout=5
    ) as conn:

        with conn.cursor() as cur:

            migration = (
                ROOT
                / "migrations"
                / "001_approvals.sql"
            ).read_text()

            cur.execute(migration)

            cur.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                ("agentshield_approval_writer",)
            )

            if cur.fetchone() is None:

                cur.execute(
                    sql.SQL(
                        "CREATE ROLE "
                        "agentshield_approval_writer "
                        "LOGIN PASSWORD {}"
                    ).format(sql.Literal(password))
                )

            else:

                cur.execute(
                    sql.SQL(
                        "ALTER ROLE "
                        "agentshield_approval_writer "
                        "PASSWORD {}"
                    ).format(sql.Literal(password))
                )

            cur.execute("""
                REVOKE ALL ON TABLE approvals FROM PUBLIC
            """)

            cur.execute("""
                GRANT CONNECT ON DATABASE agentshield
                TO agentshield_approval_writer
            """)

            cur.execute("""
                GRANT USAGE ON SCHEMA public
                TO agentshield_approval_writer
            """)

            cur.execute("""
                GRANT SELECT ON approvals
                TO agentshield_approval_writer
            """)

            cur.execute("""
                GRANT INSERT (
                    approval_id,
                    requester,
                    tool_name,
                    arguments,
                    expires_at
                )
                ON approvals
                TO agentshield_approval_writer
            """)

            cur.execute("""
                GRANT UPDATE (
                    status,
                    decided_by,
                    decided_at,
                    consumed_at
                )
                ON approvals
                TO agentshield_approval_writer
            """)

    print("Approval table initialized.")
    print("Restricted approval database role configured.")


if __name__ == "__main__":
    main()
