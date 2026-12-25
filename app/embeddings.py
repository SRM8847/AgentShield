import math

import httpx
from app.config import SETTINGS


EMBEDDING_MODEL = "all-minilm:l6-v2"
EMBEDDING_DIMENSIONS = 384


class EmbeddingError(RuntimeError):
    pass


def generate_embeddings(texts, timeout=30.0):

    try:

        response = httpx.post(
            SETTINGS.embedding_url,
            json={
                "model": EMBEDDING_MODEL,
                "input": texts
            },
            timeout=timeout,
            trust_env=False
        )

        response.raise_for_status()

        vectors = response.json()["embeddings"]

        if not isinstance(vectors, list):
            raise ValueError("Invalid embedding response.")

        if len(vectors) != len(texts):
            raise ValueError("Unexpected embedding count.")

        for vector in vectors:

            if not isinstance(vector, list):
                raise ValueError("Invalid embedding.")

            if len(vector) != EMBEDDING_DIMENSIONS:
                raise ValueError("Invalid embedding dimensions.")

            if not all(
                type(value) in (int, float)
                and math.isfinite(value)
                for value in vector
            ):
                raise ValueError("Invalid embedding values.")

        return vectors

    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:

        raise EmbeddingError(
            "Embedding service failed."
        ) from exc
