"""BOT MATRIX API server — local-first bootstrap."""
from __future__ import annotations
import base64
import gzip
import logging
import os
from pathlib import Path

log = logging.getLogger("server")

def _load_core() -> str:
    base = Path(__file__).resolve().parent
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 10000:
            log.info("loading server core from %s", p.name)
            return p.read_text(encoding="utf-8")
    parts = []
    for i in range(8):
        p = base / f"server_core.p{i}.b64"
        if not p.exists():
            parts = []
            break
        parts.append(p.read_text().strip())
    if parts:
        log.info("loading server core from gzip chunks")
        return gzip.decompress(base64.b64decode("".join(parts))).decode("utf-8")
    try:
        import urllib.request
        url = (
            "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
            "4442ba765517b8911163ba17494c3c08113480af/backend/server.py"
        )
        return urllib.request.urlopen(url, timeout=45).read().decode("utf-8")
    except Exception as e:
        log.error("server core load failed: %s", e)
        raise RuntimeError("server core unavailable: %s" % e) from e

_code = _load_core()

_code = _code.replace(
    "    if kind == \"session\" and rec[\"expires\"] < time.time():\n        raise ApiError(\"This session has expired.\", 410)",
    "    exp = rec.get(\"expires\") if rec.get(\"expires\") is not None else rec.get(\"exp\")\n"
    "    if kind == \"session\" and exp is not None and float(exp) < time.time():\n"
    "        raise ApiError(\"This session has expired.\", 410)",
)
_code = _code.replace(
    "def _tc_load(db, em, key):\n"
    "    row = db.query(em.BotData).filter(em.BotData.key == key).first()\n"
    "    return row, (json.loads(row.value) if row else None)",
    "def _tc_load(db, em, key):\n"
    "    row = db.query(em.BotData).filter(em.BotData.key == key).first()\n"
    "    if not row:\n"
    "        return None, None\n"
    "    try:\n"
    "        return row, json.loads(row.value or \"{}\")\n"
    "    except Exception:\n"
    "        return row, None",
)

exec(compile(_code, "backend/server.py", "exec"), globals())

try:
    from backend import bm_plan_hooks
    bm_plan_hooks.install(globals())
except Exception:
    pass
try:
    from backend.support_plan_fix import install as _bm_sp_install
    _bm_sp_install(globals())
except Exception:
    pass
try:
    from backend.bot_data_fix import install as _bm_bd_install
    _bm_bd_install()
except Exception:
    pass
