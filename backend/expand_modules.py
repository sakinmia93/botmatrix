"""Expand full appdb/plans/runtime modules from mod_pack/*.b64 if stubs are present."""
from __future__ import annotations
import base64, gzip, logging
from pathlib import Path
log = logging.getLogger("expand_modules")

TARGETS = {
    "appdb.py": "m_appdb_",
    "plans.py": "m_plans_",
    "runtime.py": "m_runtime_",
    "runtime_core.py": "m_runtime_core_",
}

def expand_all() -> None:
    base = Path(__file__).resolve().parent
    pack = base / "mod_pack"
    if not pack.is_dir():
        return
    for fname, prefix in TARGETS.items():
        dest = base / fname
        if dest.exists() and dest.stat().st_size > 5000:
            continue
        parts = []
        for i in range(64):
            p = pack / f"{prefix}{i}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if not parts:
            continue
        try:
            code = gzip.decompress(base64.b64decode("".join(parts))).decode("utf-8")
            if len(code) > 3000:
                dest.write_text(code, encoding="utf-8")
                log.info("expanded %s (%s chars)", fname, len(code))
        except Exception as e:
            log.warning("expand %s failed: %s", fname, e)

expand_all()
