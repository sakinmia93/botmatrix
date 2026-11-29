"""libs.TelegramSession — Telethon pack c0..cN.b64 (auto 6 or 8 chunks)."""
from __future__ import annotations

from pathlib import Path
import base64
import gzip
import importlib.util
import sys


def _load():
    here = Path(__file__).resolve().parent
    err_msg = "unknown pack error"
    try:
        chunks = []
        # Prefer 8-chunk pack; fall back to 6-chunk if present
        for n in (8, 6):
            paths = [here / f"c{i}.b64" for i in range(n)]
            if all(p.is_file() for p in paths):
                chunks = [p.read_text().strip() for p in paths]
                break
        if not chunks:
            raise FileNotFoundError("no c0.b64..cN.b64 pack found")
        b64 = "".join(chunks)
        raw = gzip.decompress(base64.b64decode(b64))
        full = here / "_telegram_session_full.py"
        full.write_bytes(raw)
        name = "backend.sandbox.libs._telegram_session_full"
        sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location(name, full)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod.TelegramSession
    except Exception as e:
        # Python 3.12: exception name is deleted after except — capture first
        err_msg = f"{type(e).__name__}: {e}"[:300]

    class _BrokenTelegramSession:
        def __init__(self, *a, **k):
            pass

        def __getattr__(self, name, _msg=err_msg):
            raise RuntimeError(
                "TelegramSession pack failed — " + _msg
                + ". Redeploy with c0..c5 (or c0..c7) b64 chunks."
            )

    return _BrokenTelegramSession


TelegramSession = _load()
TelegramSessionLib = TelegramSession
__all__ = ["TelegramSession", "TelegramSessionLib"]
