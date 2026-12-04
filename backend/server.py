"""BOT MATRIX — load full server from sf*.b64 gzip packs then exec."""
from __future__ import annotations
import base64, gzip, logging
from pathlib import Path
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("server")
base = Path(__file__).resolve().parent
parts = []
for i in range(64):
    p = base / f"sf{i}.b64"
    if not p.exists():
        break
    parts.append("".join(p.read_text().split()))
if not parts:
    raise RuntimeError("missing sf*.b64 server packs")
code = gzip.decompress(base64.b64decode("".join(parts))).decode("utf-8")
log.info("loaded full server core from sf* packs (%s chars)", len(code))
exec(compile(code, str(base / "server_full.py"), "exec"), globals())
