CREATE TABLE IF NOT EXISTS users (
 telegram_id INTEGER PRIMARY KEY,
 username TEXT,
 first_name TEXT,
 created_at TEXT NOT NULL,
 last_seen TEXT NOT NULL,
 auto_enabled INTEGER NOT NULL DEFAULT 0,
 preference TEXT NOT NULL DEFAULT 'manual'
);
CREATE TABLE IF NOT EXISTS operations (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 telegram_id INTEGER NOT NULL,
 action TEXT NOT NULL,
 status TEXT NOT NULL,
 details TEXT NOT NULL,
 created_at TEXT NOT NULL,
 FOREIGN KEY(telegram_id) REFERENCES users(telegram_id)
);
CREATE INDEX IF NOT EXISTS idx_operations_user_date ON operations(telegram_id,created_at DESC);
