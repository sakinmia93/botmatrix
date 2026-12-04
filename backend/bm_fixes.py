"""Runtime fixes applied on server boot: schema, Bot.saveData/getData, plan reset label."""
from __future__ import annotations
import logging
import time
from datetime import datetime, timedelta, timezone

log = logging.getLogger("bm_fixes")

def _ensure_schema() -> None:
    try:
        from backend import appdb
        with appdb.db() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS support_tickets (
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
                )"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS support_ticket_replies (
                    id TEXT PRIMARY KEY,
                    ticket_id TEXT,
                    user_id TEXT,
                    is_staff INTEGER DEFAULT 0,
                    message TEXT,
                    created_at TEXT,
                    author_name TEXT,
                    delivered_at TEXT,
                    seen_at TEXT
                )"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS bot_data (
                    bot_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT,
                    updated_at TEXT,
                    PRIMARY KEY (bot_id, key)
                )"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS platform_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )"""
            )
        log.info("schema ensured")
    except Exception as e:
        log.warning("schema: %s", e)

def _patch_plans() -> None:
    try:
        from backend import plans as _pl
        if not hasattr(_pl, "next_reset_label"):
            def next_reset_label(uid: str = None) -> str:
                try:
                    now = datetime.now(timezone.utc)
                    if now.month == 12:
                        nxt = datetime(now.year + 1, 1, 1, tzinfo=timezone.utc)
                    else:
                        nxt = datetime(now.year, now.month + 1, 1, tzinfo=timezone.utc)
                    return nxt.strftime("%Y-%m-%d")
                except Exception:
                    return "-"
            _pl.next_reset_label = next_reset_label
            log.info("next_reset_label patched")
        else:
            log.info("next_reset_label already present")
    except Exception as e:
        log.warning("plans patch: %s", e)

def _patch_bot_data() -> None:
    try:
        from backend.sandbox import context_objects as co
        import json
        BDO = getattr(co, "BotDataObject", None)
        if BDO is None:
            return
        def saveData(self, name, data, user=None):
            try:
                from backend import appdb
                val = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, default=str)
                now = datetime.now(timezone.utc).isoformat()
                with appdb.db() as c:
                    c.execute(
                        "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                        (str(self._bot_id), str(name), val, now),
                    )
                return True
            except Exception as e:
                log.warning("saveData: %s", e)
                return False
        def getData(self, name, user=None):
            try:
                from backend import appdb
                with appdb.read() as c:
                    r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(self._bot_id), str(name)))
                if not r:
                    return None
                val = r["value"] if isinstance(r, dict) else r[0]
                try:
                    return json.loads(val)
                except Exception:
                    return val
            except Exception as e:
                log.warning("getData: %s", e)
                return None
        BDO.saveData = saveData
        BDO.getData = getData
        log.info("BotDataObject saveData/getData patched")
    except Exception as e:
        log.warning("bot data patch: %s", e)

_ensure_schema()
_patch_plans()
_patch_bot_data()
