"""Rebuild server_full.py from sf_pack/c*.b64 at import time if missing."""
from __future__ import annotations
import base64, gzip, logging
from pathlib import Path
log = logging.getLogger("rebuild_sf")

def rebuild() -> bool:
    base = Path(__file__).resolve().parent
    out = base / "server_full.py"
    if out.exists() and out.stat().st_size > 20000:
        return True
    pack = base / "sf_pack"
    if not pack.is_dir():
        return False
    parts = []
    for i in range(64):
        p = pack / f"c{i:02d}.b64"
        if not p.exists():
            break
        parts.append("".join(p.read_text().split()))
    if len(parts) < 10:
        return False
    try:
        code = gzip.decompress(base64.b64decode("".join(parts))).decode("utf-8")
        if len(code) > 20000:
            out.write_text(code, encoding="utf-8")
            log.info("rebuilt server_full.py (%s chars)", len(code))
            return True
    except Exception as e:
        log.warning("rebuild failed: %s", e)
    return False

if __name__ == "__main__":
    print("ok" if rebuild() else "fail")
