"""Bootstrap: load appdb module then drop unique constraints that block same-token multi-instance."""
from __future__ import annotations

import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "08a9f5f6ba9b6ebb40e877b3800d5a5176afaca5/backend/appdb.py"
)


def _relax_unique_indexes(g: dict) -> None:
    """Allow same Telegram token / bot_numeric_id on multiple internal bots."""
    try:
        db = g.get("db")
        if not callable(db):
            return
        with db() as c:
            try:
                c.execute("DROP INDEX IF EXISTS uq_bots_numeric_id")
            except Exception:
                pass
            try:
                c.execute("DROP INDEX IF EXISTS uq_bots_token")
            except Exception:
                pass
            try:
                c.execute(
                    "CREATE INDEX IF NOT EXISTS idx_bots_numeric_id "
                    "ON bots(bot_numeric_id) WHERE bot_numeric_id IS NOT NULL AND bot_numeric_id != ''"
                )
            except Exception:
                pass
            try:
                c.execute(
                    "CREATE INDEX IF NOT EXISTS idx_bots_token_fp "
                    "ON bots(token_fp) WHERE token_fp IS NOT NULL AND token_fp != ''"
                )
            except Exception:
                pass
    except Exception:
        pass


def _bootstrap() -> None:
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    if len(src) < 500 or "def db" not in src:
        raise RuntimeError("appdb bootstrap: bad payload")
    g = globals()
    exec(compile(src, __file__, "exec"), g)
    try:
        _relax_unique_indexes(g)
    except Exception:
        pass


_bootstrap()
