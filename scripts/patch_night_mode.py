#!/usr/bin/env python3
"""Install user BotmatrixNightModeSwitch from hex zlib parts + wire UI."""
from pathlib import Path
import re, zlib

ROOT = Path(__file__).resolve().parents[1]
d = Path(__file__).resolve().parent
hx = ""
for i in range(40):
    p = d / f"nh{i}.hex"
    if not p.exists():
        break
    hx += p.read_text().strip()
if not hx:
    print("no nh hex parts"); raise SystemExit(0)
tsx = zlib.decompress(bytes.fromhex(hx)).decode()
out = ROOT / "src" / "components" / "BotmatrixNightModeSwitch.tsx"
out.write_text(tsx)
print("wrote", out, len(tsx))

css_path = ROOT / "src" / "index.css"
if css_path.exists():
    css = css_path.read_text()
    if "bm-vt-reverse" not in css:
        css = css.rstrip() + """

/* Botmatrix night-mode circular reveal (user animation) */
::view-transition-old(root),
::view-transition-new(root) {
  animation: none;
  mix-blend-mode: normal;
}
::view-transition-old(root) { z-index: 1; }
::view-transition-new(root) { z-index: 2147483646; }
html.bm-vt-reverse::view-transition-old(root) { z-index: 2147483646; }
html.bm-vt-reverse::view-transition-new(root) { z-index: 1; }
html.bm-vt-active *,
html.bm-vt-active *::before,
html.bm-vt-active *::after {
  transition-duration: 0s !important;
}
"""
        css_path.write_text(css)
        print("css patched")

app_path = ROOT / "src" / "App.tsx"
if app_path.exists():
    app = app_path.read_text()
    new_h = """  const handleToggleTheme = (arg?: boolean | React.MouseEvent) => {
    if (typeof arg === 'boolean') {
      setIsDarkMode(arg);
      return;
    }
    setIsDarkMode((prev) => !prev);
  };"""
    app2, n = re.subn(
        r"const handleToggleTheme = \([^)]*\) => \{[\s\S]*?setIsDarkMode\([\s\S]*?\);\s*\};",
        new_h.strip(),
        app,
        count=1,
    )
    app_path.write_text(app2 if n else app)
    print("App handler", n)

def wire(rel, marker, replacement):
    path = ROOT / rel
    if not path.exists():
        return
    t = path.read_text()
    if "BotmatrixNightModeSwitch" not in t:
        if "from 'lucide-react'" in t:
            t = t.replace("from 'lucide-react';", "from 'lucide-react';\nimport { BotmatrixNightModeSwitch } from './BotmatrixNightModeSwitch';", 1)
        else:
            t = "import { BotmatrixNightModeSwitch } from './BotmatrixNightModeSwitch';\n" + t
    if marker not in t:
        path.write_text(t); return
    i = t.find(marker)
    starts = [t.rfind("<motion.button", 0, i), t.rfind("<button", 0, i)]
    start = max(starts)
    if start < 0:
        path.write_text(t); return
    end_m = t.find("</motion.button>", i)
    end_b = t.find("</button>", i)
    candidates = []
    if end_m >= 0: candidates.append((end_m, len("</motion.button>")))
    if end_b >= 0: candidates.append((end_b, len("</button>")))
    if not candidates:
        path.write_text(t); return
    end, elen = min(candidates, key=lambda x: x[0])
    end = end + elen
    if "BotmatrixNightModeSwitch" in t[start:end]:
        path.write_text(t); return
    t = t[:start] + replacement + t[end:]
    path.write_text(t)
    print("wired", rel)

wire("src/components/Sidebar.tsx", 'id="sidebar-theme-toggle-btn"',
     """<BotmatrixNightModeSwitch
              isNight={isDarkMode}
              onToggle={(next) => onToggleTheme(next as any)}
            />""")
wire("src/components/Navbar.tsx", 'id="navbar-theme-toggle-btn"',
     """<BotmatrixNightModeSwitch
          isNight={isDarkMode}
          onToggle={(next) => onToggleTheme(next as any)}
        />""")
wire("src/components/AuthModal.tsx", 'id="auth-theme-toggle-btn"',
     """<BotmatrixNightModeSwitch
          isNight={isDarkMode}
          onToggle={(next) => onToggleTheme(next as any)}
        />""")
print("night mode patch complete")
