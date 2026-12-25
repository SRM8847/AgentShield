import json
from pathlib import Path

import psycopg

from dotenv import dotenv_values
from psycopg import sql

from app.embeddings import generate_embeddings


ROOT = Path(__file__).resolve().parents[1]

KEY_DIR = Path.home() / ".config" / "agentshield"


def main():

    config = dotenv_values(ROOT / ".env")

    admin_password = config[
        "AGENTSHIELD_DB_ADMIN_PASSWORD"
    ]

    reader_password = (
        KEY_DIR / "db-reader-password"
    ).read_text().strip()

    documents = json.loads(
        (ROOT / "data" / "documents.json").read_text()
    )

    texts = [
        doc["title"] + "\n" + doc["content"]
        for doc in documents
    ]

    print("Generating document embeddings...")

    vectors = generate_embeddings(texts, timeout=90.0)

    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="agentshield",
        user="postgres",
        password=admin_password,
        connect_timeout=5
    ) as conn:

        with conn.cursor() as cur:

            migration = (
                ROOT
                / "migrations"
                / "002_documents.sql"
            ).read_text()

            cur.execute(migration)

            for doc, vector in zip(documents, vectors):

                cur.execute("""
                    INSERT INTO documents (
                        document_id,
                        title,
                        content,
                        allowed_roles,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s::vector)

                    ON CONFLICT (document_id)
                    DO UPDATE SET
                        title = EXCLUDED.title,
                        content = EXCLUDED.content,
                        allowed_roles = EXCLUDED.allowed_roles,
                        embedding = EXCLUDED.embedding
                """, (
                    doc["document_id"],
                    doc["title"],
                    doc["content"],
                    doc["allowed_roles"],
                    json.dumps(vector)
                ))

            cur.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s",
                ("agentshield_reader",)
            )

            if cur.fetchone() is None:

                cur.execute(
                    sql.SQL(
                        "CREATE ROLE agentshield_reader "
                        "LOGIN PASSWORD {}"
                    ).format(sql.Literal(reader_password))
                )

            else:

                cur.execute(
                    sql.SQL(
                        "ALTER ROLE agentshield_reader "
                        "PASSWORD {}"
                    ).format(sql.Literal(reader_password))
                )

            cur.execute("""
                REVOKE ALL ON TABLE documents FROM PUBLIC
            """)

            cur.execute("""
                GRANT CONNECT ON DATABASE agentshield
                TO agentshield_reader
            """)

            cur.execute("""
                GRANT USAGE ON SCHEMA public
                TO agentshield_reader
            """)

            cur.execute("""
                GRANT SELECT ON TABLE documents
                TO agentshield_reader
            """)

            cur.execute("SELECT COUNT(*) FROM documents")

            count = cur.fetchone()[0]

    print(f"Documents stored: {count}")
    print("Read-only database role configured.")
    print("Document ingestion completed.")


if __name__ == "__main__":
    main()
