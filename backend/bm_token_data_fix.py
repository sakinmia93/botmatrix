"""Strong token-unique drop, clean BotData sessions, language map."""
from __future__ import annotations
import json
import logging
from datetime import datetime, timezone

log = logging.getLogger("bm_fixes")


def force_drop_token_unique() -> bool:
    ok = False
    try:
        from backend.database import engine
        from sqlalchemy import text
        stmts = [
            'ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key CASCADE',
            'ALTER TABLE bots DROP CONSTRAINT IF EXISTS bots_token_key1 CASCADE',
            'ALTER TABLE bots DROP CONSTRAINT IF EXISTS uq_bots_token CASCADE',
            'DROP INDEX IF EXISTS bots_token_key CASCADE',
            'DROP INDEX IF EXISTS bots_token_key1 CASCADE',
            'DROP INDEX IF EXISTS ix_bots_token CASCADE',
            'DROP INDEX IF EXISTS uq_bots_token CASCADE',
        ]
        with engine.begin() as conn:
            for s in stmts:
                try:
                    conn.execute(text(s))
                    ok = True
                except Exception as e:
                    log.debug("drop stmt: %s", e)
            try:
                rows = conn.execute(text("""
                    SELECT c.conname
                    FROM pg_constraint c
                    JOIN pg_class t ON c.conrelid = t.oid
                    JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY (c.conkey)
                    WHERE t.relname = 'bots' AND c.contype = 'u' AND a.attname = 'token'
                """)).fetchall()
                for (name,) in rows or []:
                    try:
                        conn.execute(text(f'ALTER TABLE bots DROP CONSTRAINT IF EXISTS "{name}" CASCADE'))
                        log.info("dropped constraint %s", name)
                        ok = True
                    except Exception as e:
                        log.debug("drop con: %s", e)
            except Exception as e:
                log.debug("discover: %s", e)
            try:
                rows = conn.execute(text("""
                    SELECT indexname FROM pg_indexes
                    WHERE tablename = 'bots' AND indexdef ILIKE '%token%'
                      AND (indexdef ILIKE '%UNIQUE%' OR indexname ILIKE '%token%')
                """)).fetchall()
                for (name,) in rows or []:
                    try:
                        conn.execute(text(f'DROP INDEX IF EXISTS "{name}" CASCADE'))
                        log.info("dropped index %s", name)
                        ok = True
                    except Exception as e:
                        log.debug("drop idx: %s", e)
            except Exception as e:
                log.debug("idx discover: %s", e)
        log.info("force_drop_token_unique done ok=%s", ok)
    except Exception as e:
        log.warning("force_drop_token_unique: %s", e)
    return ok


def clear_other_tokens(db, token: str, keep_id: int) -> None:
    if not token:
        return
    try:
        from backend import models as em
        others = db.query(em.Bot).filter(em.Bot.token == token, em.Bot.id != keep_id).all()
        for o in others:
            o.token = f"none:shared:{o.id}"
            log.info("cleared token on engine bot id=%s", o.id)
        if others:
            db.flush()
    except Exception as e:
        log.warning("clear_other_tokens: %s", e)


def apply_botdata_clean_session() -> None:
    try:
        from backend.sandbox import context_objects as co
        from backend.database import SessionLocal
        from backend import models as em
        BDO = getattr(co, "BotDataObject", None)
        if BDO is None:
            return

        def set(self, key, value):
            from backend.sandbox.context_objects import _encode
            db = SessionLocal()
            try:
                try:
                    db.rollback()
                except Exception:
                    pass
                bid = int(self._bot_id)
                row = db.query(em.BotData).filter_by(bot_id=bid, key=str(key)).first()
                enc = _encode(value)
                if row:
                    row.value = enc
                else:
                    db.add(em.BotData(bot_id=bid, key=str(key), value=enc))
                db.commit()
            except Exception as e:
                log.warning("BotData set clean: %s", e)
                try:
                    db.rollback()
                except Exception:
                    pass
                try:
                    self._db.rollback()
                except Exception:
                    pass
                return False
            finally:
                try:
                    db.close()
                except Exception:
                    pass
            try:
                from backend import appdb
                pub = None
                bdb = SessionLocal()
                try:
                    bb = bdb.query(em.Bot).filter_by(id=int(self._bot_id)).first()
                    if bb:
                        pub = bb.public_id
                finally:
                    bdb.close()
                val = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
                now = datetime.now(timezone.utc).isoformat()
                with appdb.db() as c:
                    for bid in {str(self._bot_id), str(pub) if pub else ""}:
                        if not bid:
                            continue
                        c.execute(
                            "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                            (bid, str(key), val, now),
                        )
            except Exception as e:
                log.debug("appdb mirror: %s", e)
            return True

        def saveData(self, name, data, *a, **kw):
            return set(self, name, data)

        def get(self, key, default=None):
            from backend.sandbox.context_objects import _decode, _wrap_user_value
            db = SessionLocal()
            try:
                row = db.query(em.BotData).filter_by(bot_id=int(self._bot_id), key=str(key)).first()
                if row:
                    return _wrap_user_value(_decode(row.value))
                try:
                    from backend import appdb
                    with appdb.read() as c:
                        r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(self._bot_id), str(key)))
                        if not r:
                            bb = db.query(em.Bot).filter_by(id=int(self._bot_id)).first()
                            if bb and bb.public_id:
                                r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bb.public_id), str(key)))
                    if r:
                        val = r["value"] if isinstance(r, dict) else r[0]
                        try:
                            return _wrap_user_value(json.loads(val))
                        except Exception:
                            return _wrap_user_value(val)
                except Exception:
                    pass
                return default
            except Exception as e:
                log.debug("BotData get: %s", e)
                return default
            finally:
                try:
                    db.close()
                except Exception:
                    pass

        def getData(self, name=None, *a, **kw):
            if name is None:
                db = SessionLocal()
                try:
                    rows = db.query(em.BotData).filter_by(bot_id=int(self._bot_id)).all()
                    return {r.key: r.value for r in rows}
                except Exception:
                    return {}
                finally:
                    try:
                        db.close()
                    except Exception:
                        pass
            return get(self, name, None)

        BDO.set = set
        BDO.saveData = saveData
        BDO.get = get
        BDO.getData = getData
        log.info("BotDataObject clean-session save/get applied")
    except Exception as e:
        log.warning("botdata clean session: %s", e)


