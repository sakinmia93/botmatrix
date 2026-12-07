"""Robust Chats tab: correct schema + safe chat_list."""
from __future__ import annotations
import logging

log = logging.getLogger("bm_fixes")


def _ensure_chats_schema() -> None:
    try:
        from backend import appdb
        with appdb.db() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, telegram_id TEXT NOT NULL,
                    name TEXT, username TEXT, avatar_color TEXT, photo_url TEXT,
                    last_active TEXT, last_message TEXT, is_blocked INTEGER DEFAULT 0,
                    messages_count INTEGER DEFAULT 1, bot_blocked INTEGER DEFAULT 0,
                    first_seen TEXT, language_code TEXT)"""
            )
            for col_sql in (
                "ALTER TABLE chats ADD COLUMN bot_blocked INTEGER DEFAULT 0",
                "ALTER TABLE chats ADD COLUMN first_seen TEXT",
                "ALTER TABLE chats ADD COLUMN language_code TEXT",
                "ALTER TABLE chats ADD COLUMN avatar_color TEXT",
                "ALTER TABLE chats ADD COLUMN photo_url TEXT",
                "ALTER TABLE chats ADD COLUMN last_message TEXT",
                "ALTER TABLE chats ADD COLUMN messages_count INTEGER DEFAULT 1",
                "ALTER TABLE chats ADD COLUMN last_active TEXT",
                "ALTER TABLE chats ADD COLUMN name TEXT",
                "ALTER TABLE chats ADD COLUMN username TEXT",
            ):
                try:
                    c.execute(col_sql)
                except Exception:
                    pass
            for sql in (
                "CREATE INDEX IF NOT EXISTS idx_chats_bot ON chats(bot_id)",
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_chats_bot_tg ON chats(bot_id, telegram_id)",
            ):
                try:
                    c.execute(sql)
                except Exception:
                    pass
        log.info("chats schema ensured")
    except Exception as e:
        log.warning("chats schema: %s", e)


def _g(row, key, default=None):
    try:
        if row is None:
            return default
        if isinstance(row, dict):
            return row.get(key, default)
        try:
            return row[key]
        except Exception:
            return default
    except Exception:
        return default


def apply():
    try:
        from backend import services, appdb, security
        from backend.errors import ApiError
    except Exception as e:
        log.warning("bm_chats_fix import: %s", e)
        return

    _ensure_chats_schema()

    def chat_list(uid: str, bot_id: str, q: dict | None = None) -> dict:
        q = q or {}
        empty = {
            "users": [], "total": 0, "page": 1, "totalPages": 1,
            "counts": {"all": 0, "blocked": 0, "active": 0, "leftBot": 0},
        }
        try:
            services.own_bot(uid, bot_id)
        except Exception as e:
            log.warning("chat_list own_bot: %s", e)
            return empty
        try:
            page = max(1, int(q.get("page") or 1))
            limit = min(1000, max(1, int(q.get("limit") or 20)))
        except Exception:
            page, limit = 1, 20
        try:
            search = security.clean_text(q.get("search"), 60).lower()
        except Exception:
            search = str(q.get("search") or "").strip().lower()[:60]
        flt = (q.get("filter") or "all").lower()
        where, args = ["bot_id=?"], [bot_id]
        if search:
            where.append("(lower(COALESCE(name,'')) LIKE ? OR lower(COALESCE(username,'')) LIKE ? OR CAST(telegram_id AS TEXT) LIKE ?)")
            args += [f"%{search}%"] * 3
        if flt == "blocked":
            where.append("COALESCE(is_blocked,0)=1")
        elif flt in ("active", "unblocked"):
            where.append("COALESCE(is_blocked,0)=0 AND COALESCE(bot_blocked,0)=0")
        elif flt in ("left", "leftbot"):
            where.append("COALESCE(bot_blocked,0)=1")
        w = " AND ".join(where)
        try:
            with appdb.read() as c:
                try:
                    total = int(_g(appdb.one(c, f"SELECT COUNT(*) n FROM chats WHERE {w}", args), "n", 0) or 0)
                except Exception as e:
                    log.warning("chat_list count: %s", e)
                    _ensure_chats_schema()
                    return empty
                try:
                    rows = list(appdb.rows(
                        c,
                        f"SELECT * FROM chats WHERE {w} ORDER BY COALESCE(last_active,'') DESC LIMIT ? OFFSET ?",
                        (*args, limit, (page - 1) * limit),
                    ) or [])
                except Exception as e:
                    log.warning("chat_list rows: %s", e)
                    rows = []
                try:
                    cnt = appdb.one(
                        c,
                        "SELECT COUNT(*) a, "
                        "SUM(CASE WHEN COALESCE(is_blocked,0)=1 THEN 1 ELSE 0 END) b, "
                        "SUM(CASE WHEN COALESCE(bot_blocked,0)=1 THEN 1 ELSE 0 END) l "
                        "FROM chats WHERE bot_id=?",
                        (bot_id,),
                    )
                except Exception:
                    cnt = None
            users = []
            for r in rows:
                tid = str(_g(r, "telegram_id") or "")
                users.append({
                    "id": str(_g(r, "id") or ""),
                    "telegramId": tid,
                    "name": str(_g(r, "name") or ""),
                    "username": str(_g(r, "username") or ""),
                    "languageCode": str(_g(r, "language_code") or ""),
                    "firstSeen": str(_g(r, "first_seen") or ""),
                    "botBlocked": bool(_g(r, "bot_blocked")),
                    "avatarColor": str(_g(r, "avatar_color") or "blue"),
                    "photoUrl": f"/api/media/chat/{bot_id}/{tid}",
                    "lastActive": str(_g(r, "last_active") or ""),
                    "lastMessage": str(_g(r, "last_message") or ""),
                    "isBlocked": bool(_g(r, "is_blocked")),
                    "messagesCount": int(_g(r, "messages_count") or 0),
                })
            a = int(_g(cnt, "a", 0) or 0) if cnt is not None else total
            b = int(_g(cnt, "b", 0) or 0) if cnt is not None else 0
            l = int(_g(cnt, "l", 0) or 0) if cnt is not None else 0
            return {
                "users": users,
                "total": total,
                "page": page,
                "totalPages": max(1, (total + limit - 1) // limit),
                "counts": {
                    "all": a,
                    "blocked": b,
                    "active": max(0, a - b - l),
                    "leftBot": l,
                },
            }
        except Exception as e:
            log.warning("chat_list robust: %s", e)
            return empty

    services.chat_list = chat_list
    log.info("chat_list robust handler applied")

apply()
