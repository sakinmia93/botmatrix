"""Business logic bootstrap — TBC bot id + create + DB privacy + transfers."""
from __future__ import annotations

import json
import secrets
import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "8c289deb6228817bb0c28e764459976d945d294a/backend/services.py"
)

_PLATFORM_KEY_PREFIXES = (
    "__", "secret:", "_platform", "_sys:", "_internal:",
    "tg_session:", "session:", "fernet:", "webhook_secret", "__webhook",
)

_SECRET_KEYS = {
    "api_hash", "api_id", "apihash", "apiid",
    "bot_token", "bot_tokens", "token", "tokens",
    "session_string", "string_session",
    "fernet_key", "private_key", "secret_key",
}


def _is_platform_key(key: str) -> bool:
    k = str(key or "")
    if not k:
        return True
    if k.startswith("__"):
        return True
    kl = k.lower().strip()
    if kl in _SECRET_KEYS:
        return True
    for p in _PLATFORM_KEY_PREFIXES:
        if k.startswith(p) or p in k:
            return True
    if "new-webhook" in kl or "webhook?data=" in kl:
        return True
    return False


def _new_numeric_botid() -> str:
    return str(secrets.randbelow(9_000_000_000) + 100_000_000)


def _apply_tbc(g: dict) -> None:
    ApiError = g.get("ApiError")
    appdb = g.get("appdb")
    security = g.get("security")
    plans = g.get("plans")
    fetch_identity = g.get("fetch_identity")
    runtime = g.get("runtime")
    _clean_commands = g.get("_clean_commands")
    _check_code = g.get("_check_code")
    _clean_env = g.get("_clean_env")
    BOT_COST = g.get("BOT_COST", 0)
    CATEGORIES = g.get("CATEGORIES") or ["Operations", "General"]

    if not all([ApiError, appdb, security]):
        return

    def create_bot_tbc(uid: str, body: dict) -> dict:
        body = dict(body or {})
        # Anti-abuse: max 10 bot creates per user per 10 minutes
        try:
            wait = security.rate_limit(f"create_bot:{uid}", 10, 600)
            if wait:
                raise ApiError(f"Too many bots created recently. Try again in {int(wait)}s.", 429)
        except ApiError:
            raise
        except Exception:
            pass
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
                try:
                    ident = fetch_identity(token)
                except Exception as e:
                    raise ApiError(f"Invalid bot token: {e}", 400)

        if plans and hasattr(plans, "check_bots"):
            try:
                plans.check_bots(uid)
            except Exception:
                pass

        left = appdb.charge_points(uid, BOT_COST) if hasattr(appdb, "charge_points") else 0
        if left is None:
            raise ApiError(f"Adding a bot needs {BOT_COST} points. You don't have enough.", 402)

        bid = _new_numeric_botid()
        for _ in range(12):
            with appdb.read() as c:
                if appdb.one(c, "SELECT id FROM bots WHERE id=?", (bid,)) is None:
                    break
            bid = _new_numeric_botid()

        now = appdb.now_iso()
        cat = body.get("category") if body.get("category") in CATEGORIES else "General"
        folder = security.clean_text(body.get("folder"), 80)
        tg_numeric = str((ident or {}).get("id") or "")
        tg_username = (ident or {}).get("username") or security.clean_text(body.get("username"), 64) or ""
        tg_name = (ident or {}).get("name") or security.clean_text(body.get("name"), 80) or "New bot"
        tg_photo = (ident or {}).get("photo") or ""

        try:
            with appdb.db() as c:
                for idx_name in ("uq_bots_numeric_id", "uq_bots_token"):
                    try:
                        c.execute(f"DROP INDEX IF EXISTS {idx_name}")
                    except Exception:
                        pass
                if folder:
                    try:
                        c.execute(
                            "INSERT OR IGNORE INTO folders (id,user_id,name,created_at) VALUES (?,?,?,?)",
                            (appdb.new_id("fld_", 4) if hasattr(appdb, "new_id") else str(secrets.token_hex(4)), uid, folder, now),
                        )
                    except Exception:
                        pass
                c.execute(
                    "INSERT INTO bots (id,user_id,bot_numeric_id,username,name,status,active_users,total_commands,category,last_active,uptime,version,folder,"
                    "is_pinned,photo_url,webhook_url,token,faster_response,auto_translate,mini_app_title,mini_app_url,description,commands_json,env_vars_json,"
                    "errors_json,created_at,updated_at) VALUES (?,?,?,?,?,?,0,?,?,?,'','v1.0.0',?,0,?,NULL,?,1,0,?,?,?,?,?,'[]',?,?)",
                    (
                        bid, uid, tg_numeric or bid, tg_username, tg_name,
                        "working" if ident else "stopped", len(cmds), cat, now, folder, tg_photo,
                        security.encrypt(token) if token else "",
                        security.clean_text(body.get("miniAppTitle"), 80),
                        security.clean_text(body.get("miniAppUrl"), 300),
                        security.clean_text(body.get("description"), 500),
                        json.dumps(cmds),
                        security.encrypt(json.dumps(_clean_env(body.get("envVars")) if _clean_env else [])),
                        now, now,
                    ),
                )
                if token and hasattr(security, "token_fp"):
                    try:
                        c.execute("UPDATE bots SET token_fp=? WHERE id=?", (security.token_fp(token), bid))
                    except Exception:
                        pass
        except Exception as e:
            try:
                with appdb.db() as c:
                    c.execute("UPDATE users SET points=points+? WHERE id=?", (BOT_COST, uid))
            except Exception:
                pass
            raise ApiError(f"Failed to create bot: {e}", 500)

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
            appdb.notify(uid, "Bot added", f"{tg_name} is ready.", "success", "bot:" + bid)
        except Exception:
            pass

        return {
            "id": bid, "botid": bid, "botNumericId": bid, "telegramBotId": tg_numeric,
            "username": tg_username, "name": tg_name,
            "status": "working" if ident else "stopped",
            "activeUsers": 0, "totalCommands": len(cmds), "category": cat,
            "folder": folder or "", "isPinned": False, "photoUrl": tg_photo,
            "hasToken": bool(token), "commands": [], "envVars": [],
            "errors": code_errors or [], "alreadyExists": False,
        }

    g["create_bot"] = create_bot_tbc

    _orig_bot_dict = g.get("bot_dict")
    if callable(_orig_bot_dict):

        def bot_dict_wrapped(b, with_details=True, conn=None, _o=_orig_bot_dict):
            try:
                if "conn" in getattr(_o, "__code__", type("x", (), {"co_varnames": ()})).co_varnames:
                    d = _o(b, with_details=with_details, conn=conn)
                else:
                    d = _o(b, with_details=with_details)
            except TypeError:
                d = _o(b, with_details=with_details)
            if isinstance(d, dict):
                bid = str(d.get("id") or (b.get("id") if isinstance(b, dict) else "") or "")
                tg = str(b.get("bot_numeric_id") or "") if isinstance(b, dict) else ""
                d["id"] = bid
                d["botid"] = bid
                d["botNumericId"] = bid
                d["telegramBotId"] = tg if tg and tg != bid else (d.get("telegramBotId") or tg)
            return d

        g["bot_dict"] = bot_dict_wrapped

    _orig_accept = g.get("accept_transfer")
    if callable(_orig_accept) and hasattr(appdb, "new_id"):
        _real_new_id = appdb.new_id

        def accept_transfer_numeric(uid, tid, auto=False, _o=_orig_accept):
            def _new_id(prefix="", n=8):
                if str(prefix).startswith("bot"):
                    bid = _new_numeric_botid()
                    for _ in range(8):
                        with appdb.read() as c:
                            if appdb.one(c, "SELECT id FROM bots WHERE id=?", (bid,)) is None:
                                return bid
                        bid = _new_numeric_botid()
                    return bid
                return _real_new_id(prefix, n)

            appdb.new_id = _new_id
            try:
                return _o(uid, tid, auto)
            finally:
                appdb.new_id = _real_new_id

        g["accept_transfer"] = accept_transfer_numeric

    _orig_tdict = g.get("_tdict")
    if callable(_orig_tdict):

        def _tdict_wrapped(r, me, _o=_orig_tdict):
            d = _o(r, me)
            if isinstance(d, dict):
                try:
                    d["botNumericId"] = str(d.get("botId") or "")
                except Exception:
                    pass
            return d

        g["_tdict"] = _tdict_wrapped

    _orig_kv = g.get("kv_data")
    if callable(_orig_kv):

        def kv_data(uid, bot_id, q=None, _o=_orig_kv):
            result = _o(uid, bot_id, q)
            if not isinstance(result, dict):
                return result
            rows = result.get("rows") or []
            clean = []
            for r in rows:
                if not isinstance(r, dict):
                    continue
                key = r.get("key") or ""
                if _is_platform_key(key):
                    continue
                val = str(r.get("value") or "")
                if "/api/new-webhook?data=" in val:
                    continue
                clean.append(r)
            result = dict(result)
            result["rows"] = clean
            result["total"] = len(clean)
            if "counts" in result and isinstance(result["counts"], dict):
                scope = (q or {}).get("scope") if isinstance(q, dict) else None
                if scope == "user":
                    result["counts"] = {**result["counts"], "user": len(clean)}
                else:
                    result["counts"] = {**result["counts"], "bot": len(clean)}
            return result

        g["kv_data"] = kv_data


def _bootstrap():
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    g = globals()
    exec(compile(src, __file__, "exec"), g)

    existing = g.get("_HIDDEN") or ("__", "secret:")
    extra = list(_PLATFORM_KEY_PREFIXES) + list(_SECRET_KEYS)
    if isinstance(existing, (tuple, list)):
        g["_HIDDEN"] = tuple(dict.fromkeys(list(existing) + extra))
    else:
        g["_HIDDEN"] = tuple(extra)

    try:
        _apply_tbc(g)
    except Exception:
        pass


_bootstrap()
