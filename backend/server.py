"""BOT MATRIX API server — local-first bootstrap (no remote required)."""
from __future__ import annotations
import base64
import gzip
import logging
from pathlib import Path

log = logging.getLogger("server")

def _load_core() -> str:
    base = Path(__file__).resolve().parent
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 5000:
            log.info("loading server core from %s", p.name)
            return p.read_text(encoding="utf-8")
    pieces = []
    for i in range(32):
        p = base / f"server_core_e{i}.b64"
        if not p.exists():
            break
        pieces.append("".join(p.read_text().split()))
    if pieces:
        try:
            text = gzip.decompress(base64.b64decode("".join(pieces))).decode("utf-8")
            if len(text) > 5000:
                log.info("loading server core from e*.b64 (%s chars)", len(text))
                return text
        except Exception as e:
            log.warning("e* decode: %s", e)
    for prefix in ("server_core.p", "s"):
        parts = []
        for i in range(32):
            p = base / f"{prefix}{i}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if parts:
            try:
                raw = base64.b64decode("".join(parts))
                try:
                    text = gzip.decompress(raw).decode("utf-8")
                except Exception:
                    text = raw.decode("utf-8")
                if len(text) > 5000:
                    log.info("loading server core from %s* chunks", prefix)
                    return text
            except Exception as e:
                log.warning("chunks: %s", e)
    raise RuntimeError("server core unavailable: missing local packs")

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
exec(compile(_code, "backend/server_full.py", "exec"), globals())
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
