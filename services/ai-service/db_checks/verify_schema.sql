-- Inspect the schema. Read-only.
-- Run: docker compose exec -T postgres psql -U postgres -d shopease_rag < db_checks/verify_schema.sql

-- 1. Tables
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' ORDER BY table_name;

-- 2. Columns and types
SELECT table_name, column_name, data_type, udt_name, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name <> 'schema_migrations'
ORDER BY table_name, ordinal_position;

-- 3. Constraints: p = primary key, f = foreign key, u = unique, c = check
SELECT conrelid::regclass AS table_name, conname, contype,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace AND contype <> 'n'
ORDER BY conrelid::regclass::text, contype, conname;

-- 4. Foreign key delete behavior (c = CASCADE, n = SET NULL)
SELECT conrelid::regclass AS child, confrelid::regclass AS parent, conname,
       CASE confdeltype WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL'
                        WHEN 'r' THEN 'RESTRICT' WHEN 'a' THEN 'NO ACTION' END AS on_delete
FROM pg_constraint WHERE contype = 'f' ORDER BY 1;

-- 5. Indexes
SELECT tablename, indexname, indexdef FROM pg_indexes
WHERE schemaname = 'public' ORDER BY tablename, indexname;

-- 6. Vector dimension
SELECT format_type(atttypid, atttypmod) AS embedding_type
FROM pg_attribute WHERE attrelid = 'chunks'::regclass AND attname = 'embedding';
