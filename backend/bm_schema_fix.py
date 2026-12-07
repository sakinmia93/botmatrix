"""Schema + global_admins + chats hardening on boot."""
from __future__ import annotations
import logging

log = logging.getLogger("bm_fixes")


def _ensure_all() -> None:
    try:
        from backend import appdb
        with appdb.db() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS global_admins (
                    user_id TEXT NOT NULL, telegram_id TEXT NOT NULL, added_at TEXT,
                    PRIMARY KEY (user_id, telegram_id))"""
            )
            try:
                c.execute("ALTER TABLE global_admins ADD COLUMN added_at TEXT")
            except Exception:
                pass

            c.execute(
                """CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, telegram_id TEXT NOT NULL,
                    name TEXT, username TEXT, avatar_color TEXT, photo_url TEXT,
                    last_active TEXT, last_message TEXT, is_blocked INTEGER DEFAULT 0,
                    messages_count INTEGER DEFAULT 1, bot_blocked INTEGER DEFAULT 0,
                    first_seen TEXT, language_code TEXT)"""
            )
            for col in (
                "bot_blocked INTEGER DEFAULT 0",
                "first_seen TEXT",
                "language_code TEXT",
                "avatar_color TEXT",
                "photo_url TEXT",
                "last_message TEXT",
                "messages_count INTEGER DEFAULT 1",
                "last_active TEXT",
                "name TEXT",
                "username TEXT",
                "is_blocked INTEGER DEFAULT 0",
            ):
                try:
                    c.execute(f"ALTER TABLE chats ADD COLUMN {col}")
                except Exception:
                    pass

            for sql in (
                "CREATE INDEX IF NOT EXISTS idx_chats_bot ON chats(bot_id)",
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_chats_bot_tg ON chats(bot_id, telegram_id)",
                "CREATE INDEX IF NOT EXISTS idx_events_bot_ts ON events(bot_id, ts)",
            ):
                try:
                    c.execute(sql)
                except Exception:
                    pass

            c.execute(
                """CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id TEXT, bot_id TEXT,
                    kind TEXT, tg_user TEXT, ts TEXT, ms INTEGER, cmd TEXT)"""
            )
            for col in ("ms INTEGER", "cmd TEXT"):
                try:
                    c.execute(f"ALTER TABLE events ADD COLUMN {col}")
                except Exception:
                    pass

            c.execute(
                """CREATE TABLE IF NOT EXISTS bot_data (
                    bot_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT, updated_at TEXT,
                    PRIMARY KEY (bot_id, key))"""
            )
            c.execute("""CREATE TABLE IF NOT EXISTS platform_settings (key TEXT PRIMARY KEY, value TEXT)""")
        log.info("bm_schema_fix: global_admins/chats/events/bot_data ensured")
    except Exception as e:
        log.warning("bm_schema_fix ensure: %s", e)


def apply():
    _ensure_all()
    try:
        from backend import services, appdb, security
        from backend.errors import ApiError

        def admins(uid):
            try:
                with appdb.read() as c:
                    try:
                        rows = appdb.rows(
                            c,
                            "SELECT telegram_id FROM global_admins WHERE user_id=? ORDER BY COALESCE(added_at,'')",
                            (uid,),
                        )
                    except Exception:
                        rows = appdb.rows(
                            c,
                            "SELECT telegram_id FROM global_admins WHERE user_id=?",
                            (uid,),
                        )
                return [r["telegram_id"] for r in (rows or [])]
            except Exception as e:
                log.warning("admins: %s", e)
                return []

        def add_admin(uid, tid):
            tid = security.clean_text(tid, 20)
            if not str(tid).isdigit():
                raise ApiError("Enter a numeric Telegram ID.", 400)
            if len(admins(uid)) >= 20:
                raise ApiError("Maximum 20 global admins.", 400)
            with appdb.db() as c:
                try:
                    c.execute(
                        "INSERT OR IGNORE INTO global_admins (user_id,telegram_id,added_at) VALUES (?,?,?)",
                        (uid, tid, appdb.now_iso()),
                    )
                except Exception:
                    c.execute(
                        "INSERT OR IGNORE INTO global_admins (user_id,telegram_id) VALUES (?,?)",
                        (uid, tid),
                    )
            return admins(uid)

        def remove_admin(uid, tid):
            tid = security.clean_text(tid, 20)
            with appdb.db() as c:
                c.execute("DELETE FROM global_admins WHERE user_id=? AND telegram_id=?", (uid, tid))
            return admins(uid)

        services.admins = admins
        services.add_admin = add_admin
        services.remove_admin = remove_admin
        log.info("admins()/add_admin/remove_admin patched (added_at safe)")
    except Exception as e:
        log.warning("bm_schema_fix admins patch: %s", e)

apply()
