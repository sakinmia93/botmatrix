"""Bootstrap: load appdb module from last known-good commit before empty push."""
from __future__ import annotations

import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "08a9f5f6ba9b6ebb40e877b3800d5a5176afaca5/backend/appdb.py"
)


def _bootstrap() -> None:
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    if len(src) < 500 or "def db" not in src:
        raise RuntimeError("appdb bootstrap: bad payload")
    exec(compile(src, __file__, "exec"), globals())


_bootstrap()
