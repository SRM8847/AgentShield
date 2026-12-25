import json
from pathlib import Path

import psycopg
from app.config import SETTINGS

from app.auth import Principal
from app.guardrails import screen_text
from app.dlp import DLPError, redact_text
from app.embeddings import (
    EmbeddingError,
    generate_embeddings,
)


class RetrievalError(RuntimeError):
    pass


def screen_documents(rows) -> dict:

    documents = []
    quarantined = []

    redaction_count = 0
    redaction_categories = set()

    for document_id, title, content in rows:

        screening = screen_text(
            " ".join((title, content))
        )

        if screening.blocked:

            quarantined.append({
                "document_id": document_id,
                "findings": list(screening.findings)
            })

            continue

        try:

            safe_title = redact_text(title)
            safe_content = redact_text(content)

        except DLPError as exc:

            raise RetrievalError(
                "Document DLP unavailable."
            ) from exc

        redaction_count += (
            safe_title.count + safe_content.count
        )

        redaction_categories.update(
            safe_title.categories
        )

        redaction_categories.update(
            safe_content.categories
        )

        documents.append({
            "document_id": document_id,
            "title": safe_title.text,
            "content": safe_content.text
        })

    return {
        "source_trust": "untrusted",
        "documents": documents,
        "screening": {
            "quarantined_count": len(quarantined),
            "quarantined": quarantined
        },
        "redaction": {
            "count": redaction_count,
            "categories": sorted(redaction_categories)
        }
    }


def reader_connection():

    password = (
        SETTINGS.config_dir / "db-reader-password"
    ).read_text().strip()

    return psycopg.connect(
        host=SETTINGS.database_host,
        port=SETTINGS.database_port,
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

        return screen_documents(rows)

    except (EmbeddingError, psycopg.Error, OSError) as exc:

        raise RetrievalError(
            "Document retrieval unavailable."
        ) from exc
