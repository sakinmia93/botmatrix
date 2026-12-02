"""Bot runtime core — isolation + token strip + single-owner per Telegram token."""
from __future__ import annotations

import logging
import urllib.request

log = logging.getLogger("runtime_core")

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "62f8c22a8a2b1e5fef8ff45bf8e3e524c68b11c2/backend/runtime_core.py"
)


def _real_telegram_token(token: str) -> str:
    """Engine may store REAL#platformBotId; Telegram API needs REAL only."""
    t = str(token or "")
    if "#" in t:
        return t.split("#", 1)[0]
    return t


def _row_dict(row):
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
        token = _real_telegram_token(token)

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

            eb = db.query(em.Bot).filter_by(public_id=str(bot_id)).first()
            if not eb:
                # Unique engine token: REAL#platformId (stripped before any Telegram call)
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

            # Ensure a minimal /start so bots always respond (TBC-style online check)
            if "/start" not in want_cmds and "start" not in want_cmds:
                want_cmds["/start"] = {
                    "name": "/start",
                    "code": (
                        "Bot.sendMessage(\n"
                        "  \"👋 Bot is online.\\n\\n"
                        "Add more commands in Bot Studio.\"\n"
                        ")\n"
                    ),
                }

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


def _patch_single_token_owner(g: dict) -> None:
    appdb = g.get("appdb")
    security = g.get("security")
    stop_worker = g.get("stop_worker")
    set_running = g.get("set_running")
    if not all([appdb, security, stop_worker, set_running]):
        return

    def _same_token_siblings(bot_id: str, real_token: str):
        out = []
        if not real_token:
            return out
        with appdb.read() as c:
            rows = appdb.rows(
                c,
                "SELECT id, token, status, user_id FROM bots WHERE id!=? AND token IS NOT NULL AND token!=''",
                (str(bot_id),),
            )
        for r in rows or []:
            r = _row_dict(r)
            try:
                tok = security.decrypt(r.get("token") or "") or ""
            except Exception:
                tok = ""
            tok = _real_telegram_token(tok)
            if tok and tok == real_token:
                out.append(r)
        return out

    def _claim_token(bot_id: str, real_token: str, force_webhook_clear: bool = True) -> int:
        """Stop siblings sharing this Telegram token. Returns number stopped."""
        if not real_token:
            return 0
        stopped = 0
        for sib in _same_token_siblings(bot_id, real_token):
            sid = str(sib.get("id") or "")
            if not sid or sid == str(bot_id):
                continue
            try:
                stop_worker(sid)
            except Exception:
                log.exception("stop sibling worker %s", sid)
            try:
                with appdb.db() as c:
                    c.execute(
                        "UPDATE bots SET status='stopped', uptime='', updated_at=? WHERE id=?",
                        (appdb.now_iso(), sid),
                    )
            except Exception:
                log.exception("mark sibling stopped %s", sid)
            try:
                sync = g.get("sync_bot")
                if callable(sync):
                    sync(sid)
            except Exception:
                pass
            log.info("token claim: stopped sibling bot_id=%s (token moved to %s)", sid, bot_id)
            stopped += 1

        if force_webhook_clear and (stopped > 0):
            try:
                from backend import tg

                tg.call(real_token, "deleteWebhook", {"drop_pending_updates": False}, timeout=10)
            except Exception:
                log.exception("deleteWebhook before claim")
        return stopped

    _orig = set_running

    def set_running_claim(bot_id: str, running: bool, db=None):
        bot_id = str(bot_id)
        if running:
            # If this bot is already polling, do NOT re-claim / restart (avoids drop loop)
            workers = g.get("_workers") or {}
            stopping = g.get("_stopping") or set()
            if bot_id in workers and bot_id not in stopping:
                return _orig(bot_id, running, db)

            real_token = ""
            try:
                with appdb.read() as c:
                    b = appdb.one(c, "SELECT token FROM bots WHERE id=?", (bot_id,))
                b = _row_dict(b)
                real_token = _real_telegram_token(security.decrypt(b.get("token") or "") or "")
            except Exception:
                real_token = ""
            try:
                _claim_token(bot_id, real_token, force_webhook_clear=True)
            except Exception:
                log.exception("claim_token %s", bot_id)
        return _orig(bot_id, running, db)

    g["set_running"] = set_running_claim

    _orig_resume = g.get("resume_all")
    if callable(_orig_resume):

        def resume_all_dedupe():
            with appdb.read() as c:
                rows = appdb.rows(
                    c,
                    "SELECT id, token, updated_at FROM bots WHERE status='working' ORDER BY updated_at DESC",
                )
            seen = set()
            for r in rows or []:
                r = _row_dict(r)
                bid = str(r.get("id") or "")
                try:
                    tok = _real_telegram_token(security.decrypt(r.get("token") or "") or "")
                except Exception:
                    tok = ""
                if tok and tok in seen:
                    try:
                        with appdb.db() as c:
                            c.execute(
                                "UPDATE bots SET status='stopped', uptime='', updated_at=? WHERE id=?",
                                (appdb.now_iso(), bid),
                            )
                        log.info("resume_all: skipped duplicate token bot_id=%s", bid)
                    except Exception:
                        pass
                    continue
                if tok:
                    seen.add(tok)
                try:
                    g["set_running"](bid, True)
                except Exception:
                    log.exception("resume %s", bid)

        g["resume_all"] = resume_all_dedupe


def _patch_telegram_token_usage(g: dict) -> None:
    """Strip #platformId from every Telegram-facing token path."""

    # 1) run_command — sandbox BotWrapper uses bot.token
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

    # 2) process_update / _run_pipeline — strip before any handler
    try:
        _orig_pipeline = g.get("_run_pipeline")
        if callable(_orig_pipeline):

            def _run_pipeline_strip(db, eb, bot_id, owner, update):
                try:
                    if eb is not None and isinstance(getattr(eb, "token", None), str) and "#" in eb.token:
                        eb.token = _real_telegram_token(eb.token)
                except Exception:
                    pass
                return _orig_pipeline(db, eb, bot_id, owner, update)

            g["_run_pipeline"] = _run_pipeline_strip
    except Exception:
        log.exception("patch _run_pipeline token")

    # 3) tg helpers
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
        if hasattr(tgmod, "get_me"):
            _orig_gm = tgmod.get_me

            def get_me(token, *a, **kw):
                return _orig_gm(_real_telegram_token(token), *a, **kw)

            tgmod.get_me = get_me
    except Exception:
        pass

    # 4) BotWrapper constructor if importable
    try:
        from backend.sandbox import context_objects as co

        BW = getattr(co, "BotWrapper", None)
        if BW is not None and not getattr(BW, "_bm_token_patched", False):
            _orig_init = BW.__init__

            def __init__(self, token, *a, **kw):
                return _orig_init(self, _real_telegram_token(token), *a, **kw)

            BW.__init__ = __init__
            BW._bm_token_patched = True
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
        _patch_single_token_owner(g)
    except Exception:
        log.exception("patch_single_token_owner")

    try:
        _patch_telegram_token_usage(g)
    except Exception:
        log.exception("patch_telegram_token_usage")


_bootstrap()
