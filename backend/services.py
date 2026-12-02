"""Business logic for the web API. Bootstraps full module then applies TBC-style multi-instance fix."""
from __future__ import annotations

import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "8c289deb6228817bb0c28e764459976d945d294a/backend/services.py"
)

_PLATFORM_KEY_PREFIXES = (
    "__",
    "secret:",
    "_platform",
    "_sys:",
    "_internal:",
)


def _is_platform_key(key: str) -> bool:
    k = str(key or "")
    if not k:
        return False
    for p in _PLATFORM_KEY_PREFIXES:
        if k.startswith(p):
            return True
    return False


def _apply_tbc_multi_instance(g: dict) -> None:
    """TBC-style: same Telegram token may create multiple independent BotMatrix bots.

    The stock create_bot rejects when bot_numeric_id or encrypted token already exists.
    We replace create_bot with a wrapper that skips those uniqueness checks and always
    inserts a new internal bots.id so data stays isolated per instance.
    """
    create_bot = g.get("create_bot")
    ApiError = g.get("ApiError")
    appdb = g.get("appdb")
    security = g.get("security")
    plans = g.get("plans")
    fetch_identity = g.get("fetch_identity")
    runtime = g.get("runtime")
    bot_dict = g.get("bot_dict")
    own_bot = g.get("own_bot")
    _clean_commands = g.get("_clean_commands")
    _check_code = g.get("_check_code")
    _clean_env = g.get("_clean_env")
    BOT_COST = g.get("BOT_COST", 0)
    CATEGORIES = g.get("CATEGORIES") or ["Operations", "General"]

    if not all([create_bot, ApiError, appdb, security]):
        return

    _orig = create_bot

    def create_bot_tbc(uid: str, body: dict) -> dict:
        body = dict(body or {})
        token = security.clean_text(body.get("token"), 200)
        is_clone = bool(body.get("isClone"))
        cmds = _clean_commands(body.get("commands") or []) if _clean_commands else (body.get("commands") or [])
        code_errors = _check_code(cmds) if (_check_code and cmds) else []
        ident = None
        if not token:
            if not is_clone:
                raise ApiError("Enter your bot token to continue.", 400)
        else:
            if fetch_identity:
                ident = fetch_identity(token)

        # NO uniqueness check — same token / same Telegram bot id is allowed (TBC style).
        # Each call creates a brand-new internal bot id.

        if plans and hasattr(plans, "check_bots"):
            plans.check_bots(uid)
        left = appdb.charge_points(uid, BOT_COST) if hasattr(appdb, "charge_points") else 0
        if left is None:
            raise ApiError(f"Adding a bot needs {BOT_COST} points. You don't have enough.", 402)

        bid = appdb.new_id("bot_", 8)
        now = appdb.now_iso()
        cat = body.get("category") if body.get("category") in CATEGORIES else "General"
        folder = security.clean_text(body.get("folder"), 80)

        try:
            with appdb.db() as c:
                if folder:
                    try:
                        c.execute(
                            "INSERT OR IGNORE INTO folders (id,user_id,name,created_at) VALUES (?,?,?,?)",
                            (appdb.new_id("fld_", 4), uid, folder, now),
                        )
                    except Exception:
                        pass
                c.execute(
                    "INSERT INTO bots (id,user_id,bot_numeric_id,username,name,status,active_users,total_commands,category,last_active,uptime,version,folder,"
                    "is_pinned,photo_url,webhook_url,token,faster_response,auto_translate,mini_app_title,mini_app_url,description,commands_json,env_vars_json,"
                    "errors_json,created_at,updated_at) VALUES (?,?,?,?,?,?,0,?,?,?,'','v1.0.0',?,0,?,NULL,?,1,0,?,?,?,?,?,'[]',?,?)",
                    (
                        bid,
                        uid,
                        (ident or {}).get("id") or bid,
                        (ident or {}).get("username") or security.clean_text(body.get("username"), 64) or "",
                        (ident or {}).get("name") or security.clean_text(body.get("name"), 80) or "New bot",
                        "stopped" if not ident else "working",
                        len(cmds),
                        cat,
                        now,
                        folder,
                        (ident or {}).get("photo") or "",
                        security.encrypt(token) if token else "",
                        security.clean_text(body.get("miniAppTitle"), 80),
                        security.clean_text(body.get("miniAppUrl"), 300),
                        security.clean_text(body.get("description"), 500),
                        __import__("json").dumps(cmds),
                        security.encrypt(__import__("json").dumps(_clean_env(body.get("envVars")) if _clean_env else [])),
                        now,
                        now,
                    ),
                )
        except Exception:
            try:
                with appdb.db() as c:
                    c.execute("UPDATE users SET points=points+? WHERE id=?", (BOT_COST, uid))
            except Exception:
                pass
            raise

        try:
            if token and hasattr(security, "token_fp"):
                with appdb.db() as c:
                    c.execute("UPDATE bots SET token_fp=? WHERE id=?", (security.token_fp(token), bid))
        except Exception:
            pass

        try:
            if runtime and hasattr(runtime, "sync_bot"):
                runtime.sync_bot(bid)
        except Exception:
            pass
        if ident and runtime and hasattr(runtime, "set_running"):
            try:
                runtime.set_running(bid, True)
            except Exception:
                pass

        try:
            appdb.notify(
                uid,
                "Bot added",
                f"{(ident or {}).get('name') or 'Your bot'} is ready.",
                "success",
                "bot:" + bid,
            )
        except Exception:
            pass

        try:
            if bot_dict and own_bot:
                return bot_dict(own_bot(uid, bid), with_details=False)
        except Exception:
            pass

        return {
            "id": bid,
            "botNumericId": (ident or {}).get("id") or bid,
            "username": (ident or {}).get("username") or "",
            "name": (ident or {}).get("name") or "New bot",
            "status": "working" if ident else "stopped",
            "activeUsers": 0,
            "totalCommands": 0,
            "category": cat,
            "folder": folder or "",
            "isPinned": False,
            "photoUrl": (ident or {}).get("photo") or "",
            "hasToken": bool(token),
            "commands": [],
            "envVars": [],
            "errors": code_errors or [],
        }

    g["create_bot"] = create_bot_tbc


def _bootstrap():
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    g = globals()
    exec(compile(src, __file__, "exec"), g)

    existing = g.get("_HIDDEN") or ("__", "secret:")
    if isinstance(existing, (tuple, list)):
        g["_HIDDEN"] = tuple(dict.fromkeys(list(existing) + list(_PLATFORM_KEY_PREFIXES)))
    else:
        g["_HIDDEN"] = _PLATFORM_KEY_PREFIXES

    _orig_kv = g.get("kv_data")
    if callable(_orig_kv):

        def kv_data(uid, bot_id, q=None, _o=_orig_kv):
            result = _o(uid, bot_id, q)
            if not isinstance(result, dict):
                return result
            rows = result.get("rows") or []
            clean = [
                r
                for r in rows
                if isinstance(r, dict) and not _is_platform_key(r.get("key") or "")
            ]
            result = dict(result)
            result["rows"] = clean
            result["total"] = len(clean)
            return result

        g["kv_data"] = kv_data

    try:
        _apply_tbc_multi_instance(g)
    except Exception:
        pass


_bootstrap()
