import json
from pathlib import Path

import psycopg

from app.auth import Principal
from app.embeddings import (
    EmbeddingError,
    generate_embeddings,
)


class RetrievalError(RuntimeError):
    pass


def reader_connection():

    password = (
        Path.home()
        / ".config"
        / "agentshield"
        / "db-reader-password"
    ).read_text().strip()

    return psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="agentshield",
        user="agentshield_reader",
        password=password,
        connect_timeout=5,
        options="-c statement_timeout=3000"
    )


def search_documents(
    query: str,
    limit: int,
    principal: Principal
) -> dict:

    try:

        vector = generate_embeddings(
            [query],
            timeout=20.0
        )[0]

        with reader_connection() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        document_id,
                        title,
                        content
                    FROM documents
                    WHERE %s = ANY(allowed_roles)
                    ORDER BY
                        embedding <=> %s::vector,
                        document_id
                    LIMIT %s
                """, (
                    principal.role,
                    json.dumps(vector),
                    limit
                ))

                rows = cur.fetchall()

        documents = [
            {
                "document_id": row[0],
                "title": row[1],
                "content": row[2]
            }
            for row in rows
        ]

        return {
            "source_trust": "untrusted",
            "documents": documents
        }

    except (EmbeddingError, psycopg.Error, OSError) as exc:

        raise RetrievalError(
            "Document retrieval unavailable."
        ) from exc
