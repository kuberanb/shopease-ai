-- Messages in a conversation. Deleting a conversation deletes its messages.
CREATE TABLE messages (
    id              UUID        NOT NULL DEFAULT gen_random_uuid(),
    conversation_id UUID        NOT NULL,
    role            TEXT        NOT NULL,
    content         TEXT,  -- NULL allowed: an assistant message may only call tools
    metadata        JSONB       NOT NULL DEFAULT '{}'::jsonb,  -- tool calls, tool_call_id, ...
    model           TEXT,
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT messages_pkey PRIMARY KEY (id),
    CONSTRAINT messages_conversation_id_fkey FOREIGN KEY (conversation_id)
        REFERENCES conversations (id) ON DELETE CASCADE,
    CONSTRAINT messages_role_check CHECK (role IN ('user', 'assistant', 'tool')),
    -- A CHECK passes when the value is NULL, so these only reject negative numbers.
    CONSTRAINT messages_input_tokens_check CHECK (input_tokens >= 0),
    CONSTRAINT messages_output_tokens_check CHECK (output_tokens >= 0)
);

-- Messages in order: WHERE conversation_id = $1 ORDER BY created_at, id
-- (id breaks ties when two messages have the same created_at).
CREATE INDEX messages_conversation_id_created_at_idx
    ON messages (conversation_id, created_at, id);
