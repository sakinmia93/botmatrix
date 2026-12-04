"""Critical BM fixes: support tickets schema + plan resetsOn + BotData SQL fallback."""
from __future__ import annotations
import json, logging, time, uuid
log = logging.getLogger("bm_fixes")

def ensure_schema():
    try:
        from backend import appdb
        with appdb.db() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS support_tickets (
                id TEXT PRIMARY KEY, name TEXT, email TEXT, message TEXT, category TEXT,
                created_at TEXT, user_id TEXT, status TEXT DEFAULT 'open',
                subject TEXT, department TEXT, priority TEXT DEFAULT 'normal', updated_at TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS support_ticket_replies (
                id TEXT PRIMARY KEY, ticket_id TEXT, user_id TEXT, is_staff INTEGER DEFAULT 0,
                message TEXT, created_at TEXT, author_name TEXT, delivered_at TEXT, seen_at TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS bot_data (
                bot_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT, PRIMARY KEY (bot_id, key))""")
            try: c.commit()
            except Exception: pass
        log.info("bm_fixes schema ok")
    except Exception as e:
        log.warning("schema: %s", e)

def patch_plan_resets():
    try:
        from backend import plans as pl
        if not hasattr(pl, "next_reset_label"):
            def next_reset_label(uid=None):
                import datetime as dt
                now = dt.datetime.utcnow()
                if now.month == 12:
                    nxt = dt.datetime(now.year+1, 1, 1)
                else:
                    nxt = dt.datetime(now.year, now.month+1, 1)
                return nxt.strftime("%Y-%m-%d")
            pl.next_reset_label = next_reset_label
            log.info("next_reset_label patched")
    except Exception as e:
        log.warning("plan patch: %s", e)

def patch_bot_data():
    try:
        from backend.sandbox import context_objects as co
        BD = getattr(co, "BotDataObject", None)
        if BD is None:
            return
        def _save(self, name, data, user=None):
            from backend import appdb
            key = str(name)
            val = json.dumps(data) if not isinstance(data, str) else data
            with appdb.db() as c:
                c.execute("INSERT OR REPLACE INTO bot_data (bot_id, key, value) VALUES (?,?,?)",
                          (str(getattr(self, "_bot_id", "")), key, val))
                try: c.commit()
                except Exception: pass
            return True
        def _get(self, name, user=None):
            from backend import appdb
            with appdb.read() as c:
                r = c.execute("SELECT value FROM bot_data WHERE bot_id=? AND key=?",
                              (str(getattr(self, "_bot_id", "")), str(name))).fetchone()
            if not r:
                return None
            try:
                return json.loads(r[0] if not isinstance(r, dict) else r["value"])
            except Exception:
                return r[0] if not isinstance(r, dict) else r["value"]
        BD.saveData = _save
        BD.getData = _get
        log.info("BotDataObject saveData/getData patched")
    except Exception as e:
        log.warning("bot_data patch: %s", e)

def apply():
    ensure_schema()
    patch_plan_resets()
    patch_bot_data()

apply()
