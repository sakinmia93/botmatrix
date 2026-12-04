"""appdb — expands from mod_pack then reloads."""
from __future__ import annotations
import base64, gzip, sys, importlib
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PACK = _HERE / "mod_pack"
_NAME = Path(__file__).name  # e.g. appdb.py
_MIN = 5000

def _b64fix(s: str) -> bytes:
    s = "".join(s.split())
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s)

def _try_expand() -> bool:
    # if we are already the full source (rewritten), skip
    text = Path(__file__).read_text(encoding="utf-8", errors="ignore")
    if len(text) > _MIN and "expands from mod_pack" not in text[:120]:
        return False
    code = None
    single = _PACK / "appdb.b64"
    if single.exists():
        try:
            code = gzip.decompress(_b64fix(single.read_text())).decode("utf-8")
        except Exception as e:
            print(f"[{_NAME}] single expand: {e}", file=sys.stderr)
    if not code or len(code) < 3000:
        parts = []
        for i in range(64):
            p = _PACK / f"m_appdb_{i}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if parts:
            try:
                code = gzip.decompress(_b64fix("".join(parts))).decode("utf-8")
            except Exception as e:
                print(f"[{_NAME}] chunk expand: {e}", file=sys.stderr)
                return False
    if code and len(code) > 3000:
        Path(__file__).write_text(code, encoding="utf-8")
        print(f"[{_NAME}] expanded {len(code)} chars", file=sys.stderr)
        return True
    return False

if _try_expand():
    # re-exec expanded content into this module
    code = Path(__file__).read_text(encoding="utf-8")
    exec(compile(code, str(Path(__file__)), "exec"), globals())
else:
    # already full or failed — if still stub, error
    if Path(__file__).stat().st_size < _MIN:
        raise RuntimeError(f"{_NAME}: pack expand failed, module incomplete")
