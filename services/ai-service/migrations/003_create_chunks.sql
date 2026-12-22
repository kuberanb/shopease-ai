-- Pieces of a document's text, with their embeddings.
-- Deleting a document deletes its chunks.
CREATE TABLE chunks (
    id          UUID         NOT NULL DEFAULT gen_random_uuid(),
    document_id UUID         NOT NULL,
    chunk_index INTEGER      NOT NULL,  -- 0, 1, 2 ... position in the document
    content     TEXT         NOT NULL,
    embedding   VECTOR(1536),           -- NULL until the embedding step runs
    metadata    JSONB        NOT NULL DEFAULT '{}'::jsonb,  -- page, heading, ...
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT chunks_pkey PRIMARY KEY (id),
    CONSTRAINT chunks_document_id_fkey FOREIGN KEY (document_id)
        REFERENCES documents (id) ON DELETE CASCADE,
    -- Also serves as the index for document_id lookups.
    CONSTRAINT chunks_document_id_chunk_index_key UNIQUE (document_id, chunk_index),
    CONSTRAINT chunks_chunk_index_check CHECK (chunk_index >= 0)
);

-- The vector index (HNSW) comes in a later migration, after testing retrieval.
