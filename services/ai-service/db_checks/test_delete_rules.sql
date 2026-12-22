-- Check the CASCADE / SET NULL rules and the constraints with temporary rows.
-- Everything runs in one transaction that ends with ROLLBACK, so nothing is kept.
-- Run: docker compose exec -T postgres psql -U postgres -d shopease_rag < db_checks/test_delete_rules.sql
--
-- Lines marked "should fail" print an ERROR. That is the expected result.
-- ON_ERROR_ROLLBACK undoes only the failed statement, so the transaction goes on.

\set ON_ERROR_ROLLBACK on
BEGIN;

-- Test data -------------------------------------------------------------
INSERT INTO documents (id, filename, content_type, file_size, storage_key)
VALUES ('11111111-1111-1111-1111-111111111111', 'refunds.md', 'text/markdown', 1200, 'test/refunds.md');

INSERT INTO chunks (id, document_id, chunk_index, content) VALUES
    ('22222222-2222-2222-2222-222222222221', '11111111-1111-1111-1111-111111111111', 0, 'Refunds take 5-7 days.'),
    ('22222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 1, 'COD refunds go to your bank.');

INSERT INTO conversations (id, user_id)
VALUES ('33333333-3333-3333-3333-333333333333', '44444444-4444-4444-4444-444444444444');

INSERT INTO messages (id, conversation_id, role, content) VALUES
    ('55555555-5555-5555-5555-555555555551', '33333333-3333-3333-3333-333333333333', 'user', 'How long do refunds take? I always pay COD.'),
    ('55555555-5555-5555-5555-555555555552', '33333333-3333-3333-3333-333333333333', 'assistant', 'Refunds take 5-7 days [1].');

INSERT INTO message_sources (message_id, chunk_id, rank, metadata) VALUES
    ('55555555-5555-5555-5555-555555555552', '22222222-2222-2222-2222-222222222221', 1,
     '{"filename": "refunds.md", "cited_text": "Refunds take 5-7 days."}'),
    ('55555555-5555-5555-5555-555555555552', '22222222-2222-2222-2222-222222222222', 2,
     '{"filename": "refunds.md", "cited_text": "COD refunds go to your bank."}');

INSERT INTO memories (user_id, content, memory_type, source_message_id)
VALUES ('44444444-4444-4444-4444-444444444444', 'Prefers cash on delivery', 'preference',
        '55555555-5555-5555-5555-555555555551');

-- Constraints (each should fail) ----------------------------------------
\echo '--- should fail: same chunk cited twice by one message'
INSERT INTO message_sources (message_id, chunk_id, rank)
VALUES ('55555555-5555-5555-5555-555555555552', '22222222-2222-2222-2222-222222222221', 3);

\echo '--- should fail: bad document status'
UPDATE documents SET status = 'done' WHERE id = '11111111-1111-1111-1111-111111111111';

\echo '--- should fail: rank 0'
INSERT INTO message_sources (message_id, rank) VALUES ('55555555-5555-5555-5555-555555555552', 0);

\echo '--- should fail: negative tokens'
UPDATE messages SET input_tokens = -1 WHERE id = '55555555-5555-5555-5555-555555555552';

\echo '--- should fail: importance 9'
UPDATE memories SET importance = 9 WHERE source_message_id = '55555555-5555-5555-5555-555555555551';

\echo '--- should fail: blank memory_type'
UPDATE memories SET memory_type = '  ' WHERE source_message_id = '55555555-5555-5555-5555-555555555551';

-- Test 1: delete the document ---------------------------------------------
-- Expect: chunks gone (CASCADE); both sources kept with chunk_id NULL and
-- their metadata snapshot intact (SET NULL).
\echo '--- Test 1: delete document'
DELETE FROM documents WHERE id = '11111111-1111-1111-1111-111111111111';

SELECT
    (SELECT count(*) FROM chunks
      WHERE document_id = '11111111-1111-1111-1111-111111111111') AS chunks_left,         -- 0
    (SELECT count(*) FROM message_sources
      WHERE message_id = '55555555-5555-5555-5555-555555555552') AS sources_left,         -- 2
    (SELECT count(*) FROM message_sources
      WHERE message_id = '55555555-5555-5555-5555-555555555552'
        AND chunk_id IS NULL) AS sources_with_null_chunk,                                  -- 2
    (SELECT metadata ->> 'cited_text' FROM message_sources
      WHERE message_id = '55555555-5555-5555-5555-555555555552' AND rank = 1) AS snapshot; -- 'Refunds take 5-7 days.'

-- Test 2: delete the conversation -------------------------------------------
-- Expect: messages gone (CASCADE), their sources gone (CASCADE), and the
-- memory kept with source_message_id NULL (SET NULL).
\echo '--- Test 2: delete conversation'
DELETE FROM conversations WHERE id = '33333333-3333-3333-3333-333333333333';

SELECT
    (SELECT count(*) FROM messages
      WHERE conversation_id = '33333333-3333-3333-3333-333333333333') AS messages_left,   -- 0
    (SELECT count(*) FROM message_sources
      WHERE message_id = '55555555-5555-5555-5555-555555555552') AS sources_left,         -- 0
    (SELECT count(*) FROM memories
      WHERE user_id = '44444444-4444-4444-4444-444444444444'
        AND source_message_id IS NULL) AS memories_kept;                                   -- 1

ROLLBACK;
\echo '--- Rolled back: no test rows were kept.'
