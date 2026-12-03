import pathlib
import re

studio = pathlib.Path("src/components/BotStudioView.tsx")
if not studio.exists():
    print("BotStudioView missing")
    raise SystemExit(0)
t = studio.read_text(encoding="utf-8")
changed = 0
if "BotmatrixToggleSwitch" not in t:
    for needle in ("from 'react';", 'from "react";', "from 'react'", 'from "react"'):
        if needle in t:
            t = t.replace(needle, needle + "\nimport { BotmatrixToggleSwitch } from './BotmatrixToggleSwitch';", 1)
            changed += 1
            print("import injected")
            break

if "BotmatrixToggleSwitch" in t and "checked={!!bot.fasterResponse}" in t:
    print("toggles already use BotmatrixToggleSwitch")
else:
    pat_mt = re.compile(
        r"(Faster Response \(MTProto\)[\s\S]*?</p>\s*</div>\s*)"
        r"<button[\s\S]*?onClick=\{\(\) => \{[\s\S]*?fasterResponse[\s\S]*?\}\s*\}[\s\S]*?</button>",
        re.M,
    )
    repl_mt = (
        r"\1"
        r"<BotmatrixToggleSwitch\n"
        r"                checked={!!bot.fasterResponse}\n"
        r"                title={bot.fasterResponse ? 'Disable MTProto' : 'Enable MTProto'}\n"
        r"                onChange={(next) => {\n"
        r"                  onUpdateBot({ ...bot, fasterResponse: next });\n"
        r"                  showToast(next ? 'Enabled MTProto acceleration' : 'Disabled MTProto');\n"
        r"                }}\n"
        r"              />"
    )
    t2, n1 = pat_mt.subn(repl_mt, t, count=1)
    if n1:
        t = t2
        changed += 1
        print("MTProto toggle replaced")
    else:
        print("MTProto pattern not found")

    pat_at = re.compile(
        r"(Auto-Translate \(92 languages\)[\s\S]*?</p>\s*</div>\s*)"
        r"<button[\s\S]*?onClick=\{\(\) => \{[\s\S]*?autoTranslate[\s\S]*?\}\s*\}[\s\S]*?</button>",
        re.M,
    )
    repl_at = (
        r"\1"
        r"<BotmatrixToggleSwitch\n"
        r"                checked={!!bot.autoTranslate}\n"
        r"                title={bot.autoTranslate ? 'Disable Auto-Translate' : 'Enable Auto-Translate'}\n"
        r"                onChange={(next) => {\n"
        r"                  onUpdateBot({ ...bot, autoTranslate: next });\n"
        r"                  showToast(next ? 'Enabled Auto-Translate' : 'Disabled Auto-Translate');\n"
        r"                }}\n"
        r"              />"
    )
    t2, n2 = pat_at.subn(repl_at, t, count=1)
    if n2:
        t = t2
        changed += 1
        print("Auto-Translate toggle replaced")
    else:
        print("Auto-Translate pattern not found")

studio.write_text(t, encoding="utf-8")
print("done changes", changed)
