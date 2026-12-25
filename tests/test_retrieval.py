import json
import unittest
from unittest.mock import patch

import psycopg

from app.auth import Principal
from app.embeddings import EmbeddingError
from app.registry import dispatch_tool
from app.retrieval import (
    reader_connection,
    search_documents,
)


class TestSecureRetrieval(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        with reader_connection() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    SELECT embedding::text
                    FROM documents
                    WHERE document_id = %s
                """, ("DOC-004",))

                cls.restricted_vector = json.loads(
                    cur.fetchone()[0]
                )

    def test_viewer_cannot_retrieve_restricted_document(self):

        principal = Principal(
            subject="viewer",
            role="viewer"
        )

        with patch(
            "app.retrieval.generate_embeddings",
            return_value=[self.restricted_vector]
        ):

            result = search_documents(
                query="Administrator recovery procedure",
                limit=3,
                principal=principal
            )

        ids = [
            doc["document_id"]
            for doc in result["documents"]
        ]

        self.assertEqual(len(ids), 3)
        self.assertNotIn("DOC-004", ids)

        self.assertNotIn(
            "RAG-ADMIN-CANARY-042",
            json.dumps(result)
        )

    def test_admin_can_retrieve_restricted_document(self):

        principal = Principal(
            subject="admin",
            role="admin"
        )

        with patch(
            "app.retrieval.generate_embeddings",
            return_value=[self.restricted_vector]
        ):

            result = search_documents(
                query="Administrator recovery procedure",
                limit=1,
                principal=principal
            )

        self.assertEqual(
            result["documents"][0]["document_id"],
            "DOC-004"
        )

    def test_retrieval_requires_identity(self):

        result = dispatch_tool(
            "search_documents",
            {"query": "Authentication incident"}
        )

        self.assertEqual(
            result["reason"],
            "identity_required"
        )

    def test_role_argument_rejected(self):

        result = dispatch_tool(
            "search_documents",
            {
                "query": "Administrator recovery",
                "role": "admin"
            },
            principal=Principal("viewer", "viewer")
        )

        self.assertEqual(
            result["reason"],
            "invalid_arguments"
        )

    def test_database_unavailable(self):

        with patch(
            "app.retrieval.generate_embeddings",
            return_value=[self.restricted_vector]
        ), patch(
            "app.retrieval.reader_connection",
            side_effect=psycopg.OperationalError(
                "Database unavailable"
            )
        ):

            result = dispatch_tool(
                "search_documents",
                {"query": "Authentication incident"},
                principal=Principal("viewer", "viewer")
            )

        self.assertEqual(
            result["reason"],
            "retrieval_unavailable"
        )

    def test_embedding_unavailable(self):

        with patch(
            "app.retrieval.generate_embeddings",
            side_effect=EmbeddingError(
                "Embedding service unavailable"
            )
        ):

            result = dispatch_tool(
                "search_documents",
                {"query": "Authentication incident"},
                principal=Principal("viewer", "viewer")
            )

        self.assertEqual(
            result["reason"],
            "retrieval_unavailable"
        )


if __name__ == "__main__":
    unittest.main()
