"""Application database (minimal offline) — schema + helpers."""
from __future__ import annotations
import os
import sqlite3
import contextlib
from datetime import datetime, timezone

DB_PATH = os.environ.get("BOTMATRIX_DB") or os.path.join(
    os.environ.get("STORAGE_DIR", "/app/storage"), "botmatrix.db"
)

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

@contextlib.contextmanager
def db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_schema() -> None:
    with db() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY, email TEXT, name TEXT, password_hash TEXT,
                created_at TEXT, plan TEXT, points INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, user_id TEXT, expires REAL, exp REAL, kind TEXT
            );
            CREATE TABLE IF NOT EXISTS bots (
                id TEXT PRIMARY KEY, user_id TEXT, token TEXT, name TEXT,
                username TEXT, status TEXT, photo_url TEXT, created_at TEXT,
                bot_numeric_id TEXT, active_users INTEGER DEFAULT 0,
                in_recycle_bin INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS bot_data (
                bot_id TEXT, key TEXT, value TEXT, PRIMARY KEY (bot_id, key)
            );
            CREATE TABLE IF NOT EXISTS support_tickets (
                id TEXT PRIMARY KEY, name TEXT, email TEXT, message TEXT,
                category TEXT, created_at TEXT, user_id TEXT, status TEXT,
                subject TEXT, department TEXT, priority TEXT, updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS support_ticket_replies (
                id TEXT PRIMARY KEY, ticket_id TEXT, user_id TEXT,
                is_staff INTEGER DEFAULT 0, message TEXT, created_at TEXT,
                author_name TEXT, delivered_at TEXT, seen_at TEXT
            );
            """
        )

try:
    init_schema()
except Exception:
    pass
