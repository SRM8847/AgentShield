CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    allowed_roles TEXT[] NOT NULL,
    embedding VECTOR(384) NOT NULL
);

REVOKE ALL ON TABLE documents FROM PUBLIC;
