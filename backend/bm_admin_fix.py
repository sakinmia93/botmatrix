"""Robust Edit-Bot Admin tab handlers."""
from __future__ import annotations
import json
import logging
import datetime as _dt

log = logging.getLogger("bm_fixes")

_LANG = {
    "en": "English", "bn": "Bengali", "hi": "Hindi", "ar": "Arabic", "ru": "Russian",
    "es": "Spanish", "pt": "Portuguese", "tr": "Turkish", "id": "Indonesian", "ur": "Urdu",
    "fr": "French", "de": "German", "it": "Italian", "zh": "Chinese", "ja": "Japanese",
}


def _lang_name(code: str) -> str:
    c = (code or "").lower().split("-")[0]
    return _LANG.get(c) or (code or "—")


def _empty(days: int, commands=None) -> dict:
    now = _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)
    series = []
    for i in range(days if days != 1 else 24):
        if days == 1:
            h = (now - _dt.timedelta(hours=23 - i)).replace(minute=0, second=0, microsecond=0)
            series.append({"label": h.strftime("%H:00"), "key": h.strftime("%Y-%m-%d %H"), "commands": 0, "errors": 0})
        else:
            d = now - _dt.timedelta(days=days - 1 - i)
            series.append({"label": d.strftime("%b %d"), "key": d.strftime("%Y-%m-%d"), "commands": 0, "errors": 0})
    ugrow = []
    for i in range(30):
        d = now - _dt.timedelta(days=29 - i)
        ugrow.append({"label": d.strftime("%b %d"), "key": d.strftime("%Y-%m-%d"), "new": 0, "active": 0})
    cmds = []
    for n in commands or []:
        cmds.append({"name": n, "runs": 0, "errors": 0, "avgMs": None, "lastRun": "", "percent": 0, "share": 0, "defined": True})
    return {
        "days": days,
        "executions": {
            "total": 0, "errors": 0, "errorRate": 0, "avgMs": None,
            "series": series, "commands": cmds,
        },
        "users": {
            "total": 0, "active24h": 0, "active7d": 0, "active30d": 0,
            "new24h": 0, "new7d": 0, "new30d": 0, "blocked": 0, "left": 0,
            "growth": ugrow, "languages": [],
        },
        "maintenance": {"on": False, "message": "🛠 This bot is under maintenance. Please try again soon.", "since": ""},
    }


