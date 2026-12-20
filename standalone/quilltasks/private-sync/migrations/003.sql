ALTER TABLE device ADD COLUMN approval_deadline timestamptz NOT NULL
    DEFAULT (CURRENT_TIMESTAMP + INTERVAL '10 minutes');
