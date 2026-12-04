#!/usr/bin/env python3
"""Telegram-style circular reveal for dark/light theme toggle."""
from pathlib import Path
import re
import base64

ROOT = Path(__file__).resolve().parents[1]

UTIL = base64.b64decode("LyoqIFRlbGVncmFtLXN0eWxlIGNpcmN1bGFyIHJldmVhbCB3aGVuIHN3aXRjaGluZyBsaWdodC9kYXJrIHRoZW1lLiAqLwpleHBvcnQgdHlwZSBUaGVtZUNsaWNrUG9pbnQgPSB7IGNsaWVudFg6IG51bWJlcjsgY2xpZW50WTogbnVtYmVyIH07CgpleHBvcnQgZnVuY3Rpb24gYXBwbHlDaXJjdWxhclRoZW1lVHJhbnNpdGlvbigKICBuZXh0RGFyazogYm9vbGVhbiwKICBwb2ludD86IFRoZW1lQ2xpY2tQb2ludCB8IG51bGwKKTogdm9pZCB7CiAgaWYgKHR5cGVvZiBkb2N1bWVudCA9PT0gInVuZGVmaW5lZCIpIHJldHVybjsKCiAgY29uc3Qgcm9vdCA9IGRvY3VtZW50LmRvY3VtZW50RWxlbWVudDsKICBjb25zdCBhcHBseSA9ICgpID0+IHsKICAgIGlmIChuZXh0RGFyaykgcm9vdC5jbGFzc0xpc3QuYWRkKCJkYXJrIik7CiAgICBlbHNlIHJvb3QuY2xhc3NMaXN0LnJlbW92ZSgiZGFyayIpOwogICAgdHJ5IHsKICAgICAgbG9jYWxTdG9yYWdlLnNldEl0ZW0oInRlbGVib3RfdGhlbWUiLCBuZXh0RGFyayA/ICJkYXJrIiA6ICJsaWdodCIpOwogICAgfSBjYXRjaCB7CiAgICAgIC8qIGlnbm9yZSAqLwogICAgfQogIH07CgogIGNvbnN0IHJlZHVjZWQgPQogICAgdHlwZW9mIHdpbmRvdyAhPT0gInVuZGVmaW5lZCIgJiYKICAgICEhd2luZG93Lm1hdGNoTWVkaWE/LiggKHByZWZlcnMtcmVkdWNlZC1tb3Rpb246IHJlZHVjZSkiKT8ubWF0Y2hlczsKCiAgLy8gZXNsaW50LWRpc2FibGUtbmV4dC1saW5lIEB0eXBlc2NyaXB0LWVzbGludC9uby1leHBsaWNpdC1hbnkKICBjb25zdCBzdGFydFZUID0gKGRvY3VtZW50IGFzIGFueSkuc3RhcnRWaWV3VHJhbnNpdGlvbiBhcwogICAgfCAoKGNiOiAoKSA9PiB2b2lkKSA9PiB7IHJlYWR5OiBQcm9taXNlPHZvaWQ+IH0pCiAgICB8IHVuZGVmaW5lZDsKCiAgaWYgKHJlZHVjZWQgfHwgIXN0YXJ0VlQgfHwgIXBvaW50KSB7CiAgICBhcHBseSgpOwogICAgcmV0dXJuOwogIH0KCiAgY29uc3QgeCA9IHBvaW50LmNsaWVudFg7CiAgY29uc3QgeSA9IHBvaW50LmNsaWVudFk7CiAgY29uc3QgZW5kUmFkaXVzID0gTWF0aC5oeXBvdCgKICAgIE1hdGgubWF4KHgsIHdpbmRvdy5pbm5lcldpZHRoIC0geCksCiAgICBNYXRoLm1heCh5LCB3aW5kb3cuaW5uZXJIZWlnaHQgLSB5KQogICk7CgogIHRyeSB7CiAgICBjb25zdCB0cmFuc2l0aW9uID0gc3RhcnRWVCgoKSA9PiB7CiAgICAgIGFwcGx5KCk7CiAgICB9KTsKICAgIHRyYW5zaXRpb24ucmVhZHkKICAgICAgLnRoZW4oKCkgPT4gewogICAgICAgIHJvb3QuYW5pbWF0ZSgKICAgICAgICAgIHsKICAgICAgICAgICAgY2xpcFBhdGg6IFsKICAgICAgICAgICAgICBgY2lyY2xlKDBweCBhdCAke3h9cHggJHt5fXB4KWAsCiAgICAgICAgICAgICAgYGNpcmNsZSgle2VuZFJhZGl1c330cHggYXQgJHt4fXB4ICR7eX1weClgLAogICAgICAgICAgICBdLAogICAgICAgICAgfSwKICAgICAgICAgIHsKICAgICAgICAgICAgZHVyYXRpb246IDUwMCwKICAgICAgICAgICAgZWFzaW5nOiAiY3ViaWMtYmV6aWVyKDAuNCwgMCwgMC4yLCAxKSIsCiAgICAgICAgICAgIC8vIEB0cy1leHBlY3QtZXJyb3IgVmlldyBUcmFuc2l0aW9uIHBzZXVkby1lbGVtZW50CiAgICAgICAgICAgIHBzZXVkb0VsZW1lbnQ6ICI6OnZpZXctdHJhbnNpdGlvbi1uZXcocm9vdCkiLAogICAgICAgICAgfQogICAgICAgICk7CiAgICAgIH0pCiAgICAgIC5jYXRjaCgoKSA9PiB7fSk7CiAgfSBjYXRjaCB7CiAgICBhcHBseSgpOwogIH0KfQo=").decode()

