"""BOT MATRIX API entry — expand packs then run full core; health fallback if incomplete."""
from __future__ import annotations
import base64, gzip, logging, os, json, traceback, urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("server")

_FULL_SERVER_URLS = [
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/62f8c22a8a2b1e5fef8ff45bf8e3e524c68b11c2/backend/server.py",
]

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

def _download_full_server(base: Path) -> bool:
    dest = base / "server_full.py"
    if dest.exists() and dest.stat().st_size > 20000:
        return True
    for url in _FULL_SERVER_URLS:
        try:
            log.info("downloading full server from %s", url)
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read()
            if len(data) > 20000 and b"BOT MATRIX" in data[:200]:
                dest.write_bytes(data)
                log.info("downloaded server_full.py (%s bytes)", len(data))
                return True
        except Exception as e:
            log.warning("download full server failed: %s", e)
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
    try:
        from backend import expand_modules  # noqa
    except Exception as e:
        log.warning("expand_modules: %s", e)
    sp = base / "sf_pack"
    dest_sf = base / "server_full.py"
    if sp.is_dir() and not (dest_sf.exists() and dest_sf.stat().st_size > 20000):
        parts = []
        for i in range(64):
            p = sp / f"c{i:02d}.b64"
            if not p.exists():
                break
            parts.append("".join(p.read_text().split()))
        if len(parts) >= 5:
            try:
                raw = gzip.decompress(_b64fix("".join(parts)))
                if len(raw) > 20000:
                    dest_sf.write_bytes(raw)
                    log.info("rebuilt server_full.py from sf_pack (%s bytes)", len(raw))
            except Exception as e:
                log.warning("sf_pack rebuild failed: %s", e)
    if not (dest_sf.exists() and dest_sf.stat().st_size > 20000):
        _download_full_server(base)

def _try_full() -> bool:
    base = Path(__file__).resolve().parent
    _expand_all(base)
    for mod in (
        "bm_schema_fix",
        "bm_fixes",
        "bm_kv_fix",
        "bm_admin_fix",
        "bm_chats_fix",
        "bm_nuke_token",
    ):
        try:
            __import__(f"backend.{mod}", fromlist=["*"])
            log.info("%s loaded", mod)
        except Exception as e:
            log.warning("%s: %s", mod, e)
    # Critical: Bot.saveData must write appdb so Database tab works even if token unique fails
    try:
        import json as _json
        from datetime import datetime as _dt, timezone as _tz
        def _bm_inline_appdb_botdata():
            logi = logging.getLogger("bm_fixes")
            try:
                from backend.sandbox import context_objects as co
                from backend import appdb, models as em
                from backend.database import SessionLocal
                BDO = getattr(co, "BotDataObject", None)
                if not BDO:
                    return
                def _ids(self):
                    pk = int(getattr(self, "_bot_id", 0) or 0)
                    pub = str(getattr(self, "_public_id", "") or "")
                    if not pub and pk:
                        try:
                            db = SessionLocal()
                            try:
                                b = db.query(em.Bot).filter_by(id=pk).first()
                                if b and b.public_id:
                                    pub = str(b.public_id)
                            finally:
                                db.close()
                        except Exception:
                            pass
                    return pk, pub
                def set(self, key, value):
                    pk, pub = _ids(self)
                    val = value if isinstance(value, str) else _json.dumps(value, ensure_ascii=False, default=str)
                    now = _dt.now(_tz.utc).isoformat()
                    try:
                        with appdb.db() as c:
                            for bid in [x for x in (pub, str(pk) if pk else "") if x]:
                                c.execute(
                                    "INSERT OR REPLACE INTO bot_data (bot_id, key, value, updated_at) VALUES (?,?,?,?)",
                                    (str(bid), str(key), val, now),
                                )
                    except Exception as e:
                        logi.warning("inline appdb set: %s", e)
                    return True
                def saveData(self, name, data, *a, **kw):
                    return set(self, name, data)
                def get(self, key, default=None):
                    try:
                        from backend.sandbox.context_objects import _wrap_user_value
                    except Exception:
                        def _wrap_user_value(x):
                            return x
                    pk, pub = _ids(self)
                    for bid in [x for x in (pub, str(pk) if pk else "") if x]:
                        try:
                            with appdb.read() as c:
                                r = appdb.one(c, "SELECT value FROM bot_data WHERE bot_id=? AND key=?", (str(bid), str(key)))
                            if r:
                                v = r["value"] if isinstance(r, dict) else r[0]
                                try:
                                    return _wrap_user_value(_json.loads(v))
                                except Exception:
                                    return _wrap_user_value(v)
                        except Exception:
                            pass
                    return default
                def getData(self, name=None, *a, **kw):
                    if name is not None:
                        return get(self, name, None)
                    return {}
                BDO.set = set
                BDO.saveData = saveData
                BDO.get = get
                BDO.getData = getData
                logi.info("INLINE APPDB-FIRST BotData applied")
            except Exception as e:
                logi.warning("inline botdata: %s", e)
        _bm_inline_appdb_botdata()
    except Exception as e:
        log.warning("inline appdb block: %s", e)
    for name in ("server_full.py", "server_core.py"):
        p = base / name
        if p.exists() and p.stat().st_size > 20000:
            log.info("loading %s (%s bytes)", p.name, p.stat().st_size)
            exec(compile(p.read_text(encoding="utf-8"), str(p), "exec"), globals())
            # re-apply after full core may reimport context_objects
            try:
                _bm_inline_appdb_botdata()
            except Exception:
                pass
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
