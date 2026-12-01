"""libs.TelegramSession — load complete pack only. Supports split FULL_SRC parts."""
from __future__ import annotations

from pathlib import Path
import base64
import gzip
import importlib.util
import sys
import re

def _decode_b64(s: str) -> bytes:
    s = "".join(ch for ch in s if ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=")
    while s and len(s) % 4 == 1:
        s = s[:-1]
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s, validate=False)

def _load():
    here = Path(__file__).resolve().parent
    err_msg = "no pack found"
    try:
        raw = None

        # 0a) Split FULL_SRC parts (telegram_session_lib_FULL_SRC_p0.py ... p5.py)
        parts = sorted(
            [p for p in here.glob("telegram_session_lib_FULL_SRC_p*.py") if re.fullmatch(r"telegram_session_lib_FULL_SRC_p\d+\.py", p.name)],
            key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
        )
        if parts:
            idxs = [int(re.findall(r"\d+", p.stem)[0]) for p in parts]
            if idxs == list(range(len(idxs))) and sum(p.stat().st_size for p in parts) > 50000:
                raw = b"".join(p.read_bytes() for p in parts)
                if b"class TelegramSession" not in raw:
                    raw = None

        # 0b) Single FULL_SRC
        if raw is None:
            for name in ("telegram_session_lib_FULL_SRC.py", "_telegram_session_full.py", "telegram_session_full.py"):
                p = here / name
                if p.is_file() and p.stat().st_size > 20000:
                    raw = p.read_bytes()
                    if b"class TelegramSession" in raw:
                        break
                    raw = None

        # 1) single b64 pack
        if raw is None:
            one = here / "tg_session_pack.b64"
            if one.is_file() and one.stat().st_size > 30000:
                try:
                    raw = gzip.decompress(_decode_b64(one.read_text(encoding="utf-8", errors="ignore")))
                except Exception as e:
                    err_msg = f"single: {e}"

        # 2) tg_pack only if complete
        if raw is None:
            tpaths = sorted(
                [p for p in here.glob("tg_pack_*.b64") if re.fullmatch(r"tg_pack_\d+\.b64", p.name)],
                key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
            )
            if tpaths:
                idxs = [int(re.findall(r"\d+", p.stem)[0]) for p in tpaths]
                total = sum(p.stat().st_size for p in tpaths)
                if idxs == list(range(len(idxs))) and total > 36000:
                    try:
                        b64 = "".join(p.read_text(encoding="utf-8", errors="ignore") for p in tpaths)
                        if len(b64) % 4 != 1 and len(b64) > 36000:
                            raw = gzip.decompress(_decode_b64(b64))
                        else:
                            err_msg = f"tg_pack bad len {len(b64)}"
                    except Exception as e:
                        err_msg = f"tg_pack: {e}"
                else:
                    err_msg = f"tg_pack incomplete total={total}"

        if raw is None:
            raise FileNotFoundError("no complete TelegramSession pack (" + err_msg + ")")

        full = here / "_telegram_session_full.py"
        full.write_bytes(raw)
        name = "backend.sandbox.libs._telegram_session_full"
        sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location(name, full)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        if not hasattr(mod, "TelegramSession"):
            raise RuntimeError("pack missing TelegramSession class")
        return mod.TelegramSession
    except Exception as e:
        err_msg = f"{type(e).__name__}: {e}"[:280]

    class _BrokenTelegramSession:
        def __init__(self, *a, **k):
            pass
        def __getattr__(self, name, _msg=err_msg):
            raise RuntimeError("TelegramSession pack failed — " + _msg + ". Redeploy with complete pack or FULL_SRC.")
    return _BrokenTelegramSession

TelegramSession = _load()
TelegramSessionLib = TelegramSession
__all__ = ["TelegramSession", "TelegramSessionLib"]
