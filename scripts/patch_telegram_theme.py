#!/usr/bin/env python3
"""Only circular-reveal animation for existing dark/light toggle. No UI redesign."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

css_path = ROOT / "src" / "index.css"
if css_path.exists():
    css = css_path.read_text()
    if "bm-vt-active" not in css:
        css += """

/* Circular reveal theme transition (Telegram-style) - animation only */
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
        print("css animation")

app_path = ROOT / "src" / "App.tsx"
if app_path.exists():
    t = app_path.read_text()
    t = re.sub(
        r"\nimport type \{ ThemeMode \} from './components/BotmatrixTelegramThemeSwitch';",
        "",
        t,
    )
    if "const [themeMode, setThemeMode]" in t:
        t = re.sub(
            r"const \[themeMode, setThemeMode\] = useState<ThemeMode>\(\(\) => \{[\s\S]*?setThemeMode\(next \? 'dark' : 'day'\);\s*\};?",
            """const [isDarkMode, setIsDarkMode] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    try {
      return safeGet('telebot_theme') === 'dark';
    } catch {
      return false;
    }
  });""",
            t,
            count=1,
        )
        print("restored isDarkMode state")

    if "data-theme" in t and "themeMode" in t:
        t = re.sub(
            r"  useEffect\(\(\) => \{\n    const root = document\.documentElement;\n    root\.setAttribute\('data-theme', themeMode\);[\s\S]*?\}, \[themeMode\]\);",
            """  useEffect(() => {
    const root = document.documentElement;
    if (isDarkMode) {
      root.classList.add('dark');
      localStorage.setItem('telebot_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('telebot_theme', 'light');
    }
  }, [isDarkMode]);""",
            t,
            count=1,
        )
        print("restored theme effect")

    new_handler = """  const handleToggleTheme = (e?: React.MouseEvent) => {
    const next = !isDarkMode;
    const doc = document as Document & {
      startViewTransition?: (cb: () => void) => {
        ready: Promise<void>;
        finished: Promise<void>;
      };
    };

    const apply = () => {
      setIsDarkMode(next);
      const root = document.documentElement;
      root.classList.toggle('dark', next);
      try {
        localStorage.setItem('telebot_theme', next ? 'dark' : 'light');
      } catch {
        /* ignore */
      }
    };

    if (
      !doc.startViewTransition ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      apply();
      return;
    }

    let x = window.innerWidth / 2;
    let y = window.innerHeight / 2;
    if (e && 'clientX' in e) {
      x = e.clientX;
      y = e.clientY;
    }
    const endRadius = Math.hypot(
      Math.max(x, window.innerWidth - x),
      Math.max(y, window.innerHeight - y)
    );

    const root = document.documentElement;
    const isReverse = !next;
    root.classList.add('bm-vt-active');
    if (isReverse) root.classList.add('bm-vt-reverse');

    const transition = doc.startViewTransition(() => {
      apply();
    });
    transition.ready
      .then(() => {
        const clipPath = [
          `circle(0px at ${x}px ${y}px)`,
          `circle(${endRadius}px at ${x}px ${y}px)`,
        ];
        root.animate(
          { clipPath: isReverse ? [...clipPath].reverse() : clipPath },
          {
            duration: 580,
            easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
            fill: 'both',
            // @ts-expect-error View Transition pseudo-element
            pseudoElement: isReverse
              ? '::view-transition-old(root)'
              : '::view-transition-new(root)',
          }
        );
      })
      .catch(() => {});
    transition.finished.finally(() => {
      root.classList.remove('bm-vt-active', 'bm-vt-reverse');
    });
  };"""

    m = re.search(r"const handleToggleTheme = \([^)]*\) => \{.*?\n  \};", t, re.S)
    if m:
        t = t[: m.start()] + new_handler.strip() + t[m.end() :]
        print("handler animated")
    else:
        print("handler not found")

    app_path.write_text(t)

for rel in (
    "src/components/Sidebar.tsx",
    "src/components/Navbar.tsx",
    "src/components/AuthModal.tsx",
):
    path = ROOT / rel
    if not path.exists():
        continue
    t = path.read_text()
    changed = False
    if "BotmatrixTelegramThemeSwitch" in t:
        t = re.sub(
            r"\nimport \{ BotmatrixTelegramThemeSwitch \} from './BotmatrixTelegramThemeSwitch';",
            "",
            t,
        )
        if (
            'id="sidebar-theme-toggle-btn"' in t
            or 'id="navbar-theme-toggle-btn"' in t
            or 'id="auth-theme-toggle-btn"' in t
        ):
            t = re.sub(r"<BotmatrixTelegramThemeSwitch[\s\S]*?/>", "", t)
            changed = True
            print("removed 3-mode switch", rel)
        else:
            print("WARNING: 3-mode present but original button missing", rel)
    if "BotmatrixNightModeSwitch" in t:
        t = re.sub(
            r"\nimport \{ BotmatrixNightModeSwitch \} from './BotmatrixNightModeSwitch';",
            "",
            t,
        )
        t = re.sub(r"<BotmatrixNightModeSwitch[\s\S]*?/>", "", t)
        changed = True
        print("removed night switch", rel)
    if changed:
        path.write_text(t)

print("animation-only patch complete")
