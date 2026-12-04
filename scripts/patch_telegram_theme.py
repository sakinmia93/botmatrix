#!/usr/bin/env python3
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# Component is committed at src/components/BotmatrixTelegramThemeSwitch.tsx
# This script only wires App + CSS + Sidebar/Navbar/Auth

css_path = ROOT / "src" / "index.css"
if css_path.exists():
    css = css_path.read_text()
    if 'data-theme="night"' not in css:
        css += """

/* Telegram 3-mode theme + circular reveal */
:root, html[data-theme="day"] { --bm-bg: #f4f5f7; --bm-surface: #ffffff; color-scheme: light; }
html[data-theme="dark"] { --bm-bg: #0e1621; --bm-surface: #17212b; color-scheme: dark; }
html[data-theme="night"] { --bm-bg: #05070b; --bm-surface: #0e1118; color-scheme: dark; }
html[data-theme="night"] body { background-color: #05070b; }
::view-transition-old(root), ::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
::view-transition-old(root) { z-index: 1; }
::view-transition-new(root) { z-index: 2147483646; }
html.bm-vt-reverse::view-transition-old(root) { z-index: 2147483646; }
html.bm-vt-reverse::view-transition-new(root) { z-index: 1; }
html.bm-vt-active *, html.bm-vt-active *::before, html.bm-vt-active *::after { transition-duration: 0s !important; }
"""
        css_path.write_text(css)
        print("css")

app_path = ROOT / "src" / "App.tsx"
if app_path.exists():
    t = app_path.read_text()
    if "ThemeMode" not in t:
        t = t.replace(
            "from './utils/safeStorage';",
            "from './utils/safeStorage';\nimport type { ThemeMode } from './components/BotmatrixTelegramThemeSwitch';",
        )
    if "themeMode" not in t:
        needle = "const [isDarkMode, setIsDarkMode] = useState<boolean>(() => {"
        i = t.find(needle)
        if i >= 0:
            j = t.find("});", i)
            if j > i:
                t = t[:i] + """const [themeMode, setThemeMode] = useState<ThemeMode>(() => {
    if (typeof window === 'undefined') return 'day';
    try {
      const v = safeGet('telebot_theme');
      if (v === 'night' || v === 'dark') return v as ThemeMode;
      return 'day';
    } catch {
      return 'day';
    }
  });
  const isDarkMode = themeMode !== 'day';
  const setIsDarkMode = (v: boolean | ((p: boolean) => boolean)) => {
    const next = typeof v === 'function' ? v(isDarkMode) : v;
    setThemeMode(next ? 'dark' : 'day');
  }""" + t[j+3:]
                print("state")
    if "themeMode" in t and "data-theme" not in t:
        old = """  useEffect(() => {
    const root = document.documentElement;
    if (isDarkMode) {
      root.classList.add('dark');
      localStorage.setItem('telebot_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('telebot_theme', 'light');
    }
  }, [isDarkMode]);"""
        new = """  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute('data-theme', themeMode);
    if (themeMode !== 'day') {
      root.classList.add('dark');
      localStorage.setItem('telebot_theme', themeMode);
    } else {
      root.classList.remove('dark');
      localStorage.setItem('telebot_theme', 'light');
    }
  }, [themeMode]);"""
        if old in t:
            t = t.replace(old, new)
            print("effect")
    m = re.search(r"const handleToggleTheme = \([^)]*\) => \{.*?\n  \};", t, re.S)
    if m and "setThemeMode" not in m.group(0):
        t = t[:m.start()] + """const handleToggleTheme = (arg?: boolean | ThemeMode | React.MouseEvent) => {
    if (arg === 'day' || arg === 'dark' || arg === 'night') {
      setThemeMode(arg);
      return;
    }
    if (typeof arg === 'boolean') {
      setThemeMode(arg ? 'dark' : 'day');
      return;
    }
    setThemeMode((prev) => (prev === 'day' ? 'dark' : 'day'));
  };""" + t[m.end():]
        print("handler")
    app_path.write_text(t)

REPL = """<BotmatrixTelegramThemeSwitch
              mode={isDarkMode ? 'dark' : 'day'}
              onChange={(m) => onToggleTheme(m as any)}
            />"""

def wire(rel, markers):
    path = ROOT / rel
    if not path.exists():
        return
    t = path.read_text()
    if "BotmatrixTelegramThemeSwitch" not in t:
        if "from 'lucide-react'" in t:
            t = t.replace("from 'lucide-react';", "from 'lucide-react';\nimport { BotmatrixTelegramThemeSwitch } from './BotmatrixTelegramThemeSwitch';", 1)
        else:
            t = "import { BotmatrixTelegramThemeSwitch } from './BotmatrixTelegramThemeSwitch';\n" + t
    if "<BotmatrixTelegramThemeSwitch" in t:
        path.write_text(t)
        print("has", rel)
        return
    if "BotmatrixNightModeSwitch" in t:
        t = re.sub(r"<BotmatrixNightModeSwitch[\s\S]*?/>", REPL, t, count=3)
        print("night", rel)
    for mid in markers:
        if mid not in t or "<BotmatrixTelegramThemeSwitch" in t:
            continue
        i = t.find(mid)
        starts = [t.rfind("<motion.button", 0, i), t.rfind("<button", 0, i)]
        start = max(starts)
        if start < 0:
            continue
        end_m, end_b = t.find("</motion.button>", i), t.find("</button>", i)
        cands = []
        if end_m >= 0:
            cands.append((end_m, 16))
        if end_b >= 0:
            cands.append((end_b, 9))
        if not cands:
            continue
        end, elen = min(cands, key=lambda x: x[0])
        t = t[:start] + REPL + t[end + elen :]
        print("btn", rel)
        break
    path.write_text(t)

wire("src/components/Sidebar.tsx", ['id="sidebar-theme-toggle-btn"'])
wire("src/components/Navbar.tsx", ['id="navbar-theme-toggle-btn"'])
wire("src/components/AuthModal.tsx", ['id="auth-theme-toggle-btn"'])
print("complete")
