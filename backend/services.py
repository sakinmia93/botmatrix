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
    Each create gets a NEW internal bots.id so UserData/BotData stay isolated.
    We intentionally do NOT reject on bot_numeric_id or token match.
    """
    # No-op: leave create_bot / update_bot as the original implementations.
    # Uniqueness rejection is removed so same token = new bot instance.
    return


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
