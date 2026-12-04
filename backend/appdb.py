"""Application database (accounts, bots, chats, broadcasts, transfers …) — SQLite.

Every query in the web layer is scoped to the signed-in account; this module only
owns the schema, migrations and small helpers.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Path + connection
# ---------------------------------------------------------------------------

_DB_PATH = Path(os.environ.get("BOTMATRIX_DB", "/data/botmatrix.db"))
_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

_local = threading.local()

def _conn() -> sqlite3.Connection:
    c = getattr(_local, "conn", None)
    if c is None:
        c = sqlite3.connect(str(_DB_PATH), check_same_thread=False, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA foreign_keys=ON")
        _local.conn = c
    return c

@contextmanager
def db():
    c = _conn()
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise

@contextmanager
def read():
    c = _conn()
    try:
        yield c
    except Exception:
        raise

def one(c, sql: str, args=()) -> Optional[dict]:
    row = c.execute(sql, args).fetchone()
    return dict(row) if row else None

def many(c, sql: str, args=()) -> List[dict]:
    return [dict(r) for r in c.execute(sql, args).fetchall()]

def execute(c, sql: str, args=()) -> None:
    c.execute(sql, args)

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE,
    password_hash TEXT,
    name TEXT,
    created_at TEXT,
    plan TEXT DEFAULT 'free',
    plan_until TEXT,
    is_admin INTEGER DEFAULT 0,
    settings TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS bots (
    id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    token TEXT,
    username TEXT,
    first_name TEXT,
    numeric_id INTEGER,
    status TEXT DEFAULT 'stopped',
    webhook_secret TEXT,
    created_at TEXT,
    updated_at TEXT,
    settings TEXT DEFAULT '{}',
    code TEXT DEFAULT '',
    FOREIGN KEY(account_id) REFERENCES accounts(id)
);

CREATE TABLE IF NOT EXISTS bot_data (
    bot_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT,
    updated_at TEXT,
    PRIMARY KEY (bot_id, key)
);

CREATE TABLE IF NOT EXISTS chats (
    id TEXT PRIMARY KEY,
    bot_id TEXT NOT NULL,
    chat_id TEXT NOT NULL,
    type TEXT,
    title TEXT,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    created_at TEXT,
    updated_at TEXT,
    UNIQUE(bot_id, chat_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    bot_id TEXT,
    chat_id TEXT,
    message_id INTEGER,
    direction TEXT,
    content TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id TEXT PRIMARY KEY,
    name TEXT,
    email TEXT,
    message TEXT,
    category TEXT,
    created_at TEXT,
    user_id TEXT,
    status TEXT DEFAULT 'open',
    subject TEXT,
    department TEXT,
    priority TEXT DEFAULT 'normal',
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS support_ticket_replies (
    id TEXT PRIMARY KEY,
    ticket_id TEXT,
    user_id TEXT,
    is_staff INTEGER DEFAULT 0,
    message TEXT,
    created_at TEXT,
    author_name TEXT,
    delivered_at TEXT,
    seen_at TEXT
);

CREATE TABLE IF NOT EXISTS platform_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    name TEXT,
    limits TEXT,
    price REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS error_logs (
    id TEXT PRIMARY KEY,
    bot_id TEXT,
    account_id TEXT,
    error TEXT,
    traceback TEXT,
    created_at TEXT
);
"""

def ensure_schema() -> None:
    with db() as c:
        c.executescript(_SCHEMA)

# Run on import
try:
    ensure_schema()
except Exception as e:
    print(f"[appdb] schema warning: {e}")

# ---------------------------------------------------------------------------
# Helpers used by the rest of the backend
# ---------------------------------------------------------------------------

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def new_id() -> str:
    return uuid.uuid4().hex

def get_account(account_id: str) -> Optional[dict]:
    with read() as c:
        return one(c, "SELECT * FROM accounts WHERE id=?", (account_id,))

def get_bot(bot_id: str) -> Optional[dict]:
    with read() as c:
        return one(c, "SELECT * FROM bots WHERE id=?", (bot_id,))

def list_bots(account_id: str) -> List[dict]:
    with read() as c:
        return many(c, "SELECT * FROM bots WHERE account_id=? ORDER BY created_at DESC", (account_id,))

def save_bot_data(bot_id: str, key: str, value: Any) -> None:
    val = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
            (str(bot_id), str(key), val, now_iso()),
        )

def get_bot_data(bot_id: str, key: str) -> Any:
    with read() as c:
        r = one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bot_id), str(key)))
    if not r:
        return None
    val = r["value"]
    try:
        return json.loads(val)
    except Exception:
        return val

def log_error(bot_id: str = None, account_id: str = None, error: str = "", tb: str = "") -> None:
    with db() as c:
        c.execute(
            "INSERT INTO error_logs (id, bot_id, account_id, error, traceback, created_at) VALUES (?,?,?,?,?,?)",
            (new_id(), bot_id, account_id, error, tb, now_iso()),
        )
