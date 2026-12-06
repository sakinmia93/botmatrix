"""Robust Database tab handlers — applied by bm_fixes / bootstrap."""
from __future__ import annotations
import json
import logging

log = logging.getLogger("bm_fixes")


def apply():
    try:
        from backend import services
    except Exception as e:
        log.warning("bm_kv_fix import services: %s", e)
        return

    def _safe_dec(v):
        v = v if isinstance(v, str) else ("" if v is None else str(v))
        try:
            j = json.loads(v)
        except Exception:
            return v, "string"
        if isinstance(j, bool):
            return ("true" if j else "false"), "boolean"
        if isinstance(j, (int, float)):
            return v, "number"
        if isinstance(j, str):
            return j, "string"
        if j is None:
            return "null", "string"
        return json.dumps(j, ensure_ascii=False, indent=2), "json"

    def _is_hidden(key: str) -> bool:
        k = str(key or "")
        if k.startswith("secret:"):
            return True
        if k in ("__webhook_secret", "__global_admins"):
            return True
        if k.startswith("__rl_") or k.startswith("__cache_"):
            return True
        return False

    def _appdb_bot_rows(bot_id: str, pk):
        out = []
        try:
            from backend import appdb
            ids = [str(bot_id)]
            if pk is not None:
                ids.append(str(pk))
            seen = set()
            with appdb.read() as c:
                for bid in ids:
                    rows = appdb.rows(
                        c,
                        "SELECT key, value, updated_at FROM bot_data WHERE bot_id=? ORDER BY key LIMIT 2000",
                        (bid,),
                    ) or []
                    for r in rows:
                        k = str(r["key"] if isinstance(r, dict) else r[0])
                        if k in seen or _is_hidden(k):
                            continue
                        seen.add(k)
                        raw = r["value"] if isinstance(r, dict) else r[1]
                        out.append({"id": f"appdb:{bid}:{k}", "key": k, "value": raw})
        except Exception as e:
            log.debug("appdb bot rows: %s", e)
        return out

    def kv_data(uid: str, bot_id: str, q: dict | None = None) -> dict:
        q = q or {}
        scope = "user" if q.get("scope") == "user" else "bot"
        empty = {
            "scope": scope, "rows": [], "total": 0, "page": 1, "totalPages": 1,
            "counts": {"bot": 0, "user": 0, "users": 0},
        }
        try:
            page = max(1, int(q.get("page") or 1))
            limit = min(1000, max(1, int(q.get("limit") or 25)))
        except Exception:
            page, limit = 1, 25
        search = (q.get("search") or "").strip().lower()
        try:
            from backend import models as em, runtime
            from backend.database import SessionLocal
            try:
                services.own_bot(uid, bot_id)
            except Exception:
                pass
            db = SessionLocal()
            try:
                try:
                    db.rollback()
                except Exception:
                    pass
                pk = runtime.engine_pk(bot_id, db)
                if not pk:
                    try:
                        pk = runtime.sync_bot(bot_id, db)
                    except Exception as se:
                        log.warning("kv_data sync_bot: %s", se)
                        try:
                            db.rollback()
                        except Exception:
                            pass
                        pk = runtime.engine_pk(bot_id, db)

                bot_vis = []
                user_vis = []
                if pk:
                    bot_rows_all = db.query(em.BotData).filter(em.BotData.bot_id == int(pk)).all()
                    user_rows_all = db.query(em.UserData).filter(em.UserData.bot_id == int(pk)).all()
                    bot_vis = [r for r in bot_rows_all if not _is_hidden(r.key)]
                    user_vis = [r for r in user_rows_all if not _is_hidden(r.key)]

                # Always merge appdb bot keys (Bot.saveData dual-write / legacy)
                sa_keys = {str(r.key) for r in bot_vis}
                for ar in _appdb_bot_rows(bot_id, pk):
                    if ar["key"] not in sa_keys:
                        class _R:
                            pass
                        o = _R()
                        o.id = ar["id"]
                        o.key = ar["key"]
                        o.value = ar["value"]
                        bot_vis.append(o)
                        sa_keys.add(ar["key"])

                counts = {
                    "bot": len(bot_vis),
                    "user": len(user_vis),
                    "users": len({getattr(r, "telegram_user_id", None) for r in user_vis}),
                }

                if scope == "bot":
                    rows = bot_vis
                    if search:
                        rows = [r for r in rows if search in str(r.key).lower() or search in str(getattr(r, "value", "")).lower()]
                    total = len(rows)
                    rows = sorted(rows, key=lambda r: str(r.key))[(page - 1) * limit: page * limit]
                    out = []
                    for r in rows:
                        val, typ = _safe_dec(r.value)
                        out.append({"id": str(r.id), "key": r.key, "value": str(val)[:20000], "type": typ})
                else:
                    if not pk:
                        return empty
                    rows = user_vis
                    uid_f = str(q.get("userId") or "").strip()
                    if uid_f.lstrip("-").isdigit():
                        tid = int(uid_f)
                        rows = [r for r in rows if int(r.telegram_user_id) == tid]
                    if search:
                        rows = [r for r in rows if search in str(r.key).lower() or search in str(r.value).lower()]
                    total = len(rows)
                    rows = sorted(rows, key=lambda r: (int(r.telegram_user_id), str(r.key)))[(page - 1) * limit: page * limit]
                    out = []
                    for r in rows:
                        val, typ = _safe_dec(r.value)
                        out.append({
                            "id": str(r.id), "userId": str(r.telegram_user_id),
                            "name": "", "username": "",
                            "key": r.key, "value": str(val)[:20000], "type": typ,
                        })
                return {
                    "scope": scope, "rows": out, "total": total, "page": page,
                    "totalPages": max(1, (total + limit - 1) // limit), "counts": counts,
                }
            finally:
                try:
                    db.close()
                except Exception:
                    pass
        except Exception as e:
            log.warning("kv_data robust: %s", e)
            return empty

    def kv_set(uid: str, bot_id: str, body: dict) -> dict:
        body = body or {}
        scope = "user" if body.get("scope") == "user" else "bot"
        key = str(body.get("key") or "").strip()
        from backend.errors import ApiError
        if not key:
            raise ApiError("A key is required.", 400)
        if key.startswith("secret:") or key in ("__webhook_secret", "__global_admins"):
            raise ApiError("That key is reserved by the platform.", 400)
        typ = body.get("type") or "string"
        text = "" if body.get("value") is None else str(body.get("value"))
        if typ == "number":
            try:
                n = float(text)
                val = json.dumps(int(n) if n.is_integer() and "." not in text and "e" not in text.lower() else n)
            except ValueError:
                raise ApiError("That is not a valid number.", 400)
        elif typ == "boolean":
            if text.strip().lower() not in ("true", "false"):
                raise ApiError("A boolean must be true or false.", 400)
            val = json.dumps(text.strip().lower() == "true")
        elif typ == "json":
            try:
                val = json.dumps(json.loads(text), ensure_ascii=False)
            except ValueError:
                raise ApiError("That is not valid JSON.", 400)
        else:
            val = json.dumps(text, ensure_ascii=False)
        if len(val) > 400_000:
            raise ApiError("That value is too large.", 400)
        try:
            services.own_bot(uid, bot_id)
        except Exception:
            pass
        from backend import models as em, runtime, appdb
        from backend.database import SessionLocal
        from datetime import datetime, timezone
        db = SessionLocal()
        try:
            try:
                db.rollback()
            except Exception:
                pass
            pk = runtime.engine_pk(bot_id, db)
            if not pk:
                pk = runtime.sync_bot(bot_id, db)
            if not pk:
                raise ApiError("Start the bot once so its database exists.", 400)
            if scope == "bot":
                row = db.query(em.BotData).filter_by(bot_id=int(pk), key=key).first()
                if row:
                    row.value = val
                else:
                    db.add(em.BotData(bot_id=int(pk), key=key, value=val))
                try:
                    now = datetime.now(timezone.utc).isoformat()
                    with appdb.db() as c:
                        for bid in (str(bot_id), str(pk)):
                            c.execute(
                                "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                                (bid, key, val, now),
                            )
                except Exception as me:
                    log.debug("kv_set appdb mirror: %s", me)
            else:
                tid = str(body.get("userId") or "")
                if not tid.lstrip("-").isdigit():
                    raise ApiError("A Telegram user ID is required.", 400)
                row = db.query(em.UserData).filter_by(bot_id=int(pk), telegram_user_id=int(tid), key=key).first()
                if row:
                    row.value = val
                else:
                    db.add(em.UserData(bot_id=int(pk), telegram_user_id=int(tid), key=key, value=val))
            db.commit()
        except ApiError:
            raise
        except Exception as e:
            log.warning("kv_set: %s", e)
            try:
                db.rollback()
            except Exception:
                pass
            raise ApiError("Could not save database row.", 500)
        finally:
            try:
                db.close()
            except Exception:
                pass
        return {"success": True}

    services.kv_data = kv_data
    services.kv_set = kv_set
    log.info("kv_data/kv_set robust Database-tab handlers applied (bot+user+appdb merge)")

apply()
