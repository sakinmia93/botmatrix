"""Runtime fixes: schema, dual-store, kv isolation, sync_bot token + data isolation."""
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
                    id TEXT PRIMARY KEY, name TEXT, email TEXT, message TEXT, category TEXT,
                    created_at TEXT, user_id TEXT, status TEXT DEFAULT 'open', subject TEXT,
                    department TEXT, priority TEXT DEFAULT 'normal', updated_at TEXT)"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS support_ticket_replies (
                    id TEXT PRIMARY KEY, ticket_id TEXT, user_id TEXT, is_staff INTEGER DEFAULT 0,
                    message TEXT, created_at TEXT, author_name TEXT, delivered_at TEXT, seen_at TEXT)"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS bot_data (
                    bot_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT, updated_at TEXT,
                    PRIMARY KEY (bot_id, key))"""
            )
            c.execute("""CREATE TABLE IF NOT EXISTS platform_settings (key TEXT PRIMARY KEY, value TEXT)""")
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


def _clear_engine_bot_data(db, engine_bot_id: int) -> None:
    try:
        from backend import models as em
        n1 = db.query(em.BotData).filter_by(bot_id=engine_bot_id).delete(synchronize_session=False)
        n2 = db.query(em.UserData).filter_by(bot_id=engine_bot_id).delete(synchronize_session=False)
        try:
            db.query(em.UserState).filter_by(bot_id=engine_bot_id).delete(synchronize_session=False)
        except Exception:
            pass
        log.info("cleared engine bot data pk=%s bot_data=%s user_data=%s", engine_bot_id, n1, n2)
    except Exception as e:
        log.warning("clear engine data: %s", e)


def _clear_appdb_bot_data(bot_keys) -> None:
    try:
        from backend import appdb
        with appdb.db() as c:
            for bid in bot_keys:
                if not bid:
                    continue
                c.execute("DELETE FROM bot_data WHERE bot_id=?", (str(bid),))
    except Exception as e:
        log.debug("clear appdb bot_data: %s", e)


def _patch_bot_data() -> None:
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
                try:
                    self._db.rollback()
                except Exception:
                    pass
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
                try:
                    self._db.rollback()
                except Exception:
                    pass
            return _appdb_get(getattr(self, "_bot_id", ""), name)

        BDO.saveData = saveData
        BDO.getData = getData
        log.info("BotDataObject dual-store bridge applied (SQLAlchemy primary + appdb mirror)")
    except Exception as e:
        log.warning("bot data patch: %s", e)


def _patch_kv_merge() -> None:
    try:
        from backend import services
        _orig = services.kv_data

        def kv_data(uid: str, bot_id: str, q: dict | None = None) -> dict:
            empty = {
                "scope": (q or {}).get("scope") or "bot",
                "rows": [], "total": 0, "page": 1, "totalPages": 1,
                "counts": {"bot": 0, "user": 0, "users": 0},
            }
            try:
                result = _orig(uid, bot_id, q)
            except Exception as e:
                log.warning("kv_data: %s", e)
                return empty
            try:
                rows = list(result.get("rows") or [])
                clean = []
                for r in rows:
                    k = str(r.get("key") or "")
                    if k.startswith("__") or k.startswith("none:"):
                        continue
                    clean.append(r)
                if len(clean) != len(rows):
                    total = int(result.get("total") or 0) - (len(rows) - len(clean))
                    counts = dict(result.get("counts") or {})
                    if result.get("scope") == "bot":
                        counts["bot"] = max(0, int(counts.get("bot") or 0) - (len(rows) - len(clean)))
                    lim = 25
                    result = {**result, "rows": clean, "total": max(0, total), "counts": counts,
                              "totalPages": max(1, (max(0, total) + lim - 1) // lim)}
            except Exception as e:
                log.debug("kv filter: %s", e)
            return result

        services.kv_data = kv_data
        log.info("kv_data isolation filter applied (no cross-bot appdb merge)")
    except Exception as e:
        log.warning("kv merge: %s", e)


def _patch_sync_bot() -> None:
    def _wrap(mod_name: str) -> None:
        try:
            import importlib
            mod = importlib.import_module(mod_name)
            orig = getattr(mod, "sync_bot", None)
            if not orig or getattr(orig, "_bm_token_fixed", False):
                return

            def sync_bot(bot_id, db=None):
                from backend import appdb, models as em, security
                from backend.database import SessionLocal
                with appdb.read() as c:
                    b = appdb.one(c, "SELECT * FROM bots WHERE id=?", (bot_id,))
                    if not b:
                        return None
                    u = appdb.one(c, "SELECT id, points FROM users WHERE id=?", (b["user_id"],))
                if not u:
                    return None
                token = security.decrypt(b["token"] or "")
                own = db is None
                db = db or SessionLocal()
                try:
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    acc_email = f"{u['id']}@matrix.local"
                    acc = db.query(em.Account).filter_by(email=acc_email).first()
                    if not acc:
                        acc = em.Account(email=acc_email, hashed_password="!", points=int(u["points"] or 0))
                        db.add(acc)
                        db.flush()
                    acc.points = int(u["points"] or 0)
                    eb = db.query(em.Bot).filter_by(public_id=bot_id).first()
                    by_tok = db.query(em.Bot).filter_by(token=token).first() if token else None
                    if by_tok and (not eb or by_tok.id != eb.id):
                        old_pub = str(by_tok.public_id or "")
                        if old_pub and old_pub != str(bot_id):
                            _clear_engine_bot_data(db, int(by_tok.id))
                            _clear_appdb_bot_data([old_pub, str(by_tok.id), str(bot_id)])
                            log.info("reclaimed token row pk=%s old_public=%s → %s (data cleared)", by_tok.id, old_pub, bot_id)
                        if eb and eb.id != by_tok.id:
                            try:
                                eb.token = f"none:reclaimed:{eb.id}"
                                eb.public_id = f"orphan-{eb.id}-{bot_id}"[:64]
                                db.flush()
                            except Exception:
                                try:
                                    db.rollback()
                                except Exception:
                                    pass
                                eb = None
                        by_tok.public_id = bot_id
                        eb = by_tok
                    if not eb:
                        eb = em.Bot(public_id=bot_id, owner_id=acc.id, name=b["name"] or "bot",
                                    token=token or f"none:{bot_id}")
                        db.add(eb)
                        try:
                            db.flush()
                        except Exception:
                            try:
                                db.rollback()
                            except Exception:
                                pass
                            eb = db.query(em.Bot).filter_by(token=token).first() if token else None
                            if not eb:
                                eb = db.query(em.Bot).filter_by(public_id=bot_id).first()
                            if not eb:
                                raise
                            if str(eb.public_id or "") != str(bot_id):
                                _clear_engine_bot_data(db, int(eb.id))
                                _clear_appdb_bot_data([str(eb.public_id or ""), str(eb.id), str(bot_id)])
                            eb.public_id = bot_id
                    eb.owner_id = acc.id
                    eb.name = b["name"] or eb.name
                    eb.username = (b["username"] or "").lstrip("@")
                    if token and eb.token != token:
                        clash = db.query(em.Bot).filter(em.Bot.token == token, em.Bot.id != eb.id).first()
                        if clash:
                            clash.token = f"none:moved:{clash.id}"
                            try:
                                db.flush()
                            except Exception:
                                try:
                                    db.rollback()
                                except Exception:
                                    pass
                        eb.token = token
                    try:
                        eb.auto_translate = bool(b["auto_translate"])
                    except Exception:
                        pass
                    try:
                        eb.faster_response = bool(b["faster_response"])
                    except Exception:
                        pass
                    try:
                        eb.is_running = b["status"] == "working"
                    except Exception:
                        pass
                    eb.deleted_at = None
                    try:
                        cmds = appdb.jload(b["commands_json"], [])
                    except Exception:
                        cmds = []
                    want = {}
                    for cmd in cmds or []:
                        name = str((cmd or {}).get("name") or "").strip()
                        if not name:
                            continue
                        want[name] = cmd
                        for al in (cmd.get("aliases") or []):
                            al = str(al).strip()
                            if al and al not in want:
                                want[al] = cmd
                    have = {c.trigger: c for c in db.query(em.Command).filter_by(bot_id=eb.id).all()}
                    for name, c in list(have.items()):
                        if name not in want:
                            db.delete(c)
                    for name, cmd in want.items():
                        code = (cmd or {}).get("code") or ""
                        row = have.get(name)
                        typ = "env" if name in ("~", ".env") else ("pre" if name == "@" else "command")
                        if row is None:
                            db.add(em.Command(bot_id=eb.id, trigger=name, trigger_type=typ, code=code))
                        elif row.code != code:
                            row.code = code
                    db.commit()
                    return int(eb.id)
                except Exception as e:
                    log.warning("sync_bot fixed: %s", e)
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    try:
                        return orig(bot_id, None if own else db)
                    except Exception as e2:
                        log.warning("sync_bot orig fallback: %s", e2)
                        try:
                            db.rollback()
                        except Exception:
                            pass
                        return None
                finally:
                    if own:
                        try:
                            db.close()
                        except Exception:
                            pass

            sync_bot._bm_token_fixed = True
            mod.sync_bot = sync_bot
            log.info("sync_bot isolation fix applied on %s", mod_name)
        except Exception as e:
            log.warning("sync_bot patch %s: %s", mod_name, e)

    _wrap("backend.runtime")
    try:
        _wrap("backend.runtime_core")
    except Exception:
        pass


def _patch_send_text() -> None:
    """bot.sendMessage(Bot.getData(key)) must send 1 not \"1\" for numeric values."""
    try:
        from backend.telegram import bot_wrapper as bw
        def _to_json_str(v):
            import json as _json
            if v is None:
                return ""
            if type(v).__name__ in ("_TBCNum", "_TBCOptionalStr") or (
                not isinstance(v, (str, bytes, int, float, bool, dict, list, tuple))
                and hasattr(v, "_v")
            ):
                try:
                    v = v._v
                except Exception:
                    pass
                if v is None:
                    return ""
            if isinstance(v, bool):
                return "true" if v else "false"
            if isinstance(v, (int, float)):
                if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
                    return str(int(v))
                return str(v)
            if isinstance(v, str):
                return v
            if (
                type(v).__name__ not in ("MessageObject", "MsgFacade", "CallbackQueryObject", "_AttrDict", "_TBCOptionalStr")
                and not isinstance(v, (dict, list))
                and hasattr(v, "status_code") and hasattr(v, "text")
                and not hasattr(v, "message_id") and not hasattr(v, "update_type")
            ):
                try:
                    sc = getattr(v, "status_code", None)
                    body = str(getattr(v, "text", "") or "")
                    if len(body) > 3500:
                        body = body[:3500] + "…"
                    return f"<{sc}> {body}"
                except Exception:
                    pass
            try:
                if hasattr(v, "_raw") and callable(getattr(v, "__str__", None)):
                    s = str(v)
                    if s and s != "None":
                        return s
            except Exception:
                pass
            try:
                return _json.dumps(v, ensure_ascii=False, default=str)
            except TypeError:
                return str(v)
        bw._to_json_str = _to_json_str
        log.info("sendMessage text coerce fixed (_TBCNum no extra quotes)")
    except Exception as e:
        log.warning("send text patch: %s", e)


_ensure_schema()
_patch_plans()
_patch_bot_data()
_patch_kv_merge()
_patch_sync_bot()
_patch_send_text()
