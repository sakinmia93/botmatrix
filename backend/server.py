"""BOT MATRIX API entry — expand packs then run full core; health fallback if incomplete."""
from __future__ import annotations
import base64, gzip, logging, os, json, traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("server")

def _b64fix(s: str) -> bytes:
    s = "".join(s.split())
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return base64.b64decode(s)

def _expand_file(b64_path: Path, dest: Path, min_size: int = 3000) -> bool:
    if not b64_path.exists():
        return False
    if dest.exists() and dest.stat().st_size > min_size:
        return True
    try:
        raw = gzip.decompress(_b64fix(b64_path.read_text()))
        if len(raw) < min_size:
            return False
        dest.write_bytes(raw)
        log.info("expanded %s (%s bytes)", dest.name, len(raw))
        return True
    except Exception as e:
        log.warning("expand %s failed: %s", dest.name, e)
        return False

def _expand_all(base: Path) -> None:
    pack = base / "mod_pack"
    pairs = [
        (pack / "appdb.b64", base / "appdb.py", 5000),
        (pack / "plans.b64", base / "plans.py", 3000),
        (pack / "runtime.b64", base / "runtime.py", 5000),
        (pack / "runtime_core.b64", base / "runtime_core.py", 5000),
        (pack / "sf_full.b64", base / "server_full.py", 20000),
        (base / "sf_full.b64", base / "server_full.py", 20000),
    ]
    for src, dst, mn in pairs:
        _expand_file(src, dst, mn)
    sp = base / "sf_pack"
    if sp.is_dir() and not ((base / "server_full.py").exists() and (base / "server_full.py").stat().st_size > 20000):
        parts = []
        for i in range(64):
            p = sp / f"c{i:02d}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if len(parts) >= 10:
            try:
                raw = gzip.decompress(_b64fix("".join(parts)))
                if len(raw) > 20000:
                    (base / "server_full.py").write_bytes(raw)
                    log.info("rebuilt server_full.py from sf_pack (%s bytes)", len(raw))
            except Exception as e:
                log.warning("sf_pack rebuild failed: %s", e)

def _try_full() -> bool:
    base = Path(__file__).resolve().parent
    _expand_all(base)
    try:
        from backend import expand_modules  # noqa
    except Exception:
        pass
    try:
        from backend import bm_fixes  # noqa
        log.info("bm_fixes loaded")
    except Exception as e:
        log.warning("bm_fixes: %s", e)
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 20000:
            log.info("loading %s", p.name)
            exec(compile(p.read_text(encoding="utf-8"), str(p), "exec"), globals())
            return True
    return False

if not _try_full():
    PORT = int(os.environ.get("API_PORT") or "5001")
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            log.info("%s - " + fmt, self.address_string(), *a)
        def _send(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)
        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.end_headers()
        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/health", "/api/health", "/"):
                self._send(200, {"ok": True, "status": "minimal", "core": "pending"})
            else:
                self._send(503, {"ok": False, "error": "API core still installing", "code": "CORE_PENDING"})
        do_POST = do_PUT = do_DELETE = do_GET
    log.warning("BOT MATRIX minimal API on 127.0.0.1:%s (full core packs incomplete)", PORT)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
