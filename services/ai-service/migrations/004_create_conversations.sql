-- One chat session of one customer.
-- user_id comes from the ecommerce service, which has its own database,
-- so there is no foreign key. Queries must always filter by id AND user_id.
CREATE TABLE conversations (
    id                 UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id            UUID        NOT NULL,
    title              TEXT,
    status             TEXT        NOT NULL DEFAULT 'active',
    summary            TEXT,  -- rolling summary of older messages
    summary_updated_at TIMESTAMPTZ,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT conversations_pkey PRIMARY KEY (id),
    CONSTRAINT conversations_status_check CHECK (status IN ('active', 'archived'))
);

-- A customer's recent conversations: WHERE user_id = $1 ORDER BY updated_at DESC
CREATE INDEX conversations_user_id_updated_at_idx
    ON conversations (user_id, updated_at DESC);
