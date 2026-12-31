-- How many messages, counted from the first, conversations.summary covers.
-- The messages after them go to the model word for word.
-- Messages are only ever added, never deleted one by one, so a count is
-- enough to mark where the summary ends.
ALTER TABLE conversations
ADD COLUMN summarized_message_count INTEGER NOT NULL DEFAULT 0,
ADD CONSTRAINT conversations_summarized_message_count_check
    CHECK (summarized_message_count >= 0);
