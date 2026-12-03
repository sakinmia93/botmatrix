"""Install plan resetsOn on settings_get + points after server bootstrap."""
from __future__ import annotations

import logging

log = logging.getLogger("bm_plan_hooks")


def install(g: dict) -> None:
    try:
        from backend import plans as _pl
    except Exception:
        log.exception("plans import")
        return

    pts = g.get("points")
    if callable(pts):

        def points_wrapped(x):
            out = pts(x)
            if isinstance(out, dict):
                try:
                    out["resetsOn"] = _pl.next_reset_label(x.uid)
                except Exception:
                    out.setdefault("resetsOn", "")
            return out

        g["points"] = points_wrapped

    sg = g.get("settings_get")
    if callable(sg):

        def settings_get_wrapped(x):
            st = sg(x)
            if isinstance(st, dict):
                plan = st.get("plan") if isinstance(st.get("plan"), dict) else {}
                if not isinstance(plan, dict):
                    plan = {}
                try:
                    plan["resetsOn"] = _pl.next_reset_label(x.uid)
                except Exception:
                    plan["resetsOn"] = plan.get("resetsOn") or ""
                st["plan"] = plan
            return st

        g["settings_get"] = settings_get_wrapped

    log.info("bm_plan_hooks: points + settings_get patched")
