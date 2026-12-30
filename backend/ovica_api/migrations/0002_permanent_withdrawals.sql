-- IDs that must never be used again, such as "passages/unsafe-advice".
-- A row is never removed. "undone_at" is set if someone allows the ID again.

CREATE TABLE ovica_content.withdrawals (
    name text PRIMARY KEY,
    withdrawn_at timestamptz NOT NULL,
    undone_at timestamptz
);
