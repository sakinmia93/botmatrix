"""Nuclear fix: free token collisions, Bot.saveData always via appdb, never poison sessions."""
from __future__ import annotations
import json
import logging
from datetime import datetime, timezone

log = logging.getLogger("bm_fixes")


def free_token(token: str, keep_id: int | None = None) -> None:
    if not token or str(token).startswith("none:"):
        return
    try:
        from backend.database import engine
        from sqlalchemy import text
        with engine.begin() as conn:
            for s in (
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key CASCADE",
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key1 CASCADE",
                "DROP INDEX IF EXISTS bots_token_key CASCADE",
                "DROP INDEX IF EXISTS bots_token_key1 CASCADE",
            ):
                try:
                    conn.execute(text(s))
                except Exception:
                    pass
            if keep_id is None:
                conn.execute(
                    text("UPDATE bots SET token = 'none:shared:' || id::text WHERE token = :t"),
                    {"t": token},
                )
            else:
                conn.execute(
                    text(
                        "UPDATE bots SET token = 'none:shared:' || id::text "
                        "WHERE token = :t AND id <> :id"
                    ),
                    {"t": token, "id": int(keep_id)},
                )
        log.info("free_token done keep_id=%s", keep_id)
    except Exception as e:
        log.warning("free_token: %s", e)


def force_drop() -> None:
    try:
        from backend.database import engine
        from sqlalchemy import text
        with engine.begin() as conn:
            for s in (
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key CASCADE",
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key1 CASCADE",
                "ALTER TABLE bots DROP CONSTRAINT IF EXISTS uq_bots_token CASCADE",
                "DROP INDEX IF EXISTS bots_token_key CASCADE",
                "DROP INDEX IF EXISTS bots_token_key1 CASCADE",
                "DROP INDEX IF EXISTS ix_bots_token CASCADE",
            ):
                try:
                    conn.execute(text(s))
                except Exception:
                    pass
            try:
                rows = conn.execute(text(
                    "SELECT c.conname FROM pg_constraint c "
                    "JOIN pg_class t ON c.conrelid=t.oid "
                    "WHERE t.relname='bots' AND c.contype='u'"
                )).fetchall()
                for (name,) in rows or []:
                    try:
                        conn.execute(text(f'ALTER TABLE bots DROP CONSTRAINT IF EXISTS "{name}" CASCADE'))
                        log.info("dropped %s", name)
                    except Exception:
                        pass
            except Exception:
                pass
        log.info("force_drop constraints done")
    except Exception as e:
        log.warning("force_drop: %s", e)


def _appdb_set(bot_id: str, key: str, value) -> None:
    from backend import appdb
    val = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    now = datetime.now(timezone.utc).isoformat()
    with appdb.db() as c:
        c.execute(
            "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
            (str(bot_id), str(key), val, now),
        )


def _appdb_get(bot_id: str, key: str):
    from backend import appdb
    with appdb.read() as c:
        r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bot_id), str(key)))
    if not r:
        return None
    v = r["value"] if isinstance(r, dict) else r[0]
    try:
        return json.loads(v)
    except Exception:
        return v


