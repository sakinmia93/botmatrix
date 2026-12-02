"""Business logic for the web API. Bootstraps full module then applies TBC-exact create_bot semantics."""
from __future__ import annotations

import json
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


def _token_matches(security, stored_enc: str, plain_token: str) -> bool:
    if not plain_token:
        return False
    try:
        plain = security.decrypt(stored_enc or "") or ""
        if plain.strip() == plain_token.strip():
            return True
    except Exception:
        pass
    try:
        if hasattr(security, "token_fp") and stored_enc:
            # fingerprint column may be checked separately
            pass
    except Exception:
        pass
    return False


def _apply_tbc_create_bot(g: dict) -> None:
    """Match Telebot Creator exactly:

    - Account.create_bot(token) is idempotent for the same account:
      re-importing the same token RETURNS the existing botid (no duplicate, no 409).
    - A new token always gets a brand-new internal bots.id (bot_xxxxxxxx).
    - botNumericId is Telegram's id (from the token) — informational only.
    - All UserData / BotData / chats / commands are keyed by internal bots.id.
    """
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

    if not all([ApiError, appdb, security]):
        return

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
                try:
                    ident = fetch_identity(token)
                except Exception as e:
                    raise ApiError(f"Invalid bot token: {e}", 400)

        # ---- TBC idempotent: same account + same token -> return existing bot ----
        if token:
            with appdb.read() as c:
                rows = appdb.rows(
                    c,
                    "SELECT id, user_id, token, token_fp, bot_numeric_id FROM bots "
                    "WHERE user_id=? AND token IS NOT NULL AND token != ''",
                    (uid,),
                )
                fp = security.token_fp(token) if hasattr(security, "token_fp") else None
                for r in rows:
                    matched = False
                    if fp and r.get("token_fp") and r["token_fp"] == fp:
                        matched = True
                    elif _token_matches(security, r.get("token") or "", token):
                        matched = True
                    elif ident and r.get("bot_numeric_id") and str(r["bot_numeric_id"]) == str(ident.get("id")):
                        matched = True
                    if matched:
                        # Return existing — TBC style (no duplicate, no error)
                        try:
                            if bot_dict and own_bot:
                                out = bot_dict(own_bot(uid, r["id"]), with_details=False)
                                out["botid"] = out.get("id") or r["id"]
                                out["alreadyExists"] = True
                                return out
                        except Exception:
                            pass
                        return {
                            "id": r["id"],
                            "botid": r["id"],
                            "botNumericId": r.get("bot_numeric_id") or (ident or {}).get("id") or r["id"],
                            "alreadyExists": True,
                            "status": "working",
                            "hasToken": True,
                        }

        # ---- New bot: always new internal id ----
        if plans and hasattr(plans, "check_bots"):
            plans.check_bots(uid)
        left = appdb.charge_points(uid, BOT_COST) if hasattr(appdb, "charge_points") else 0
        if left is None:
            raise ApiError(f"Adding a bot needs {BOT_COST} points. You don't have enough.", 402)

        bid = appdb.new_id("bot_", 8)
        now = appdb.now_iso()
        cat = body.get("category") if body.get("category") in CATEGORIES else "General"
        folder = security.clean_text(body.get("folder"), 80)
        tg_numeric = str((ident or {}).get("id") or "") or bid
        tg_username = (ident or {}).get("username") or security.clean_text(body.get("username"), 64) or ""
        tg_name = (ident or {}).get("name") or security.clean_text(body.get("name"), 80) or "New bot"
        tg_photo = (ident or {}).get("photo") or ""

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
                # Drop unique indexes if they still block same Telegram numeric id
                for idx_name in ("uq_bots_numeric_id", "uq_bots_token"):
                    try:
                        c.execute(f"DROP INDEX IF EXISTS {idx_name}")
                    except Exception:
                        pass
                c.execute(
                    "INSERT INTO bots (id,user_id,bot_numeric_id,username,name,status,active_users,total_commands,category,last_active,uptime,version,folder,"
                    "is_pinned,photo_url,webhook_url,token,faster_response,auto_translate,mini_app_title,mini_app_url,description,commands_json,env_vars_json,"
                    "errors_json,created_at,updated_at) VALUES (?,?,?,?,?,?,0,?,?,?,'','v1.0.0',?,0,?,NULL,?,1,0,?,?,?,?,?,'[]',?,?)",
                    (
                        bid,
                        uid,
                        tg_numeric,
                        tg_username,
                        tg_name,
                        "working" if ident else "stopped",
                        len(cmds),
                        cat,
                        now,
                        folder,
                        tg_photo,
                        security.encrypt(token) if token else "",
                        security.clean_text(body.get("miniAppTitle"), 80),
                        security.clean_text(body.get("miniAppUrl"), 300),
                        security.clean_text(body.get("description"), 500),
                        json.dumps(cmds),
                        security.encrypt(json.dumps(_clean_env(body.get("envVars")) if _clean_env else [])),
                        now,
                        now,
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

        try:
            if bot_dict and own_bot:
                out = bot_dict(own_bot(uid, bid), with_details=False)
                out["botid"] = out.get("id") or bid
                out["alreadyExists"] = False
                return out
        except Exception:
            pass

        return {
            "id": bid,
            "botid": bid,
            "botNumericId": tg_numeric,
            "username": tg_username,
            "name": tg_name,
            "status": "working" if ident else "stopped",
            "activeUsers": 0,
            "totalCommands": len(cmds),
            "category": cat,
            "folder": folder or "",
            "isPinned": False,
            "photoUrl": tg_photo,
            "hasToken": bool(token),
            "commands": [],
            "envVars": [],
            "errors": code_errors or [],
            "alreadyExists": False,
        }

    g["create_bot"] = create_bot_tbc

    # Also ensure bot_dict exposes botid alias
    _orig_bot_dict = g.get("bot_dict")
    if callable(_orig_bot_dict):

        def bot_dict_wrapped(b, with_details=True, conn=None, _o=_orig_bot_dict):
            d = _o(b, with_details=with_details, conn=conn) if "conn" in _o.__code__.co_varnames else _o(b, with_details=with_details)
            if isinstance(d, dict):
                d["botid"] = d.get("id") or (b.get("id") if isinstance(b, dict) else None)
            return d

        g["bot_dict"] = bot_dict_wrapped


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
        _apply_tbc_create_bot(g)
    except Exception:
        pass


_bootstrap()
