"""BOT MATRIX minimal API server — stays up; loads full core when packs are complete."""
from __future__ import annotations
import base64
import gzip
import json
import logging
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("server")

def _try_load_full():
    base = Path(__file__).resolve().parent
    # 1) plain file
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 5000:
            log.info("loading full core from %s", p.name)
            return p.read_text(encoding="utf-8")
    # 2) srv_p* packs (base64 of embedded bootstrap)
    parts = []
    for i in range(64):
        p = base / f"srv_p{i}.b64"
        if not p.exists():
            break
        parts.append("".join(p.read_text().split()))
    if parts:
        try:
            src = base64.b64decode("".join(parts)).decode("utf-8")
            if "_load_core" in src or "def main" in src:
                log.info("loading from srv_p* packs (%s chars)", len(src))
                return src
        except Exception as e:
            log.warning("srv_p decode: %s", e)
    # 3) server_core_e* gzip packs
    pieces = []
    for i in range(32):
        p = base / f"server_core_e{i}.b64"
        if not p.exists():
            break
        pieces.append("".join(p.read_text().split()))
    if pieces:
        try:
            text = gzip.decompress(base64.b64decode("".join(pieces))).decode("utf-8")
            if len(text) > 5000:
                log.info("loading from e* packs (%s chars)", len(text))
                return text
        except Exception as e:
            log.warning("e* decode: %s", e)
    return None

_full = _try_load_full()
if _full:
    try:
        exec(compile(_full, "backend/server_full.py", "exec"), globals())
        # If full core defines main and starts server, we never reach below.
        # Fall through only if exec returned without starting.
    except Exception as e:
        log.exception("full core exec failed: %s", e)
        _full = None

if not _full:
    PORT = int(os.environ.get("API_PORT") or os.environ.get("PORT") or "5001")

    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            log.info("%s - " + fmt, self.address_string(), *args)

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, (bytes, bytearray)) else (
                body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
            )
            self.send_response(code)
            self.send_header("Content-Type", ctype)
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
                return
            self._send(503, {
                "ok": False,
                "error": "API core is still being installed. Retry in a minute.",
                "code": "CORE_PENDING",
            })

        def do_POST(self):
            self.do_GET()

        def do_PUT(self):
            self.do_GET()

        def do_DELETE(self):
            self.do_GET()

    log.info("BOT MATRIX minimal API listening on 127.0.0.1:%s (full core packs incomplete)", PORT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
