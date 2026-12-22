-- Long-term facts and preferences about a customer, picked out by the app.
-- Deleting the source message keeps the memory (source_message_id becomes NULL).
CREATE TABLE memories (
    id                UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id           UUID        NOT NULL,  -- ecommerce customer id, no foreign key
    content           TEXT        NOT NULL,
    memory_type       TEXT        NOT NULL,  -- preference, fact, instruction, ...
    importance        SMALLINT    NOT NULL DEFAULT 3,
    source_message_id UUID,
    is_active         BOOLEAN     NOT NULL DEFAULT TRUE,
    expires_at        TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT memories_pkey PRIMARY KEY (id),
    CONSTRAINT memories_source_message_id_fkey FOREIGN KEY (source_message_id)
        REFERENCES messages (id) ON DELETE SET NULL,
    CONSTRAINT memories_importance_check CHECK (importance BETWEEN 1 AND 5),
    CONSTRAINT memories_memory_type_check CHECK (btrim(memory_type) <> '')
);

-- A customer's active memories: WHERE user_id = $1 AND is_active
CREATE INDEX memories_user_id_is_active_idx ON memories (user_id, is_active);

-- Same reason as message_sources_chunk_id_idx: deleting a conversation deletes
-- its messages, and each deleted message must find the memories to set NULL.
CREATE INDEX memories_source_message_id_idx ON memories (source_message_id);
