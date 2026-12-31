-- content_hash: SHA-256 of the uploaded file's bytes, so the same file can't be
-- uploaded twice. NULL for documents uploaded before this migration.
-- doc_type: the policy category chosen at upload, such as 'shipping'.
-- Ingestion copies it into each chunk's metadata, where retrieval filters on it.
ALTER TABLE documents
    ADD COLUMN content_hash TEXT,
    ADD COLUMN doc_type     TEXT;

-- One copy of each file. Failed uploads don't count, so a file whose ingestion
-- failed can be uploaded again.
CREATE UNIQUE INDEX documents_content_hash_key
    ON documents (content_hash)
    WHERE status <> 'failed';
