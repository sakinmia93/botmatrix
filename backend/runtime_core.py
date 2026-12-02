"""Bot runtime core — bootstrap + per-bot isolation + safe Telegram token."""
from __future__ import annotations

import logging
import urllib.request

log = logging.getLogger("runtime_core")

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "62f8c22a8a2b1e5fef8ff45bf8e3e524c68b11c2/backend/runtime_core.py"
)


def _real_telegram_token(token: str) -> str:
    """Engine may store token as 'REAL#platformBotId' for uniqueness; Telegram needs REAL only."""
    t = str(token or "")
    if "#" in t:
        return t.split("#", 1)[0]
    return t


def _row_dict(row):
    """sqlite3.Row / mapping / dict -> plain dict (Row has no .get)."""
    if row is None:
        return {}
    if isinstance(row, dict):
        return row
    try:
        return {k: row[k] for k in row.keys()}
    except Exception:
        try:
            return dict(row)
        except Exception:
            return {}


def _patch_sync_isolation(g: dict) -> None:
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
            b = _row_dict(b)
            u = appdb.one(c, "SELECT id, points FROM users WHERE id=?", (b.get("user_id"),))
            u = _row_dict(u)
        if not u:
            return None

        try:
            token = security.decrypt(b.get("token") or "") or ""
        except Exception:
            token = ""

        own = db is None
        db = db or SessionLocal()
        try:
            acc_email = f"{u.get('id')}@matrix.local"
            acc = db.query(em.Account).filter_by(email=acc_email).first()
            if not acc:
                acc = em.Account(
                    email=acc_email,
                    hashed_password="!",
                    points=int(u.get("points") or 0),
                )
                db.add(acc)
                db.flush()
            acc.points = int(u.get("points") or 0)

            # ONLY by public_id — never reuse another bot's engine row by token
            eb = db.query(em.Bot).filter_by(public_id=str(bot_id)).first()
            if not eb:
                engine_token = (token + "#" + str(bot_id)) if token else f"none:{bot_id}"
                eb = em.Bot(
                    public_id=str(bot_id),
                    owner_id=acc.id,
                    name=b.get("name") or "bot",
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
                    acc = db.query(em.Account).filter_by(email=acc_email).first()
                    if not acc:
                        acc = em.Account(
                            email=acc_email,
                            hashed_password="!",
                            points=int(u.get("points") or 0),
                        )
                        db.add(acc)
                        db.flush()
                    eb = db.query(em.Bot).filter_by(public_id=str(bot_id)).first()
                    if not eb:
                        engine_token = f"none:{bot_id}:{__import__('secrets').token_hex(4)}"
                        eb = em.Bot(
                            public_id=str(bot_id),
                            owner_id=acc.id,
                            name=b.get("name") or "bot",
                            token=engine_token,
                        )
                        db.add(eb)
                        db.flush()

            eb.owner_id = acc.id
            eb.name = b.get("name") or eb.name
            eb.username = (b.get("username") or "").lstrip("@")
            if token:
                want = token + "#" + str(bot_id)
                if (eb.token or "") != want:
                    try:
                        eb.token = want
                    except Exception:
                        pass
            eb.auto_translate = bool(b.get("auto_translate"))
            eb.faster_response = bool(b.get("faster_response"))
            eb.is_running = b.get("status") == "working"
            eb.deleted_at = None

            cmds = appdb.jload(b.get("commands_json"), [])
            want_cmds = {}
            for cmd in cmds or []:
                if not isinstance(cmd, dict):
                    continue
                name = str(cmd.get("name") or "").strip()
                if not name:
                    continue
                want_cmds[name] = cmd
                for al in cmd.get("aliases") or []:
                    al = str(al).strip()
                    if al and al not in want_cmds:
                        want_cmds[al] = cmd
            try:
                env_code_fn = g.get("_env_code")
                if callable(env_code_fn):
                    env = env_code_fn(appdb.jload(b.get("env_vars_json"), []))
                    if env:
                        want_cmds[".env"] = {"code": env}
            except Exception:
                pass

            have = {c.trigger: c for c in db.query(em.Command).filter_by(bot_id=eb.id).all()}
            for name, c in list(have.items()):
                if name not in want_cmds:
                    db.delete(c)
            for name, cmd in want_cmds.items():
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


def _patch_telegram_token_usage() -> None:
    """Ensure any code path using engine bot.token strips the #botid uniqueness suffix."""
    try:
        from backend.sandbox import runner

        _orig_run = runner.run_command

        def run_command(db, bot, account, command, update, secrets=None, options=None, **kw):
            try:
                tok = getattr(bot, "token", None)
                if isinstance(tok, str) and "#" in tok:
                    bot.token = _real_telegram_token(tok)
            except Exception:
                pass
            return _orig_run(db, bot, account, command, update, secrets=secrets, options=options, **kw)

        runner.run_command = run_command
    except Exception:
        log.exception("patch run_command token")

    try:
        from backend import tg as tgmod

        if hasattr(tgmod, "call"):
            _orig_call = tgmod.call

            def call(token, method, params=None, **kw):
                return _orig_call(_real_telegram_token(token), method, params, **kw)

            tgmod.call = call
        if hasattr(tgmod, "get_updates"):
            _orig_gu = tgmod.get_updates

            def get_updates(token, *a, **kw):
                return _orig_gu(_real_telegram_token(token), *a, **kw)

            tgmod.get_updates = get_updates
        if hasattr(tgmod, "drop_webhook"):
            _orig_dw = tgmod.drop_webhook

            def drop_webhook(token, *a, **kw):
                return _orig_dw(_real_telegram_token(token), *a, **kw)

            tgmod.drop_webhook = drop_webhook
    except Exception:
        pass


def _bootstrap():
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")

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

    try:
        _patch_telegram_token_usage()
    except Exception:
        log.exception("patch_telegram_token_usage")


_bootstrap()
