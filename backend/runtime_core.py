"""Bot runtime core — bootstrap + per-bot data isolation (no token reuse)."""
from __future__ import annotations

import logging
import urllib.request

log = logging.getLogger("runtime_core")

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "62f8c22a8a2b1e5fef8ff45bf8e3e524c68b11c2/backend/runtime_core.py"
)


def _patch_sync_isolation(g: dict) -> None:
    """Each platform bot_id must map to its OWN engine bot + BotData/UserData.

    Stock sync_bot reuses engine rows by Telegram token, so two BotMatrix bots
    with the same token shared one database. TBC multi-instance needs isolation.
    """
    orig = g.get("sync_bot")
    if not callable(orig):
        return

    appdb = g.get("appdb")
    security = g.get("security")
    SessionLocal = g.get("SessionLocal")
    em = g.get("em")
    if not all([appdb, security, SessionLocal, em]):
        return

    def sync_bot_isolated(bot_id: str, db=None):
        with appdb.read() as c:
            b = appdb.one(c, "SELECT * FROM bots WHERE id=?", (bot_id,))
            if not b:
                return None
            u = appdb.one(c, "SELECT id, points FROM users WHERE id=?", (b["user_id"],))
        if not u:
            return None

        try:
            token = security.decrypt(b["token"] or "") or ""
        except Exception:
            token = ""

        own = db is None
        db = db or SessionLocal()
        try:
            acc_email = f"{u['id']}@matrix.local"
            acc = db.query(em.Account).filter_by(email=acc_email).first()
            if not acc:
                acc = em.Account(email=acc_email, hashed_password="!", points=int(u["points"] or 0))
                db.add(acc)
                db.flush()
            acc.points = int(u["points"] or 0)

            # ONLY match by public_id (= platform bot id). NEVER by token.
            eb = db.query(em.Bot).filter_by(public_id=str(bot_id)).first()
            if not eb:
                # Engine token column is unique — suffix with bot_id so same Telegram
                # token can exist on many isolated engine bots. Real token is stored
                # in appdb and used when calling Telegram API via other paths.
                engine_token = (token + "#" + str(bot_id)) if token else f"none:{bot_id}"
                eb = em.Bot(
                    public_id=str(bot_id),
                    owner_id=acc.id,
                    name=b["name"] or "bot",
                    token=engine_token,
                )
                db.add(eb)
                try:
                    db.flush()
                except Exception:
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    # Retry: get account again after rollback
                    acc = db.query(em.Account).filter_by(email=acc_email).first()
                    if not acc:
                        acc = em.Account(email=acc_email, hashed_password="!", points=int(u["points"] or 0))
                        db.add(acc)
                        db.flush()
                    eb = db.query(em.Bot).filter_by(public_id=str(bot_id)).first()
                    if not eb:
                        engine_token = f"none:{bot_id}:{__import__('secrets').token_hex(4)}"
                        eb = em.Bot(
                            public_id=str(bot_id),
                            owner_id=acc.id,
                            name=b["name"] or "bot",
                            token=engine_token,
                        )
                        db.add(eb)
                        db.flush()

            eb.owner_id = acc.id
            eb.name = b["name"] or eb.name
            eb.username = (b["username"] or "").lstrip("@")
            # Keep engine token unique; real token stays in appdb bots.token
            if token and not (eb.token or "").startswith(token + "#"):
                try:
                    eb.token = token + "#" + str(bot_id)
                except Exception:
                    pass
            eb.auto_translate = bool(b.get("auto_translate"))
            eb.faster_response = bool(b.get("faster_response"))
            eb.is_running = b.get("status") == "working"
            eb.deleted_at = None

            # Commands sync (same as stock)
            cmds = appdb.jload(b.get("commands_json"), [])
            want = {}
            for cmd in cmds:
                name = str(cmd.get("name") or "").strip()
                if not name:
                    continue
                want[name] = cmd
                for al in cmd.get("aliases") or []:
                    al = str(al).strip()
                    if al and al not in want:
                        want[al] = cmd
            try:
                env_code_fn = g.get("_env_code")
                if callable(env_code_fn):
                    env = env_code_fn(appdb.jload(b.get("env_vars_json"), []))
                    if env:
                        want[".env"] = {"code": env}
            except Exception:
                pass

            have = {c.trigger: c for c in db.query(em.Command).filter_by(bot_id=eb.id).all()}
            for name, c in list(have.items()):
                if name not in want:
                    db.delete(c)
            for name, cmd in want.items():
                code = cmd.get("code") or ""
                row = have.get(name)
                typ = "env" if name in ("~", ".env") else ("pre" if name == "@" else "command")
                if row is None:
                    db.add(em.Command(bot_id=eb.id, trigger=name, trigger_type=typ, code=code))
                else:
                    row.code = code
                    row.trigger_type = typ

            db.commit()
            return int(eb.id)
        except Exception:
            log.exception("sync_bot_isolated")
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

    g["sync_bot"] = sync_bot_isolated


def _bootstrap():
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")

    # TBC parity: do NOT wrap scalar options into {options, value}.
    src = src.replace(
        "opts = extra\n"
        "            if opts is not None and not isinstance(opts, dict):\n"
        "                opts = {\"options\": opts, \"value\": opts}\n"
        "            run_command(db, eb, acc, matched, update, secrets=secrets, options=opts)",
        "opts = extra  # keep scalar/dict as returned by match_command (TBC parity)\n"
        "            run_command(db, eb, acc, matched, update, secrets=secrets, options=opts)",
    )

    g = globals()
    exec(compile(src, __file__, "exec"), g)

    try:
        _patch_sync_isolation(g)
    except Exception:
        log.exception("patch_sync_isolation")


_bootstrap()
