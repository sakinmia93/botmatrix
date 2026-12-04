"""BOT MATRIX API — restore path: prefer local full modules, else embedded core."""
from __future__ import annotations
import base64, gzip, logging, os, sys, traceback
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("server")

def _run_embedded():
    # Full core is next to this file as server_full.py if present
    base = Path(__file__).resolve().parent
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 20000:
            log.info("loading %s", p)
            code = p.read_text(encoding="utf-8")
            exec(compile(code, str(p), "exec"), globals())
            return True
    return False

if not _run_embedded():
    # Fall back: import-style start if backend modules exist
    try:
        # If someone restored server_full via volume — handled above
        # Last resort: minimal health so Node proxy does not ECONNREFUSED
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import json
        from urllib.parse import urlparse
        PORT = int(os.environ.get("API_PORT") or "5001")
        class H(BaseHTTPRequestHandler):
            def log_message(self, fmt, *a): log.info("%s - " + fmt, self.address_string(), *a)
            def _send(self, code, body):
                data = json.dumps(body).encode()
                self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(data))); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(data)
            def do_OPTIONS(self):
                self.send_response(204); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Methods","GET,POST,PUT,DELETE,OPTIONS"); self.send_header("Access-Control-Allow-Headers","*"); self.end_headers()
            def do_GET(self):
                path = urlparse(self.path).path
                if path in ("/health","/api/health","/"):
                    self._send(200, {"ok": True, "status": "minimal", "hint": "push server_full.py"})
                else:
                    self._send(503, {"ok": False, "error": "Full API core not loaded. server_full.py missing.", "code": "CORE_PENDING"})
            do_POST = do_PUT = do_DELETE = do_GET
        log.warning("BOT MATRIX minimal API on 127.0.0.1:%s (no server_full.py)", PORT)
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
    except Exception:
        traceback.print_exc()
        raise
