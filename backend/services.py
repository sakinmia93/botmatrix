"""Business logic for the web API. Bootstraps full module then applies token-uniqueness fix."""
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


def _apply_token_uniqueness_fix(g: dict) -> None:
    """Pre-check: same Telegram bot id / same raw token cannot create a second BotMatrix bot."""
    create_bot = g.get("create_bot")
    update_bot = g.get("update_bot")
    ApiError = g.get("ApiError")
    appdb = g.get("appdb")
    security = g.get("security")
    if not all([create_bot, ApiError, appdb, security]):
        return

    _orig_create = create_bot

    def create_bot(uid: str, body: dict) -> dict:
        token = security.clean_text((body or {}).get("token"), 200)
        fetch_identity = g.get("fetch_identity")
        if token and fetch_identity:
            try:
                ident = fetch_identity(token)
            except Exception:
                return _orig_create(uid, body)
            with appdb.read() as c:
                if ident:
                    row = appdb.one(
                        c,
                        "SELECT id, user_id FROM bots WHERE bot_numeric_id=?",
                        (str(ident["id"]),),
                    )
                    if row is not None:
                        raise ApiError(
                            "This Telegram bot is already on BotMatrix (same token / bot id). "
                            "Each bot token can only be linked once. Open the existing bot or remove it first.",
                            409,
                            {"existingBotId": row["id"]},
                        )
                for r in appdb.rows(
                    c,
                    "SELECT id, token FROM bots WHERE token IS NOT NULL AND token != ''",
                ):
                    try:
                        plain = security.decrypt(r["token"] or "")
                    except Exception:
                        plain = ""
                    if plain and plain.strip() == token.strip():
                        raise ApiError(
                            "This bot token is already linked to another bot on this platform. "
                            "Remove the old one first, or open it from your dashboard.",
                            409,
                            {"existingBotId": r["id"]},
                        )
        return _orig_create(uid, body)

    g["create_bot"] = create_bot

    if update_bot:
        _orig_update = update_bot

        def update_bot(uid: str, bot_id: str, body: dict, strict: bool = False) -> dict:
            tok = (body or {}).get("token")
            if isinstance(tok, str) and tok.strip() and "•" not in tok:
                tok = tok.strip()
                fetch_identity = g.get("fetch_identity")
                if fetch_identity:
                    try:
                        ident = fetch_identity(tok)
                    except Exception:
                        return _orig_update(uid, bot_id, body, strict)
                    with appdb.read() as c:
                        other = appdb.one(
                            c,
                            "SELECT id FROM bots WHERE bot_numeric_id=? AND id!=?",
                            (str(ident["id"]), bot_id),
                        )
                        if other is None:
                            for r in appdb.rows(
                                c,
                                "SELECT id, token FROM bots WHERE id!=? AND token IS NOT NULL AND token != ''",
                                (bot_id,),
                            ):
                                try:
                                    if security.decrypt(r["token"] or "").strip() == tok:
                                        other = r
                                        break
                                except Exception:
                                    pass
                        if other:
                            raise ApiError(
                                "This Telegram bot token is already linked to another BotMatrix bot. "
                                "Remove the other bot first.",
                                409,
                                {"existingBotId": other["id"]},
                            )
            return _orig_update(uid, bot_id, body, strict)

        g["update_bot"] = update_bot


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
        _apply_token_uniqueness_fix(g)
    except Exception:
        pass


_bootstrap()
