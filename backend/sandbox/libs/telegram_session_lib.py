"""libs.TelegramSession — load complete pack only."""
from __future__ import annotations

from pathlib import Path
import base64
import gzip
import importlib.util
import sys
import re


def _decode_b64(s: str) -> bytes:
    s = "".join(ch for ch in s if not ch.isspace())
    # strip invalid trailing chars that break mod-4 (len % 4 == 1 is illegal)
    while s and len(s) % 4 == 1:
        s = s[:-1]
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s, validate=False)


def _try_join(paths):
    if not paths:
        return None
    b64 = "".join(p.read_text() for p in paths)
    return gzip.decompress(_decode_b64(b64))


def _load():
    here = Path(__file__).resolve().parent
    err_msg = "unknown pack error"
    try:
        raw = None
        one = here / "tg_session_pack.b64"
        if one.is_file() and one.stat().st_size > 5000:
            raw = gzip.decompress(_decode_b64(one.read_text()))
        if raw is None:
            tpaths = sorted(
                [p for p in here.glob("tg_pack_*.b64") if re.fullmatch(r"tg_pack_\d+\.b64", p.name)],
                key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
            )
            if tpaths:
                idxs = [int(re.findall(r"\d+", p.stem)[0]) for p in tpaths]
                if idxs != list(range(len(idxs))):
                    raise ValueError(f"incomplete tg_pack set: {idxs}")
                raw = _try_join(tpaths)
        if raw is None:
            sp = sorted(
                [p for p in here.glob("tg_session_pack_*.b64") if re.fullmatch(r"tg_session_pack_\d+\.b64", p.name)],
                key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
            )
            if sp:
                idxs = [int(re.findall(r"\d+", p.stem)[0]) for p in sp]
                if idxs != list(range(len(idxs))):
                    raise ValueError(f"incomplete session_pack set: {idxs}")
                raw = _try_join(sp)
        if raw is None:
            raise FileNotFoundError("no complete TelegramSession pack on server")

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
            raise RuntimeError(
                "TelegramSession pack failed — " + _msg
                + ". Redeploy with complete pack chunks."
            )

    return _BrokenTelegramSession


TelegramSession = _load()
TelegramSessionLib = TelegramSession
__all__ = ["TelegramSession", "TelegramSessionLib"]