util_path = ROOT / "src" / "utils" / "themeTransition.ts"
util_path.parent.mkdir(parents=True, exist_ok=True)
util_path.write_text(UTIL)
print("wrote", util_path, len(UTIL))

css_path = ROOT / "src" / "index.css"
if css_path.exists():
    css = css_path.read_text()
    if "view-transition-old" not in css:
        css = css.rstrip() + """

/* Telegram-like circular reveal theme transition (View Transitions API) */
::view-transition-old(root),
::view-transition-new(root) {
  animation: none;
  mix-blend-mode: normal;
}
::view-transition-old(root) {
  z-index: 1;
}
::view-transition-new(root) {
  z-index: 2147483646;
}
@media (prefers-reduced-motion: reduce) {
  ::view-transition-old(root),
  ::view-transition-new(root) {
    animation-duration: 0.001ms !important;
  }
}
"""
        css_path.write_text(css)
        print("css patched")
    else:
        print("css already has view-transition")

app_path = ROOT / "src" / "App.tsx"
if app_path.exists():
    app = app_path.read_text()
    if "applyCircularThemeTransition" not in app:
        if "from './utils/safeStorage'" in app:
            app = app.replace(
                "import { safeGet, safeJsonParse, safeRemove } from './utils/safeStorage';",
                "import { safeGet, safeJsonParse, safeRemove } from './utils/safeStorage';\nimport { applyCircularThemeTransition } from './utils/themeTransition';",
            )
        else:
            app = "import { applyCircularThemeTransition } from './utils/themeTransition';\n" + app
    new_toggle = (
        "  const handleToggleTheme = (e?: React.MouseEvent) => {\n"
        "    const next = !isDarkMode;\n"
        "    const point = e ? { clientX: e.clientX, clientY: e.clientY } : null;\n"
        "    applyCircularThemeTransition(next, point);\n"
        "    setIsDarkMode(next);\n"
        "  };"
    )
    app2, n = re.subn(
        r"const handleToggleTheme = \(\) => \{\s*setIsDarkMode\(\(prev\) => !prev\);\s*\};",
        new_toggle.strip(),
        app,
        count=1,
    )
    app_path.write_text(app2 if n else app)
    print("App.tsx toggle patched" if n else "App.tsx written n=0")
else:
    print("App.tsx missing")
