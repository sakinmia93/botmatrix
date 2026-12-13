"""ONE-TIME full data wipe. Runs once per deploy flag file, then never again."""
from __future__ import annotations
import logging
import os
from pathlib import Path

log = logging.getLogger("bm_fixes")

_FLAG = Path("/tmp/bm_wipe_done_v1")
# Also allow force via env
_FORCE = os.environ.get("BM_WIPE_ALL", "").strip() in ("1", "true", "yes", "YES")


def wipe_all() -> None:
    if _FLAG.exists() and not _FORCE:
        log.info("bm_wipe_once: already done, skip")
        return
    log.warning("bm_wipe_once: FULL DATABASE RESET starting")

    # 1) AppDB SQLite — delete all rows from known tables
    try:
        from backend import appdb
        tables = [
            "bot_data", "user_data", "bots", "users", "chats", "events",
            "support_tickets", "support_ticket_replies", "platform_settings",
            "commands", "transfers", "accounts", "kv", "sessions",
        ]
        with appdb.db() as c:
            # discover real tables
            try:
                rows = c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                found = []
                for r in rows or []:
                    name = r[0] if not isinstance(r, dict) else r.get("name")
                    if name and not str(name).startswith("sqlite_"):
                        found.append(str(name))
                if found:
                    tables = found
            except Exception:
                pass
            for t in tables:
                try:
                    c.execute(f"DELETE FROM {t}")
                    log.info("appdb cleared: %s", t)
                except Exception as e:
                    log.debug("appdb clear %s: %s", t, e)
        log.info("appdb wipe complete")
    except Exception as e:
        log.warning("appdb wipe: %s", e)

    # 2) Postgres — TRUNCATE all public tables
    try:
        from backend.database import engine
        from sqlalchemy import text
        with engine.begin() as conn:
            # drop unique on token so recreate is clean
            for s in (
                "ALTER TABLE IF EXISTS bots DROP CONSTRAINT IF EXISTS bots_token_key CASCADE",
                "DROP INDEX IF EXISTS bots_token_key CASCADE",
            ):
                try:
                    conn.execute(text(s))
                except Exception:
                    pass
            rows = conn.execute(text(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )).fetchall()
            names = [r[0] for r in (rows or []) if r and r[0]]
            if names:
                # TRUNCATE ... CASCADE all
                joined = ", ".join(f'"{n}"' for n in names)
                try:
                    conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE"))
                    log.info("postgres truncated %s tables: %s", len(names), names)
                except Exception as e:
                    log.warning("truncate all failed (%s); trying one-by-one", e)
                    for n in names:
                        try:
                            conn.execute(text(f'TRUNCATE TABLE "{n}" RESTART IDENTITY CASCADE'))
                            log.info("postgres cleared: %s", n)
                        except Exception as e2:
                            try:
                                conn.execute(text(f'DELETE FROM "{n}"'))
                                log.info("postgres deleted: %s", n)
                            except Exception as e3:
                                log.debug("postgres clear %s: %s", n, e3)
        log.info("postgres wipe complete")
    except Exception as e:
        log.warning("postgres wipe: %s", e)

    try:
        _FLAG.write_text("wiped")
    except Exception:
        pass
    log.warning("bm_wipe_once: FULL DATABASE RESET done")


# Auto-run on import
try:
    wipe_all()
except Exception as e:
    log.warning("bm_wipe_once failed: %s", e)
