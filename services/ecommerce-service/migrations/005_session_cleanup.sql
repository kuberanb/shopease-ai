-- Deleting an old session also deletes its refresh tokens. This index finds them quickly.
CREATE INDEX idx_refresh_tokens_session_id ON refresh_tokens (session_id);
