"""Plans & limits — bootstrap from known-good + next_reset_label."""
from __future__ import annotations
import urllib.request

_URL = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "4f45b7a285aa7cd94d22c79e8f5abce1b6911b8a/backend/plans.py"
)
_code = urllib.request.urlopen(_URL, timeout=45).read().decode("utf-8")
exec(compile(_code, "backend/plans.py", "exec"), globals())


def next_reset_label(uid: str) -> str:
    """Human-readable next points/plan reset date for Settings → Plan."""
    import datetime as _dt
    from backend import appdb

    with appdb.read() as c:
        u = appdb.one(c, "SELECT plan, plan_expires_at, last_free_reset FROM users WHERE id=?", (uid,))
    if not u:
        return ""
    try:
        plan = str(u["plan"] or "Matrix Free").strip()
    except Exception:
        plan = "Matrix Free"
    try:
        exp = str(u["plan_expires_at"] or "").strip()
    except Exception:
        exp = ""
    if exp and plan not in ("Matrix Free", "Free"):
        try:
            return exp.replace("Z", "").split("T")[0]
        except Exception:
            return exp[:16]
    now = appdb.utcnow()
    if now.month == 12:
        nxt = _dt.date(now.year + 1, 1, 1)
    else:
        nxt = _dt.date(now.year, now.month + 1, 1)
    return nxt.isoformat()
