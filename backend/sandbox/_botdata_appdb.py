"""Mirror Bot.saveData to appdb so Database tab always sees bot keys."""
from __future__ import annotations
import json
import logging
from datetime import datetime, timezone

log = logging.getLogger("bm_fixes")


def ensure_appdb_mirror(bot_data_obj, bot) -> None:
    if getattr(bot_data_obj, "_bm_appdb_mirror", False):
        return
    pub = str(getattr(bot, "public_id", None) or getattr(bot, "id", "") or "")
    pk = str(getattr(bot, "id", "") or "")
    orig_set = bot_data_obj.set
    orig_save = bot_data_obj.saveData
    orig_get = bot_data_obj.get

    def _write(key, value):
        val = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
        now = datetime.now(timezone.utc).isoformat()
        from backend import appdb
        with appdb.db() as c:
            for bid in {pub, pk}:
                if not bid:
                    continue
                c.execute(
                    "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                    (str(bid), str(key), val, now),
                )

    def set(key, value):
        try:
            _write(key, value)
        except Exception as e:
            log.warning("appdb mirror write: %s", e)
        try:
            return orig_set(key, value)
        except Exception as e:
            log.warning("engine BotData set: %s", e)
            try:
                bot_data_obj._db.rollback()
            except Exception:
                pass
            return True

    def saveData(name, data, *a, **kw):
        return set(name, data)

    def get(key, default=None):
        try:
            v = orig_get(key, None)
            if v is not None:
                return v
        except Exception:
            try:
                bot_data_obj._db.rollback()
            except Exception:
                pass
        try:
            from backend import appdb
            with appdb.read() as c:
                for bid in {pub, pk}:
                    if not bid:
                        continue
                    r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bid), str(key)))
                    if r:
                        raw = r["value"] if isinstance(r, dict) else r[0]
                        try:
                            from backend.sandbox.context_objects import _wrap_user_value
                            return _wrap_user_value(json.loads(raw))
                        except Exception:
                            try:
                                from backend.sandbox.context_objects import _wrap_user_value
                                return _wrap_user_value(raw)
                            except Exception:
                                return raw
        except Exception:
            pass
        return default

    bot_data_obj.set = set
    bot_data_obj.saveData = saveData
    bot_data_obj.get = get
    bot_data_obj._bm_appdb_mirror = True
    log.debug("appdb mirror enabled for bot %s", pub)
