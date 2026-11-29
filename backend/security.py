"""Bootstrap: load security module from last known-good commit (includes token_fp)."""
from __future__ import annotations

import urllib.request

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "c3480cef4e8027ca08beb79a7d18890dfb02f707/backend/security.py"
)


def _bootstrap() -> None:
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    if len(src) < 500 or "def encrypt" not in src:
        raise RuntimeError("security bootstrap: bad payload")
    exec(compile(src, __file__, "exec"), globals())


_bootstrap()