def patch_sync_token_assign() -> None:
    try:
        import importlib
        from backend.database import SessionLocal
        from backend import models as em, appdb, security

        def hard_sync(bot_id, db=None):
            force_drop_token_unique()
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
                acc_email = f"{u['id']}@matrix.local"
                acc = db.query(em.Account).filter_by(email=acc_email).first()
                if not acc:
                    acc = em.Account(email=acc_email, hashed_password="!", points=int(u["points"] or 0))
                    db.add(acc)
                    db.flush()
                acc.points = int(u["points"] or 0)
                eb = db.query(em.Bot).filter_by(public_id=bot_id).first()
                if not eb:
                    if token:
                        clear_other_tokens(db, token, -1)
                    eb = em.Bot(
                        public_id=bot_id,
                        owner_id=acc.id,
                        name=b["name"] or "bot",
                        token=token or f"none:{bot_id}",
                    )
                    db.add(eb)
                    try:
                        db.flush()
                    except Exception:
                        force_drop_token_unique()
                        db.rollback()
                        clear_other_tokens(db, token, -1)
                        eb = em.Bot(
                            public_id=bot_id,
                            owner_id=acc.id,
                            name=b["name"] or "bot",
                            token=token or f"none:{bot_id}",
                        )
                        db.add(eb)
                        db.flush()
                eb.owner_id = acc.id
                eb.name = b["name"] or eb.name
                eb.username = (b["username"] or "").lstrip("@")
                if token:
                    clear_other_tokens(db, token, int(eb.id))
                    try:
                        eb.token = token
                        db.flush()
                    except Exception:
                        force_drop_token_unique()
                        try:
                            db.rollback()
                        except Exception:
                            pass
                        eb = db.query(em.Bot).filter_by(public_id=bot_id).first()
                        if eb:
                            clear_other_tokens(db, token, int(eb.id))
                            eb.token = token
                try:
                    eb.is_running = b["status"] == "working"
                except Exception:
                    pass
                eb.deleted_at = None
                db.commit()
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

        for mod_name in ("backend.runtime", "backend.runtime_core"):
            try:
                mod = importlib.import_module(mod_name)
                if getattr(getattr(mod, "sync_bot", None), "_bm_token_hard", False):
                    continue
                hard_sync._bm_token_hard = True
                mod.sync_bot = hard_sync
                log.info("sync_bot hard token on %s", mod_name)
            except Exception as e:
                log.warning("sync wrap %s: %s", mod_name, e)
    except Exception as e:
        log.warning("patch_sync_token: %s", e)


def patch_lang() -> None:
    try:
        from backend import services
        extra = {
            "en": "English", "bn": "Bengali", "hi": "Hindi", "ar": "Arabic", "ru": "Russian",
            "es": "Spanish", "pt": "Portuguese", "tr": "Turkish", "id": "Indonesian", "ur": "Urdu",
            "fr": "French", "de": "German", "it": "Italian", "zh": "Chinese", "ja": "Japanese",
            "ko": "Korean", "vi": "Vietnamese", "th": "Thai", "ms": "Malay", "fa": "Persian",
            "uk": "Ukrainian", "pl": "Polish", "nl": "Dutch", "sv": "Swedish", "ro": "Romanian",
            "cs": "Czech", "el": "Greek", "he": "Hebrew", "fi": "Finnish", "hu": "Hungarian",
            "ta": "Tamil", "te": "Telugu", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi",
            "ne": "Nepali", "si": "Sinhala", "my": "Burmese",
        }
        def _lang_name(code: str) -> str:
            c = (code or "").lower().replace("_", "-").split("-")[0].strip()
            if not c:
                return "Unknown"
            return extra.get(c) or c.upper()
        services._lang_name = _lang_name
        log.info("language name map expanded")
    except Exception as e:
        log.warning("lang patch: %s", e)


def apply():
    force_drop_token_unique()
    apply_botdata_clean_session()
    patch_sync_token_assign()
    patch_lang()
    log.info("bm_token_data_fix applied")

apply()
