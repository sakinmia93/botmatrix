"""Runtime fixes: support tickets, plan.resetsOn, route table rebinding."""
from __future__ import annotations
import logging

log = logging.getLogger("botmatrix.support_plan_fix")


def _replace_route(g: dict, method: str, path_sub: str, fn) -> bool:
    method = method.upper()
    found = False
    for key in ("ROUTES", "_ROUTES", "routes", "_routes", "ROUTE_TABLE", "handlers", "_route_list", "route_list", "API_ROUTES"):
        reg = g.get(key)
        if reg is None:
            continue
        if isinstance(reg, list):
            for i, item in enumerate(list(reg)):
                try:
                    if isinstance(item, (tuple, list)) and len(item) >= 3:
                        joined = " ".join(str(x) for x in item[:4])
                        if path_sub in joined and (method in joined.upper() or method in str(item[0]).upper()):
                            lst = list(item)
                            for j in range(len(lst) - 1, -1, -1):
                                if callable(lst[j]):
                                    lst[j] = fn
                                    break
                            reg[i] = type(item)(lst) if not isinstance(item, tuple) else tuple(lst)
                            found = True
                    elif isinstance(item, dict):
                        m = str(item.get("method") or item.get("m") or "").upper()
                        p = str(item.get("path") or item.get("pattern") or "")
                        if (m == method or not m) and path_sub in p:
                            item["handler"] = fn
                            item["fn"] = fn
                            found = True
                except Exception:
                    pass
        elif isinstance(reg, dict):
            for k in list(reg.keys()):
                ks = str(k)
                if path_sub in ks and (method in ks.upper() or True):
                    if method in ks.upper() or path_sub in ks:
                        val = reg[k]
                        if callable(val):
                            reg[k] = fn
                            found = True
                        elif isinstance(val, (tuple, list)):
                            lst = list(val)
                            for j in range(len(lst) - 1, -1, -1):
                                if callable(lst[j]):
                                    lst[j] = fn
                                    break
                            reg[k] = tuple(lst)
                            found = True
    return found


def _safe_text(v, n=500):
    s = "" if v is None else str(v)
    s = s.strip()
    if len(s) > n:
        s = s[:n]
    return s


