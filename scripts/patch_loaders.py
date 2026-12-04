#!/usr/bin/env python3
"""Wire BotmatrixBrandLoader + button spinner CSS. Brand loader for non-skeleton waits."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

css_path = ROOT / "src" / "index.css"
if css_path.exists():
    css = css_path.read_text()
    if "bm-spin" not in css:
        css += """

/* BOTMATRIX action button + spinner */
.bm-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 9px 16px;
  border-radius: 8px;
  border: 1px solid transparent;
  background: #E4223A;
  color: #fff;
  font: 600 12px/1 system-ui, sans-serif;
  cursor: pointer;
  transition: opacity 0.15s;
}
.bm-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}
.bm-spin {
  width: 14px;
  height: 14px;
  border-radius: 9999px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  animation: bm-rot 0.7s linear infinite;
}
@keyframes bm-rot {
  to { transform: rotate(360deg); }
}
.bm-skel {
  position: relative;
  overflow: hidden;
  border-radius: 6px;
  background: #e5e7eb;
}
html.dark .bm-skel,
.dark .bm-skel {
  background: #22303f;
}
.bm-skel::after {
  content: "";
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.5), transparent);
  animation: bm-wave 1.3s ease-in-out infinite;
}
@keyframes bm-wave {
  100% { transform: translateX(100%); }
}
"""
        css_path.write_text(css)
        print("css loaders")
    else:
        print("css already")

app_path = ROOT / "src" / "App.tsx"
if app_path.exists():
    t = app_path.read_text()
    if "BotmatrixBrandLoader" not in t:
        if "from './components/SkeletonScreen'" in t:
            t = t.replace(
                "from './components/SkeletonScreen';",
                "from './components/SkeletonScreen';\nimport { BotmatrixBrandLoader } from './components/BotmatrixBrandLoader';",
                1,
            )
        else:
            t = "import { BotmatrixBrandLoader } from './components/BotmatrixBrandLoader';\n" + t

        if "botsBooting" not in t:
            t = t.replace(
                "const [isLoadingTab, setIsLoadingTab] = useState(false);",
                "const [isLoadingTab, setIsLoadingTab] = useState(false);\n  const [botsBooting, setBotsBooting] = useState(true);",
                1,
            )

        if "setBotsBooting(false)" not in t:
            t = t.replace(
                "setBots(Array.isArray(backendBots) ? backendBots : []);",
                "setBots(Array.isArray(backendBots) ? backendBots : []);\n        setBotsBooting(false);",
                1,
            )
            t = re.sub(
                r"setBots\(\[\]\);(\s*)(setNotifsLoaded|setIsRefreshing|\} catch)",
                r"setBots([]);\n        setBotsBooting(false);\1\2",
                t,
                count=2,
            )
            if "bm_boot_timeout" not in t:
                inject = """
  // Brand loader safety: stop boot overlay after 12s even if API stalls
  useEffect(() => {
    const t = window.setTimeout(() => setBotsBooting(false), 12000);
    return () => window.clearTimeout(t);
  }, []); // bm_boot_timeout
"""
                t = t.replace(
                    "const [botsBooting, setBotsBooting] = useState(true);",
                    "const [botsBooting, setBotsBooting] = useState(true);" + inject,
                    1,
                )

        old = "{isLoadingTab || isRefreshing ? ("
        new = "{botsBooting && bots.length === 0 && !(isLoadingTab || isRefreshing) ? (\n                  <BotmatrixBrandLoader size=\"lg\" label=\"Loading Botmatrix…\" />\n                ) : isLoadingTab || isRefreshing ? ("
        if old in t and "botsBooting && bots.length === 0" not in t:
            t = t.replace(old, new, 1)
            print("app ternary")
        app_path.write_text(t)
        print("app patched")
    else:
        print("app already")

studio = ROOT / "src" / "components" / "BotStudioView.tsx"
if studio.exists():
    st = studio.read_text()
    if "BotmatrixBrandLoader" not in st:
        st = "import { BotmatrixBrandLoader } from './BotmatrixBrandLoader';\n" + st
        st2, n = re.subn(
            r"(<(?:div|span)[^>]*>)\s*Loading(?:\s+editor)?[.…]*\s*(</(?:div|span)>)",
            r'<BotmatrixBrandLoader size="md" label="Loading editor…" />',
            st,
            count=5,
            flags=re.I,
        )
        if n:
            st = st2
            print("studio replaced loading text", n)
        studio.write_text(st)
        print("studio import")
    else:
        print("studio ok")

db = ROOT / "src" / "components" / "BotDatabaseView.tsx"
if db.exists():
    d = db.read_text()
    if "BotmatrixBrandLoader" not in d:
        d = "import { BotmatrixBrandLoader } from './BotmatrixBrandLoader';\n" + d
        if "DatabaseTableSkeleton" not in d:
            d3, n3 = re.subn(
                r">Loading\.\.\.<",
                '><BotmatrixBrandLoader size="sm" label="Loading database…" /><',
                d,
                count=2,
            )
            if n3:
                d = d3
                print("db loading text", n3)
        db.write_text(d)
        print("db import")
    else:
        print("db ok")

print("patch_loaders done")
