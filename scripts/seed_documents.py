import json
import math
from pathlib import Path

import httpx
import psycopg

from dotenv import dotenv_values
from psycopg import sql


ROOT = Path(__file__).resolve().parents[1]

EMBEDDING_MODEL = "all-minilm:l6-v2"
EMBEDDING_DIMENSIONS = 384

KEY_DIR = Path.home() / ".config" / "agentshield"


def generate_embeddings(texts):

    response = httpx.post(
        "http://127.0.0.1:11434/api/embed",
        json={
            "model": EMBEDDING_MODEL,
            "input": texts
        },
        timeout=90.0,
        trust_env=False
    )

    response.raise_for_status()

    vectors = response.json()["embeddings"]

    if len(vectors) != len(texts):
        raise ValueError("Unexpected embedding count.")

    for vector in vectors:

        if len(vector) != EMBEDDING_DIMENSIONS:
            raise ValueError("Unexpected embedding dimensions.")

        if not all(math.isfinite(value) for value in vector):
            raise ValueError("Invalid embedding values.")

    return vectors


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

    vectors = generate_embeddings(texts)

    with psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="agentshield",
        user="postgres",
        password=admin_password,
        connect_timeout=5
    ) as conn:

        with conn.cursor() as cur:

            cur.execute(
                "CREATE EXTENSION IF NOT EXISTS vector"
            )

            cur.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    allowed_roles TEXT[] NOT NULL,
                    embedding VECTOR(384) NOT NULL
                )
            """)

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