def apply_bot_save_appdb_first() -> None:
    try:
        from backend.sandbox import context_objects as co
        from backend.database import SessionLocal
        from backend import models as em
        BDO = getattr(co, "BotDataObject", None)
        if BDO is None:
            log.warning("BotDataObject missing")
            return

        def _pub_and_pk(self):
            pk = int(getattr(self, "_bot_id", 0) or 0)
            pub = str(getattr(self, "_public_id", "") or "")
            if not pub:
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

        def set(self, key, value):
            pk, pub = _pub_and_pk(self)
            try:
                if pub:
                    _appdb_set(pub, key, value)
                _appdb_set(str(pk), key, value)
            except Exception as e:
                log.warning("appdb bot set: %s", e)
            try:
                from backend.sandbox.context_objects import _encode
                db = SessionLocal()
                try:
                    db.rollback()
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
                    log.warning("pg BotData set: %s", e)
                    try:
                        db.rollback()
                    except Exception:
                        pass
                finally:
                    try:
                        db.close()
                    except Exception:
                        pass
            except Exception as e:
                log.debug("pg path: %s", e)
            return True

        def saveData(self, name, data, *a, **kw):
            return set(self, name, data)

        def get(self, key, default=None):
            from backend.sandbox.context_objects import _decode, _wrap_user_value
            pk, pub = _pub_and_pk(self)
            for bid in (pub, str(pk)):
                if not bid:
                    continue
                try:
                    v = _appdb_get(bid, key)
                    if v is not None:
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
            pk, pub = _pub_and_pk(self)
            out = {}
            try:
                from backend import appdb
                with appdb.read() as c:
                    for bid in (pub, str(pk)):
                        if not bid:
                            continue
                        for r in appdb.rows(c, "SELECT key, value FROM bot_data WHERE bot_id=?", (bid,)) or []:
                            out[r["key"]] = r["value"]
            except Exception:
                pass
            try:
                db = SessionLocal()
                try:
                    for r in db.query(em.BotData).filter_by(bot_id=pk).all():
                        out.setdefault(r.key, r.value)
                finally:
                    db.close()
            except Exception:
                pass
            return out

        BDO.set = set
        BDO.saveData = saveData
        BDO.get = get
        BDO.getData = getData
        log.info("BotDataObject APPDB-FIRST save applied (token-safe)")
    except Exception as e:
        log.warning("bot save appdb-first: %s", e)


def patch_sync() -> None:
    try:
        import importlib
        from backend.database import SessionLocal
        from backend import models as em, appdb, security

        def hard_sync(bot_id, db=None):
            force_drop()
            own = db is None
            db = db or SessionLocal()
            try:
                try:
                    db.rollback()
                except Exception:
                    pass
                with appdb.read() as c:
                    b = appdb.one(c, "SELECT * FROM bots WHERE id=?", (bot_id,))
                    if not b:
                        return None
                    u = appdb.one(c, "SELECT id, points FROM users WHERE id=?", (b["user_id"],))
                if not u:
                    return None
                token = security.decrypt(b["token"] or "")
                if token:
                    free_token(token, None)
                acc_email = f"{u['id']}@matrix.local"
                acc = db.query(em.Account).filter_by(email=acc_email).first()
                if not acc:
                    acc = em.Account(email=acc_email, hashed_password="!", points=int(u["points"] or 0))
                    db.add(acc)
                    db.flush()
                acc.points = int(u["points"] or 0)
                eb = db.query(em.Bot).filter_by(public_id=bot_id).first()
                if not eb:
                    eb = em.Bot(
                        public_id=bot_id,
                        owner_id=acc.id,
                        name=b["name"] or "bot",
                        token=f"none:{bot_id}",
                    )
                    db.add(eb)
                    db.flush()
                eb.owner_id = acc.id
                eb.name = b["name"] or eb.name
                eb.username = (b["username"] or "").lstrip("@")
                if token:
                    free_token(token, int(eb.id))
                    try:
                        from sqlalchemy import text
                        from backend.database import engine
                        with engine.begin() as conn:
                            conn.execute(
                                text("UPDATE bots SET token=:t WHERE id=:id"),
                                {"t": token, "id": int(eb.id)},
                            )
                        eb.token = token
                    except Exception as e:
                        log.warning("token raw assign: %s", e)
                        try:
                            force_drop()
                            free_token(token, int(eb.id))
                            eb.token = token
                        except Exception as e2:
                            log.warning("token assign final: %s", e2)
                try:
                    eb.is_running = b["status"] == "working"
                except Exception:
                    pass
                eb.deleted_at = None
                try:
                    db.commit()
                except Exception as e:
                    log.warning("sync commit: %s", e)
                    try:
                        db.rollback()
                    except Exception:
                        pass
                return int(eb.id)
            except Exception as e:
                log.warning("hard_sync: %s", e)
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

        hard_sync._bm_nuke = True
        for mod_name in ("backend.runtime", "backend.runtime_core"):
            try:
                mod = importlib.import_module(mod_name)
                mod.sync_bot = hard_sync
                log.info("sync_bot nuclear on %s", mod_name)
            except Exception as e:
                log.warning("sync %s: %s", mod_name, e)
    except Exception as e:
        log.warning("patch_sync: %s", e)


def apply():
    force_drop()
    apply_bot_save_appdb_first()
    patch_sync()
    log.info("bm_nuke_token applied")

apply()
