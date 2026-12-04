"""Runtime fixes: support ticket schema/500 + plan.resetsOn."""
from __future__ import annotations
import logging

log = logging.getLogger("botmatrix.support_plan_fix")


def install(g: dict) -> None:
    try:
        from backend import appdb
    except Exception as e:
        log.warning("appdb import failed: %s", e)
        return

    # Schema for support tickets
    try:
        with appdb.db() as c:
            try:
                info = c.execute("PRAGMA table_info(support_tickets)").fetchall()
            except Exception:
                info = []
            cols = set()
            for row in info:
                try:
                    cols.add(row[1] if not isinstance(row, dict) else row.get("name"))
                except Exception:
                    pass
            alters = [
                ("subject", "TEXT"),
                ("department", "TEXT"),
                ("priority", "TEXT DEFAULT 'Normal'"),
                ("updated_at", "TEXT"),
                ("user_id", "TEXT"),
                ("status", "TEXT DEFAULT 'open'"),
                ("category", "TEXT"),
                ("name", "TEXT"),
                ("email", "TEXT"),
                ("message", "TEXT"),
                ("created_at", "TEXT"),
            ]
            if not cols:
                c.execute(
                    """CREATE TABLE IF NOT EXISTS support_tickets (
                    id TEXT PRIMARY KEY, name TEXT, email TEXT, message TEXT, category TEXT, created_at TEXT,
                    user_id TEXT, status TEXT DEFAULT 'open', subject TEXT, department TEXT,
                    priority TEXT DEFAULT 'Normal', updated_at TEXT)"""
                )
            else:
                for col, typ in alters:
                    if col not in cols:
                        try:
                            c.execute(f"ALTER TABLE support_tickets ADD COLUMN {col} {typ}")
                        except Exception:
                            pass
            c.execute(
                """CREATE TABLE IF NOT EXISTS support_ticket_replies (
                id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL, user_id TEXT, is_staff INTEGER DEFAULT 0,
                message TEXT NOT NULL, created_at TEXT, author_name TEXT, delivered_at TEXT, seen_at TEXT)"""
            )
        log.info("support schema ensured")
    except Exception as e:
        log.warning("support schema ensure failed: %s", e)

    # Patch settings_get for resetsOn
    try:
        orig = g.get("settings_get")
        if callable(orig):

            def settings_get(x):
                st = orig(x)
                try:
                    from backend import plans as _pl
                    label = ""
                    if hasattr(_pl, "next_reset_label"):
                        label = _pl.next_reset_label(getattr(x, "uid", None) or "") or ""
                    if not label:
                        import datetime as _dt
                        now = _dt.date.today()
                        if now.month == 12:
                            nxt = _dt.date(now.year + 1, 1, 1)
                        else:
                            nxt = _dt.date(now.year, now.month + 1, 1)
                        label = nxt.isoformat()
                    plan = dict((st or {}).get("plan") or {})
                    plan["resetsOn"] = label
                    st = dict(st or {})
                    st["plan"] = plan
                except Exception:
                    pass
                return st

            g["settings_get"] = settings_get
            log.info("settings_get patched for resetsOn")
    except Exception as e:
        log.warning("settings_get patch failed: %s", e)

    # Harden POST /api/help-support/ticket
    try:
        route_dec = g.get("route")
        ApiError = g.get("ApiError")
        security = g.get("security")
        if not (route_dec and ApiError and security):
            return
        _TICKET_DEPTS = g.get("_TICKET_DEPTS") or {
            "General", "Billing", "Technical", "Bug Report", "Feature Request", "Account", "Other"
        }
        _TICKET_PRIOS = g.get("_TICKET_PRIOS") or {"Low", "Normal", "High", "Urgent"}
        _rg = g.get("_rg") or (
            lambda obj, key, default="": (
                (obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)) or default
            )
        )

        @route_dec("POST", "/api/help-support/ticket")
        def ticket(x):
            body = x.body if isinstance(getattr(x, "body", None), dict) else {}
            msg = security.clean_text(body.get("message"), 4000)
            if not msg:
                raise ApiError("Please write your message.", 400)
            subject = security.clean_text(
                body.get("subject") or body.get("category") or "Support request", 120
            )
            if not subject:
                raise ApiError("Please add a subject.", 400)
            dept = security.clean_text(
                body.get("department") or body.get("category") or "General", 60
            )
            if dept not in _TICKET_DEPTS:
                dept = "General"
            priority = security.clean_text(body.get("priority") or "Normal", 20)
            if priority not in _TICKET_PRIOS:
                priority = "Normal"
            uid = getattr(x, "uid", None)
            if not uid:
                raise ApiError("Please sign in to submit a ticket.", 401)
            if security.rate_limit(f"tk:{uid}", 10, 3600):
                raise ApiError("Too many tickets. Try again later.", 429)
            tid = "TKT-" + security.new_code(6)
            now = appdb.now_iso()
            user = getattr(x, "user", None) or {}
            uname = str(_rg(user, "name", "") or "")[:120]
            uemail = str(_rg(user, "email", "") or "")[:200]
            try:
                with appdb.db() as c:
                    c.execute(
                        "INSERT INTO support_tickets "
                        "(id,name,email,message,category,created_at,user_id,status,subject,department,priority,updated_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (tid, uname, uemail, msg, dept, now, uid, "open", subject, dept, priority, now),
                    )
            except Exception:
                with appdb.db() as c:
                    c.execute(
                        "INSERT INTO support_tickets "
                        "(id,name,email,message,category,created_at,user_id,status) "
                        "VALUES (?,?,?,?,?,?,?,?)",
                        (tid, uname, uemail, msg, dept, now, uid, "open"),
                    )
            return {"success": True, "ticketId": tid, "ok": True}

        g["ticket"] = ticket
        log.info("help-support ticket route hardened")
    except Exception as e:
        log.warning("ticket harden failed: %s", e)
