"""Application database (accounts, bots, chats, broadcasts, transfers) — SQLite loader."""
from __future__ import annotations
import base64, gzip, sys
from pathlib import Path as _Path

_HERE = _Path(__file__).resolve().parent
_MIN = 8000

def _b64fix(s: str) -> bytes:
    s = "".join(s.split())
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s)

def _load_pack() -> str:
    single = _HERE / "mod_pack" / "appdb.b64"
    if single.exists():
        return gzip.decompress(_b64fix(single.read_text())).decode("utf-8")
    parts = []
    for i in range(64):
        p = _HERE / "mod_pack" / f"m_appdb_{i}.b64"
        if not p.exists():
            break
        parts.append("".join(p.read_text().split()))
    if not parts:
        raise RuntimeError("appdb pack missing — redeploy with mod_pack/appdb.b64")
    return gzip.decompress(_b64fix("".join(parts))).decode("utf-8")

# Expand in-place once if we are still the stub
_src = _Path(__file__).read_text(encoding="utf-8", errors="ignore")
if "def _load_pack" in _src and len(_src) < _MIN:
    code = _load_pack()
    if len(code) > _MIN:
        _Path(__file__).write_text(code, encoding="utf-8")
        exec(compile(code, str(_Path(__file__)), "exec"), globals())
    else:
        raise RuntimeError("appdb pack too small")
else:
    code = _Path(__file__).read_text(encoding="utf-8")
    if "def _load_pack" not in code:
        exec(compile(code, str(_Path(__file__)), "exec"), globals())
