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

def _b64fix(s: str) -> bytes:
    s = "".join(s.split())
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s)

def expand_all() -> None:
    base = Path(__file__).resolve().parent
    pack = base / "mod_pack"
    if not pack.is_dir():
        return
    for fname, prefix in TARGETS.items():
        dest = base / fname
        if dest.exists() and dest.stat().st_size > 5000:
            continue
        single = pack / fname.replace(".py", ".b64")
        try:
            if single.exists():
                code = gzip.decompress(_b64fix(single.read_text())).decode("utf-8")
                if len(code) > 3000:
                    dest.write_text(code, encoding="utf-8")
                    log.info("expanded %s from single (%s chars)", fname, len(code))
                    continue
        except Exception as e:
            log.warning("expand single %s failed: %s", fname, e)
        parts = []
        for i in range(64):
            p = pack / f"{prefix}{i}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if not parts:
            continue
        try:
            code = gzip.decompress(_b64fix("".join(parts))).decode("utf-8")
            if len(code) > 3000:
                dest.write_text(code, encoding="utf-8")
                log.info("expanded %s (%s chars)", fname, len(code))
        except Exception as e:
            log.warning("expand %s failed: %s", fname, e)

expand_all()
