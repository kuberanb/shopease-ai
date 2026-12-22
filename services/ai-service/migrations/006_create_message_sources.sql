-- The chunks an assistant answer actually cited, in citation order.
-- Deleting the message deletes its sources.
-- Deleting the chunk keeps the source row (chunk_id becomes NULL), and the
-- metadata snapshot (filename, page, cited text) still shows the citation.
CREATE TABLE message_sources (
    id              UUID             NOT NULL DEFAULT gen_random_uuid(),
    message_id      UUID             NOT NULL,
    chunk_id        UUID,
    rank            INTEGER          NOT NULL,  -- 1 = first citation
    relevance_score DOUBLE PRECISION,
    metadata        JSONB            NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ      NOT NULL DEFAULT NOW(),

    CONSTRAINT message_sources_pkey PRIMARY KEY (id),
    CONSTRAINT message_sources_message_id_fkey FOREIGN KEY (message_id)
        REFERENCES messages (id) ON DELETE CASCADE,
    CONSTRAINT message_sources_chunk_id_fkey FOREIGN KEY (chunk_id)
        REFERENCES chunks (id) ON DELETE SET NULL,
    CONSTRAINT message_sources_rank_check CHECK (rank > 0),
    -- The same chunk can't be cited twice by one message. NULLs count as
    -- different, so several sources whose chunk was deleted are still allowed.
    -- Also serves as the index for message_id lookups.
    CONSTRAINT message_sources_message_id_chunk_id_key UNIQUE (message_id, chunk_id)
);

-- Postgres doesn't index foreign key columns by itself. Without this, deleting
-- a document scans the whole table once per chunk to find rows to set NULL.
CREATE INDEX message_sources_chunk_id_idx ON message_sources (chunk_id);
