"""SQLite persistence with parameterized SQL; no secrets or passwords stored."""
import sqlite3
from datetime import datetime, timedelta, timezone

class Store:
    def __init__(self, path): self.path = path
    def connect(self):
        c = sqlite3.connect(self.path, timeout=20)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA foreign_keys=ON")
        return c
    def initialize(self):
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS users (
              telegram_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
              created_at TEXT NOT NULL, last_seen TEXT NOT NULL,
              auto_enabled INTEGER NOT NULL DEFAULT 0, preference TEXT NOT NULL DEFAULT 'manual'
            );
            CREATE TABLE IF NOT EXISTS operations (
              id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER NOT NULL,
              action TEXT NOT NULL, status TEXT NOT NULL, details TEXT NOT NULL,
              created_at TEXT NOT NULL, FOREIGN KEY(telegram_id) REFERENCES users(telegram_id)
            );
            CREATE INDEX IF NOT EXISTS idx_operations_user_date ON operations(telegram_id, created_at DESC);
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            ''')
    @staticmethod
    def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
    def upsert_user(self, uid, username, first_name):
        now = self.now()
        with self.connect() as c:
            c.execute('''INSERT INTO users(telegram_id,username,first_name,created_at,last_seen) VALUES(?,?,?,?,?)
            ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name, last_seen=excluded.last_seen''', (uid, username, first_name, now, now))
    def get_user(self, uid):
        with self.connect() as c: return c.execute("SELECT * FROM users WHERE telegram_id=?", (uid,)).fetchone()
    def set_auto(self, uid, enabled):
        with self.connect() as c: c.execute("UPDATE users SET auto_enabled=?, preference=? WHERE telegram_id=?", (int(enabled), "automatic" if enabled else "manual", uid))
    def add_operation(self, uid, action, status, details):
        with self.connect() as c: c.execute("INSERT INTO operations(telegram_id,action,status,details,created_at) VALUES(?,?,?,?,?)", (uid, action, status, details[:500], self.now()))
    def history(self, uid, limit=10):
        with self.connect() as c: return c.execute("SELECT * FROM operations WHERE telegram_id=? ORDER BY id DESC LIMIT ?", (uid, limit)).fetchall()
    def get_auto_users(self):
        with self.connect() as c: return c.execute("SELECT telegram_id FROM users WHERE auto_enabled=1").fetchall()
    def user_ids(self):
        with self.connect() as c: return [r[0] for r in c.execute("SELECT telegram_id FROM users").fetchall()]
    def stats(self):
        cutoff = (datetime.now(timezone.utc)-timedelta(days=30)).isoformat(timespec="seconds")
        with self.connect() as c:
            return {"users": c.execute("SELECT count(*) FROM users").fetchone()[0],
                    "active": c.execute("SELECT count(*) FROM users WHERE last_seen>=?", (cutoff,)).fetchone()[0],
                    "auto": c.execute("SELECT count(*) FROM users WHERE auto_enabled=1").fetchone()[0],
                    "operations": c.execute("SELECT count(*) FROM operations").fetchone()[0],
                    "success": c.execute("SELECT count(*) FROM operations WHERE status='success'").fetchone()[0],
                    "blocked": c.execute("SELECT count(*) FROM operations WHERE status='blocked'").fetchone()[0]}