def install(g: dict) -> None:
    try:
        from backend import appdb
    except Exception as e:
        log.warning("appdb import failed: %s", e)
        return

    try:
        with appdb.db() as c:
            try:
                info = list(c.execute("PRAGMA table_info(support_tickets)"))
            except Exception:
                info = []
            cols = set()
            for row in info:
                try:
                    cols.add(row[1] if not isinstance(row, dict) else row.get("name"))
                except Exception:
                    pass
            if not cols:
                c.execute(
                    """CREATE TABLE IF NOT EXISTS support_tickets (
                    id TEXT PRIMARY KEY,
                    name TEXT, email TEXT, message TEXT, category TEXT,
                    created_at TEXT, user_id TEXT, status TEXT DEFAULT 'open',
                    subject TEXT, department TEXT, priority TEXT DEFAULT 'Normal',
                    updated_at TEXT)"""
                )
            else:
                for col, typ in [
                    ("subject", "TEXT"),
                    ("department", "TEXT"),
                    ("priority", "TEXT"),
                    ("updated_at", "TEXT"),
                    ("user_id", "TEXT"),
                    ("status", "TEXT"),
                    ("category", "TEXT"),
                    ("name", "TEXT"),
                    ("email", "TEXT"),
                    ("message", "TEXT"),
                    ("created_at", "TEXT"),
                ]:
                    if col not in cols:
                        try:
                            c.execute(f"ALTER TABLE support_tickets ADD COLUMN {col} {typ}")
                        except Exception:
                            pass
            try:
                c.execute(
                    """CREATE TABLE IF NOT EXISTS support_ticket_replies (
                    id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL, user_id TEXT,
                    is_staff INTEGER DEFAULT 0, message TEXT NOT NULL,
                    created_at TEXT, author_name TEXT, delivered_at TEXT, seen_at TEXT)"""
                )
            except Exception:
                pass
        log.info("support schema ok")
    except Exception as e:
        log.warning("schema: %s", e)

    ApiError = g.get("ApiError")

    def _api_err(msg, code=400):
        if ApiError:
            raise ApiError(msg, code)
        raise RuntimeError(msg)

    def ticket(x):
        try:
            body = getattr(x, "body", None)
            if not isinstance(body, dict):
                body = {}
            msg = _safe_text(body.get("message"), 4000)
            if not msg:
                _api_err("Please write your message.", 400)
            subject = _safe_text(body.get("subject") or body.get("category") or "Support request", 120)
            if not subject:
                _api_err("Please add a subject.", 400)
            dept = _safe_text(body.get("department") or body.get("category") or "General", 60) or "General"
            priority = _safe_text(body.get("priority") or "Normal", 20) or "Normal"
            uid = getattr(x, "uid", None)
            if not uid:
                _api_err("Please sign in to submit a ticket.", 401)

            security = g.get("security")
            if security is not None:
                try:
                    if getattr(security, "rate_limit", None) and security.rate_limit(f"tk:{uid}", 15, 3600):
                        _api_err("Too many tickets. Try again later.", 429)
                except Exception:
                    pass

            import secrets as _sec
            tid = "TKT-" + _sec.token_hex(3).upper()
            try:
                now = appdb.now_iso()
            except Exception:
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            user = getattr(x, "user", None) or {}

            def _rg(obj, key, default=""):
                try:
                    if isinstance(obj, dict):
                        return obj.get(key, default) or default
                    return getattr(obj, key, default) or default
                except Exception:
                    return default

            uname = _safe_text(_rg(user, "name", ""), 120)
            uemail = _safe_text(_rg(user, "email", ""), 200)

            inserted = False
            last_err = None
            attempts = [
                (
                    "INSERT INTO support_tickets (id,name,email,message,category,created_at,user_id,status,subject,department,priority,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (tid, uname, uemail, msg, dept, now, str(uid), "open", subject, dept, priority, now),
                ),
                (
                    "INSERT INTO support_tickets (id,name,email,message,category,created_at,user_id,status) VALUES (?,?,?,?,?,?,?,?)",
                    (tid, uname, uemail, msg, dept, now, str(uid), "open"),
                ),
                (
                    "INSERT INTO support_tickets (id,message,user_id,status,created_at) VALUES (?,?,?,?,?)",
                    (tid, msg, str(uid), "open", now),
                ),
            ]
            for sql, args in attempts:
                try:
                    with appdb.db() as c:
                        c.execute(sql, args)
                    inserted = True
                    break
                except Exception as e:
                    last_err = e
                    log.warning("ticket insert attempt failed: %s", e)
            if not inserted:
                log.exception("ticket insert all failed: %s", last_err)
                _api_err("Could not save ticket. Please try again.", 500)
            return {"success": True, "ticketId": tid, "ok": True}
        except Exception as e:
            if ApiError and isinstance(e, ApiError):
                raise
            if type(e).__name__ == "ApiError":
                raise
            log.exception("ticket handler")
            _api_err("Could not save ticket. Please try again.", 500)

    g["ticket"] = ticket
    if _replace_route(g, "POST", "help-support/ticket", ticket):
        log.info("ticket route replaced in registry")
    else:
        route_dec = g.get("route")
        if callable(route_dec):
            try:
                route_dec("POST", "/api/help-support/ticket")(ticket)
                log.info("ticket route re-decorated")
            except Exception as e:
                log.warning("route decorate failed: %s", e)
        else:
            log.warning("could not find route registry for ticket")

    def _next_reset(uid: str) -> str:
        try:
            from backend import plans as _pl
            if hasattr(_pl, "next_reset_label"):
                lab = _pl.next_reset_label(uid) or ""
                if lab:
                    return lab
        except Exception:
            pass
        import datetime as _dt
        now = _dt.date.today()
        if now.month == 12:
            nxt = _dt.date(now.year + 1, 1, 1)
        else:
            nxt = _dt.date(now.year, now.month + 1, 1)
        return nxt.isoformat()

    orig_settings = g.get("settings_get")

    def settings_get(x):
        if callable(orig_settings):
            try:
                st = orig_settings(x)
            except Exception:
                st = {}
        else:
            st = {}
        if not isinstance(st, dict):
            st = {}
        plan = dict(st.get("plan") or {})
        uid = getattr(x, "uid", None) or ""
        plan["resetsOn"] = plan.get("resetsOn") or _next_reset(str(uid))
        if not plan.get("name"):
            try:
                from backend import plans as _pl
                plan["name"] = (_pl.plan_of(str(uid)) or {}).get("name") or "Matrix Free"
            except Exception:
                plan["name"] = plan.get("name") or "Matrix Free"
        st["plan"] = plan
        return st

    g["settings_get"] = settings_get
    if not _replace_route(g, "GET", "/api/settings", settings_get):
        _replace_route(g, "GET", "settings", settings_get)
        route_dec = g.get("route")
        if callable(route_dec):
            try:
                route_dec("GET", "/api/settings")(settings_get)
            except Exception:
                pass

    orig_points = g.get("points")
    if callable(orig_points):

        def points(x):
            out = orig_points(x)
            if isinstance(out, dict):
                out = dict(out)
                out["resetsOn"] = _next_reset(str(getattr(x, "uid", "") or ""))
            return out

        g["points"] = points
        _replace_route(g, "GET", "user/points", points)

    log.info("support_plan_fix install complete")
