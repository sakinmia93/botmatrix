"""BOT MATRIX — load offline server from srv_p*.b64 packs."""
from __future__ import annotations
import base64
from pathlib import Path
_base = Path(__file__).resolve().parent
_parts = []
for _i in range(64):
    _p = _base / f"srv_p{_i}.b64"
    if not _p.exists():
        break
    _parts.append("".join(_p.read_text().split()))
if not _parts:
    raise RuntimeError("missing srv_p*.b64")
_src = base64.b64decode("".join(_parts)).decode("utf-8")
exec(compile(_src, str(_base / "server_embedded.py"), "exec"), globals())
