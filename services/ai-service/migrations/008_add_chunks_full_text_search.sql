-- Full-text search on chunk content, for the keyword half of hybrid search.
-- Postgres keeps the generated column in step with content on every insert
-- and update, so ingestion code doesn't change. 'english' stems words
-- ("refunds" -> "refund") and drops stop words ("the", "is").
ALTER TABLE chunks
    ADD COLUMN content_tsv TSVECTOR
        GENERATED ALWAYS AS (to_tsvector('english', content)) STORED;

-- GIN index for content_tsv @@ query.
CREATE INDEX chunks_content_tsv_idx ON chunks USING GIN (content_tsv);