def _ensure_admin_tables() -> None:
    try:
        from backend import appdb
        with appdb.db() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT, bot_id TEXT, kind TEXT, tg_user TEXT,
                    ts TEXT, ms INTEGER, cmd TEXT)"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bot_id TEXT, owner_id TEXT, telegram_id TEXT, chat_id TEXT,
                    name TEXT, username TEXT, language_code TEXT,
                    first_seen TEXT, last_active TEXT,
                    is_blocked INTEGER DEFAULT 0, bot_blocked INTEGER DEFAULT 0)"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS global_admins (
                    user_id TEXT NOT NULL, telegram_id TEXT NOT NULL,
                    PRIMARY KEY (user_id, telegram_id))"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS platform_settings (
                    key TEXT PRIMARY KEY, value TEXT)"""
            )
            for sql in (
                "CREATE INDEX IF NOT EXISTS idx_events_bot_ts ON events(bot_id, ts)",
                "CREATE INDEX IF NOT EXISTS idx_chats_bot ON chats(bot_id)",
            ):
                try:
                    c.execute(sql)
                except Exception:
                    pass
    except Exception as e:
        log.warning("admin tables: %s", e)


def apply():
    try:
        from backend import services, appdb, runtime
    except Exception as e:
        log.warning("bm_admin_fix import: %s", e)
        return

    _ensure_admin_tables()

    def admin_overview(uid: str, bot_id: str, days: int = 7) -> dict:
        days = days if days in (1, 7, 30) else 7
        names = []
        try:
            b = services.own_bot(uid, bot_id)
            names = [c.get("name") for c in (appdb.jload(b["commands_json"], []) or []) if c.get("name")]
        except Exception as e:
            log.warning("admin_overview own_bot: %s", e)
            return _empty(days)

        try:
            since = appdb.iso_in(days=-days)
            d24, d7, d30 = appdb.iso_in(hours=-24), appdb.iso_in(days=-7), appdb.iso_in(days=-30)
            ev, chats = [], []
            try:
                with appdb.read() as c:
                    try:
                        cutoff = since if days >= 30 else min(since, d30)
                        ev = list(appdb.rows(
                            c,
                            "SELECT kind, cmd, ms, ts, tg_user FROM events WHERE bot_id=? AND ts>=?",
                            (bot_id, cutoff),
                        ) or [])
                    except Exception as qe:
                        log.warning("admin events query: %s", qe)
                        _ensure_admin_tables()
                    try:
                        chats = list(appdb.rows(
                            c,
                            "SELECT language_code, first_seen, last_active, is_blocked, bot_blocked FROM chats WHERE bot_id=?",
                            (bot_id,),
                        ) or [])
                    except Exception as qe:
                        log.warning("admin chats query: %s", qe)
                        _ensure_admin_tables()
            except Exception as e:
                log.warning("admin read: %s", e)

            def _g(row, key, default=None):
                try:
                    if isinstance(row, dict):
                        return row.get(key, default)
                    return row[key] if key in row.keys() else default
                except Exception:
                    return default

            evw = [e for e in ev if str(_g(e, "ts") or "") >= since]
            runs, errs, msum, last = {}, {}, {}, {}
            for e in evw:
                kind = _g(e, "kind")
                k = _g(e, "cmd") or "(unknown)"
                if kind == "command":
                    runs[k] = runs.get(k, 0) + 1
                    ms = _g(e, "ms")
                    if ms is not None:
                        try:
                            msum.setdefault(k, []).append(int(ms))
                        except Exception:
                            pass
                    ts = str(_g(e, "ts") or "")
                    if ts > last.get(k, ""):
                        last[k] = ts
                elif kind == "error":
                    errs[k] = errs.get(k, 0) + 1

            allk = list(dict.fromkeys(names + sorted(runs, key=lambda x: -runs[x]) + [k for k in errs if k not in runs]))
            top = max(runs.values()) if runs else 0
            commands = []
            for k in allk:
                commands.append({
                    "name": k,
                    "runs": runs.get(k, 0),
                    "errors": errs.get(k, 0),
                    "avgMs": round(sum(msum[k]) / len(msum[k])) if msum.get(k) else None,
                    "lastRun": last.get(k, ""),
                    "percent": round(100 * runs.get(k, 0) / top) if top else 0,
                    "share": round(100 * runs.get(k, 0) / max(1, sum(runs.values())), 1),
                    "defined": k in names,
                })
            commands.sort(key=lambda r: (-r["runs"], r["name"]))

            now = appdb.utcnow()
            series = []
            if days == 1:
                for i in range(24):
                    h = (now - _dt.timedelta(hours=23 - i)).replace(minute=0, second=0, microsecond=0)
                    series.append({"label": h.strftime("%H:00"), "key": h.strftime("%Y-%m-%d %H"), "commands": 0, "errors": 0})
                fmt = "%Y-%m-%d %H"
            else:
                for i in range(days):
                    d = now - _dt.timedelta(days=days - 1 - i)
                    series.append({"label": d.strftime("%b %d"), "key": d.strftime("%Y-%m-%d"), "commands": 0, "errors": 0})
                fmt = "%Y-%m-%d"
            idx = {s["key"]: s for s in series}
            for e in evw:
                t = appdb.parse_iso(_g(e, "ts"))
                s = idx.get(t.strftime(fmt)) if t else None
                if s:
                    if _g(e, "kind") == "command":
                        s["commands"] += 1
                    elif _g(e, "kind") == "error":
                        s["errors"] += 1

            tot_runs, tot_err = sum(runs.values()), sum(errs.values())
            all_ms = [m for v in msum.values() for m in v]

            def cnt(col, since_):
                return sum(1 for r in chats if str(_g(r, col) or "") >= since_)

            langs = {}
            for r in chats:
                code = str(_g(r, "language_code") or "").lower()
                langs[code] = langs.get(code, 0) + 1
            ltotal = max(1, len(chats))
            languages = sorted(
                ({"code": k or "—", "name": _lang_name(k), "users": v, "percent": round(100 * v / ltotal, 1)}
                 for k, v in langs.items()),
                key=lambda r: -r["users"],
            )
            ugrow = []
            for i in range(30):
                d = now - _dt.timedelta(days=29 - i)
                ugrow.append({"label": d.strftime("%b %d"), "key": d.strftime("%Y-%m-%d"), "new": 0, "active": 0})
            gi = {g["key"]: g for g in ugrow}
            for r in chats:
                fs = str(_g(r, "first_seen") or "")
                if fs[:10] in gi:
                    gi[fs[:10]]["new"] += 1
            seen = {}
            for e in ev:
                if _g(e, "kind") == "message" and _g(e, "tg_user"):
                    ts = str(_g(e, "ts") or "")
                    if ts[:10] in gi:
                        seen.setdefault(ts[:10], set()).add(_g(e, "tg_user"))
            for k, v in seen.items():
                gi[k]["active"] = len(v)

            try:
                maint = runtime.maintenance_get(bot_id)
            except Exception:
                maint = {"on": False, "message": "🛠 This bot is under maintenance. Please try again soon.", "since": ""}

            return {
                "days": days,
                "executions": {
                    "total": tot_runs,
                    "errors": tot_err,
                    "errorRate": round(100 * tot_err / tot_runs, 1) if tot_runs else 0,
                    "avgMs": round(sum(all_ms) / len(all_ms)) if all_ms else None,
                    "series": series,
                    "commands": commands,
                },
                "users": {
                    "total": len(chats),
                    "active24h": cnt("last_active", d24),
                    "active7d": cnt("last_active", d7),
                    "active30d": cnt("last_active", d30),
                    "new24h": cnt("first_seen", d24),
                    "new7d": cnt("first_seen", d7),
                    "new30d": cnt("first_seen", d30),
                    "blocked": sum(1 for r in chats if _g(r, "is_blocked")),
                    "left": sum(1 for r in chats if _g(r, "bot_blocked")),
                    "growth": ugrow,
                    "languages": languages,
                },
                "maintenance": maint,
            }
        except Exception as e:
            log.warning("admin_overview robust: %s", e)
            out = _empty(days, names)
            try:
                out["maintenance"] = runtime.maintenance_get(bot_id)
            except Exception:
                pass
            return out

    def admin_maintenance_set(uid: str, bot_id: str, body: dict) -> dict:
        body = body or {}
        services.own_bot(uid, bot_id)
        on = bool(body.get("on"))
        from backend import security
        msg = security.clean_text(body.get("message"), 500) or "🛠 This bot is under maintenance. Please try again soon."
        try:
            prev = runtime.maintenance_get(bot_id)
        except Exception:
            prev = {"on": False, "since": ""}
        since = prev.get("since") if (on and prev.get("on")) else (appdb.now_iso() if on else "")
        with appdb.db() as c:
            c.execute(
                "INSERT OR REPLACE INTO platform_settings (key,value) VALUES (?,?)",
                (f"maint:{bot_id}", json.dumps({"on": on, "message": msg, "since": since})),
            )
        return runtime.maintenance_get(bot_id)

    services.admin_overview = admin_overview
    services.admin_maintenance_set = admin_maintenance_set
    log.info("admin_overview/maintenance robust handlers applied")

apply()
