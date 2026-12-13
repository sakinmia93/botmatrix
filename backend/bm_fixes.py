"""Runtime fixes loader — never PLACEHOLDER."""
from __future__ import annotations
import logging
import urllib.request

log = logging.getLogger("bm_fixes")

# Last known-good full bm_fixes (same-token multi-bot + dual-store base)
_GOOD_URLS = [
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/7220c913e27000e05279b016fa4ae7b036c5df03/backend/bm_fixes.py",
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/d31c6cb22cd0c3ab0186ebb3193bcd15a865eccf/backend/bm_fixes.py",
]

def _load_good() -> str | None:
    for url in _GOOD_URLS:
        try:
            with urllib.request.urlopen(url, timeout=45) as r:
                data = r.read().decode("utf-8", errors="replace")
            if len(data) > 5000 and "PLACEHOLDER" not in data and "_drop_token_unique" in data:
                log.info("bm_fixes loaded good body from %s (%s chars)", url.split("/")[5][:10], len(data))
                return data
        except Exception as e:
            log.warning("bm_fixes fetch %s: %s", url, e)
    return None


def _appdb_first_botdata() -> None:
    """Override Bot.saveData to always write appdb (Database tab) even if engine token unique fails."""
    try:
        from backend.sandbox import context_objects as co
        from backend.database import SessionLocal
        from backend import models as em, appdb
        import json as _json
        from datetime import datetime, timezone
        BDO = getattr(co, "BotDataObject", None)
        if BDO is None:
            return

        def _ids(self):
            pk = int(getattr(self, "_bot_id", 0) or 0)
            pub = str(getattr(self, "_public_id", "") or "")
            if not pub and pk:
                try:
                    db = SessionLocal()
                    try:
                        b = db.query(em.Bot).filter_by(id=pk).first()
                        if b and b.public_id:
                            pub = str(b.public_id)
                    finally:
                        db.close()
                except Exception:
                    pass
            return pk, pub

        def _app_set(bid, key, value):
            val = value if isinstance(value, str) else _json.dumps(value, ensure_ascii=False, default=str)
            now = datetime.now(timezone.utc).isoformat()
            with appdb.db() as c:
                c.execute(
                    "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                    (str(bid), str(key), val, now),
                )

        def set(self, key, value):
            pk, pub = _ids(self)
            try:
                if pub:
                    _app_set(pub, key, value)
                if pk:
                    _app_set(str(pk), key, value)
            except Exception as e:
                log.warning("BotData appdb set: %s", e)
            try:
                from backend.sandbox.context_objects import _encode
                db = SessionLocal()
                try:
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    row = db.query(em.BotData).filter_by(bot_id=pk, key=str(key)).first()
                    enc = _encode(value)
                    if row:
                        row.value = enc
                    else:
                        db.add(em.BotData(bot_id=pk, key=str(key), value=enc))
                    for obj in list(db.identity_map.values()):
                        if type(obj).__name__ == "Bot":
                            try:
                                db.expunge(obj)
                            except Exception:
                                pass
                    db.commit()
                except Exception as e:
                    log.debug("BotData pg optional: %s", e)
                    try:
                        db.rollback()
                    except Exception:
                        pass
                finally:
                    try:
                        db.close()
                    except Exception:
                        pass
            except Exception:
                pass
            return True

        def saveData(self, name, data, *a, **kw):
            return set(self, name, data)

        def get(self, key, default=None):
            from backend.sandbox.context_objects import _decode, _wrap_user_value
            pk, pub = _ids(self)
            for bid in (pub, str(pk) if pk else ""):
                if not bid:
                    continue
                try:
                    with appdb.read() as c:
                        r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (bid, str(key)))
                    if r:
                        v = r["value"] if isinstance(r, dict) else r[0]
                        try:
                            return _wrap_user_value(_json.loads(v))
                        except Exception:
                            return _wrap_user_value(v)
                except Exception:
                    pass
            try:
                db = SessionLocal()
                try:
                    row = db.query(em.BotData).filter_by(bot_id=pk, key=str(key)).first()
                    if row:
                        return _wrap_user_value(_decode(row.value))
                finally:
                    db.close()
            except Exception:
                pass
            return default

        def getData(self, name=None, *a, **kw):
            if name is not None:
                return get(self, name, None)
            return {}

        BDO.set = set
        BDO.saveData = saveData
        BDO.get = get
        BDO.getData = getData
        log.info("BotDataObject APPDB-FIRST applied")
    except Exception as e:
        log.warning("appdb-first botdata: %s", e)


def _free_duplicate_tokens() -> None:
    try:
        from backend.database import engine
        from sqlalchemy import text
        with engine.begin() as conn:
            for s in (
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key CASCADE",
                "DROP INDEX IF EXISTS bots_token_key CASCADE",
            ):
                try:
                    conn.execute(text(s))
                except Exception:
                    pass
            try:
                conn.execute(text(
                    "UPDATE bots b SET token = 'none:shared:' || b.id::text "
                    "WHERE b.token IS NOT NULL AND b.token NOT LIKE 'none:%' "
                    "AND EXISTS (SELECT 1 FROM bots b2 WHERE b2.token = b.token AND b2.id < b.id)"
                ))
            except Exception as e:
                log.debug("free tokens update: %s", e)
        log.info("duplicate tokens freed / unique dropped")
    except Exception as e:
        log.warning("free tokens: %s", e)


_body = _load_good()
if _body:
    try:
        exec(compile(_body, "bm_fixes_good.py", "exec"), globals())
    except Exception as e:
        log.warning("exec good bm_fixes: %s", e)
else:
    log.warning("no good bm_fixes body; applying minimal patches only")

# Always win: appdb-first + free tokens
try:
    _free_duplicate_tokens()
except Exception:
    pass
try:
    _appdb_first_botdata()
except Exception as e:
    log.warning("final appdb-first: %s", e)

log.info("bm_fixes loader done")
