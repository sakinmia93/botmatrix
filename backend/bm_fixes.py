"""Runtime fixes applied on server boot: schema, dual-store Bot data bridge, plan reset label."""
from __future__ import annotations
import json
import logging
from datetime import datetime, timezone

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
            for sql in (
                "CREATE INDEX IF NOT EXISTS idx_tickets_user ON support_tickets(user_id)",
                "CREATE INDEX IF NOT EXISTS idx_ticket_replies_tid ON support_ticket_replies(ticket_id)",
                "CREATE INDEX IF NOT EXISTS idx_bot_data_bot ON bot_data(bot_id)",
            ):
                try:
                    c.execute(sql)
                except Exception:
                    pass
        log.info("schema ensured (tickets + bot_data)")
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
    except Exception as e:
        log.warning("plans patch: %s", e)


def _patch_bot_data() -> None:
    """Keep SQLAlchemy BotDataObject as source of truth (Database tab),
    mirror writes to appdb.bot_data, and fall back to appdb on read for legacy rows.
    """
    try:
        from backend.sandbox import context_objects as co
        BDO = getattr(co, "BotDataObject", None)
        if BDO is None:
            return

        _orig_save = BDO.saveData
        _orig_get = BDO.getData
        _orig_set = getattr(BDO, "set", None)
        _orig_get_key = getattr(BDO, "get", None)

        def _mirror_appdb(bot_id, name, data):
            try:
                from backend import appdb
                val = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, default=str)
                now = datetime.now(timezone.utc).isoformat()
                with appdb.db() as c:
                    c.execute(
                        "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                        (str(bot_id), str(name), val, now),
                    )
            except Exception as e:
                log.debug("appdb mirror: %s", e)

        def _appdb_get(bot_id, name):
            try:
                from backend import appdb
                with appdb.read() as c:
                    r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bot_id), str(name)))
                if not r:
                    return None
                val = r["value"] if isinstance(r, dict) else r[0]
                try:
                    return json.loads(val)
                except Exception:
                    return val
            except Exception:
                return None

        def saveData(self, name, data, *a, **kw):
            try:
                if _orig_set:
                    ok = _orig_set(self, name, data)
                else:
                    ok = _orig_save(self, name, data)
            except TypeError:
                ok = _orig_save(self, name, data)
            except Exception as e:
                log.warning("saveData sqlalchemy: %s", e)
                ok = False
            try:
                _mirror_appdb(getattr(self, "_bot_id", ""), name, data)
            except Exception:
                pass
            return ok if ok is not None else True

        def getData(self, name=None, *a, **kw):
            if name is None:
                try:
                    return _orig_get(self, None)
                except Exception:
                    return None
            try:
                if _orig_get_key:
                    val = _orig_get_key(self, name, None)
                else:
                    val = _orig_get(self, name)
                if val is not None:
                    return val
            except Exception as e:
                log.debug("getData sqlalchemy: %s", e)
            return _appdb_get(getattr(self, "_bot_id", ""), name)

        BDO.saveData = saveData
        BDO.getData = getData
        log.info("BotDataObject dual-store bridge applied (SQLAlchemy primary + appdb mirror)")
    except Exception as e:
        log.warning("bot data patch: %s", e)


def _patch_kv_merge() -> None:
    """Surface appdb.bot_data rows in Database tab alongside SQLAlchemy rows."""
    try:
        from backend import services
        _orig = services.kv_data

        def kv_data(uid: str, bot_id: str, q: dict | None = None) -> dict:
            result = _orig(uid, bot_id, q)
            try:
                q = q or {}
                scope = "user" if q.get("scope") == "user" else "bot"
                if scope != "bot":
                    return result
                from backend import appdb
                search = (q.get("search") or "").strip().lower()
                existing_keys = {str(r.get("key") or "") for r in (result.get("rows") or [])}
                extra = []
                with appdb.read() as c:
                    rows = appdb.rows(
                        c,
                        "SELECT key, value, updated_at FROM bot_data WHERE bot_id=? ORDER BY key LIMIT 1000",
                        (str(bot_id),),
                    )
                    # also try engine numeric id as bot_id string
                    if not rows:
                        try:
                            from backend import runtime
                            from backend.database import SessionLocal
                            db = SessionLocal()
                            try:
                                pk = runtime.engine_pk(bot_id, db)
                                if pk:
                                    rows = appdb.rows(
                                        c,
                                        "SELECT key, value, updated_at FROM bot_data WHERE bot_id=? ORDER BY key LIMIT 1000",
                                        (str(pk),),
                                    )
                            finally:
                                db.close()
                        except Exception:
                            pass
                    for r in rows or []:
                        k = str(r["key"] if isinstance(r, dict) else r[0])
                        if k in existing_keys or k.startswith("__"):
                            continue
                        raw_val = r["value"] if isinstance(r, dict) else r[1]
                        if search and search not in k.lower() and search not in str(raw_val).lower():
                            continue
                        val = raw_val
                        typ = "string"
                        try:
                            parsed = json.loads(val)
                            if isinstance(parsed, bool):
                                typ = "boolean"
                            elif isinstance(parsed, (int, float)):
                                typ = "number"
                            elif isinstance(parsed, (dict, list)):
                                typ = "json"
                            val = parsed if not isinstance(parsed, str) else parsed
                        except Exception:
                            pass
                        if not isinstance(val, str):
                            val = json.dumps(val, ensure_ascii=False, default=str)
                        extra.append({"id": f"appdb:{k}", "key": k, "value": str(val)[:20000], "type": typ, "source": "appdb"})
                        existing_keys.add(k)
                if extra:
                    rows_out = list(result.get("rows") or []) + extra
                    total = int(result.get("total") or 0) + len(extra)
                    counts = dict(result.get("counts") or {})
                    counts["bot"] = int(counts.get("bot") or 0) + len(extra)
                    lim = int(result.get("limit") or 25)
                    result = {
                        **result,
                        "rows": rows_out,
                        "total": total,
                        "counts": counts,
                        "totalPages": max(1, (total + lim - 1) // lim),
                    }
            except Exception as e:
                log.debug("kv merge appdb: %s", e)
            return result

        services.kv_data = kv_data
        log.info("kv_data appdb merge applied")
    except Exception as e:
        log.warning("kv merge: %s", e)


_ensure_schema()
_patch_plans()
_patch_bot_data()
_patch_kv_merge()
