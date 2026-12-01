"""libs.TelegramSession — load pack (tg_session_pack / tg_pack / c*)."""
from __future__ import annotations

from pathlib import Path
import base64
import gzip
import importlib.util
import sys
import re


def _decode_b64(s: str) -> bytes:
    s = "".join(s.split())
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s, validate=False)


def _load():
    here = Path(__file__).resolve().parent
    err_msg = "unknown pack error"
    try:
        raw = None
        one = here / "tg_session_pack.b64"
        if one.is_file() and one.stat().st_size > 1000:
            raw = gzip.decompress(_decode_b64(one.read_text()))
        if raw is None:
            sp = sorted(here.glob("tg_session_pack_*.b64"), key=lambda p: int(re.findall(r"\d+", p.stem)[0]))
            if sp:
                raw = gzip.decompress(_decode_b64("".join(p.read_text().strip() for p in sp)))
        if raw is None:
            tpaths = sorted(here.glob("tg_pack_*.b64"), key=lambda p: int(re.findall(r"\d+", p.stem)[0]))
            if tpaths:
                raw = gzip.decompress(_decode_b64("".join(p.read_text().strip() for p in tpaths)))
        if raw is None:
            paths = sorted(
                [p for p in here.glob("c*.b64") if re.fullmatch(r"c\d+\.b64", p.name)],
                key=lambda p: int(re.findall(r"\d+", p.stem)[0]),
            )
            if not paths:
                raise FileNotFoundError("no TelegramSession pack files found")
            b64 = "".join(p.read_text().strip() for p in paths)
            raw = gzip.decompress(_decode_b64(b64))
        full = here / "_telegram_session_full.py"
        full.write_bytes(raw)
        name = "backend.sandbox.libs._telegram_session_full"
        sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location(name, full)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        if not hasattr(mod, "TelegramSession"):
            raise RuntimeError("module missing TelegramSession")
        return mod.TelegramSession
    except Exception as e:
        err_msg = f"{type(e).__name__}: {e}"[:300]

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
