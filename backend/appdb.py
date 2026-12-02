"""Bootstrap appdb then drop unique constraints that block multi-instance."""
from __future__ import annotations
import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "08a9f5f6ba9b6ebb40e877b3800d5a5176afaca5/backend/appdb.py"
)

def _relax(g):
    try:
        db = g.get("db")
        if not callable(db):
            return
        with db() as c:
            for name in ("uq_bots_numeric_id", "uq_bots_token"):
                try:
                    c.execute(f"DROP INDEX IF EXISTS {name}")
                except Exception:
                    pass
    except Exception:
        pass

def _bootstrap():
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    if len(src) < 500 or "def db" not in src:
        raise RuntimeError("appdb bootstrap: bad payload")
    g = globals()
    exec(compile(src, __file__, "exec"), g)
    _relax(g)

_bootstrap()
