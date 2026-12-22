-- Knowledge-base documents. Only metadata lives here; the file itself is in
-- object storage (S3) under storage_key.
CREATE TABLE documents (
    id            UUID        NOT NULL DEFAULT gen_random_uuid(),
    filename      TEXT        NOT NULL,
    content_type  TEXT        NOT NULL,
    file_size     BIGINT      NOT NULL,
    storage_key   TEXT        NOT NULL,
    status        TEXT        NOT NULL DEFAULT 'pending',
    error_message TEXT,  -- latest ingestion error, if any
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT documents_pkey PRIMARY KEY (id),
    CONSTRAINT documents_storage_key_key UNIQUE (storage_key),
    CONSTRAINT documents_file_size_check CHECK (file_size >= 0),
    CONSTRAINT documents_status_check
        CHECK (status IN ('pending', 'processing', 'completed', 'failed'))
);
