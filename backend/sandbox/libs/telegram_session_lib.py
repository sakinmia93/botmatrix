"""libs.TelegramSession — Telethon pack c0..cN.b64."""
from __future__ import annotations

from pathlib import Path
import base64
import gzip
import importlib.util
import sys
import re


def _load():
    here = Path(__file__).resolve().parent
    err_msg = "unknown pack error"
    try:
        paths = sorted(
            [p for p in here.glob("c*.b64") if re.fullmatch(r"c\d+\.b64", p.name)],
            key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
        )
        if not paths:
            raise FileNotFoundError("no c*.b64 pack found")
        idxs = [int(re.findall(r"\d+", p.stem)[0]) for p in paths]
        if idxs != list(range(len(idxs))):
            raise ValueError(f"pack chunks not contiguous: {idxs[:20]}...")
        b64 = "".join(p.read_text().strip() for p in paths)
        pad = (-len(b64)) % 4
        if pad:
            b64 += "=" * pad
        raw = gzip.decompress(base64.b64decode(b64, validate=False))
        full = here / "_telegram_session_full.py"
        full.write_bytes(raw)
        name = "backend.sandbox.libs._telegram_session_full"
        sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location(name, full)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        if not hasattr(mod, "TelegramSession"):
            raise RuntimeError("module has no TelegramSession")
        return mod.TelegramSession
    except Exception as e:
        err_msg = f"{type(e).__name__}: {e}"[:300]

    class _BrokenTelegramSession:
        def __init__(self, *a, **k):
            pass

        def __getattr__(self, name, _msg=err_msg):
            raise RuntimeError(
                "TelegramSession pack failed — " + _msg
                + ". Redeploy with complete c*.b64 pack chunks."
            )

    return _BrokenTelegramSession


TelegramSession = _load()
TelegramSessionLib = TelegramSession
__all__ = ["TelegramSession", "TelegramSessionLib"]
