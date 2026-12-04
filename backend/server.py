"""BOT MATRIX — load full server from sf*.b64 gzip packs then exec."""
from __future__ import annotations
import base64, gzip, logging, os, json, traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("server")

def _try_full() -> bool:
    base = Path(__file__).resolve().parent
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 20000:
            log.info("loading %s", p.name)
            exec(compile(p.read_text(encoding="utf-8"), str(p), "exec"), globals())
            return True
    parts = []
    for i in range(64):
        p = base / f"sf{i}.b64"
        if not p.exists():
            break
        parts.append("".join(p.read_text().split()))
    if len(parts) >= 3:
        try:
            code = gzip.decompress(base64.b64decode("".join(parts))).decode("utf-8")
            if len(code) > 20000 and "def main" in code:
                log.info("loading sf* packs (%s chars)", len(code))
                exec(compile(code, str(base / "server_full.py"), "exec"), globals())
                return True
        except Exception as e:
            log.warning("sf* decode failed: %s", e)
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
