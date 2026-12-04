#!/usr/bin/env python3
"""Replace all Settings pill toggles with BotmatrixToggleSwitch (same size as bot settings)."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
target = ROOT / "src" / "components" / "SettingsView.tsx"
if not target.exists():
    print("SettingsView.tsx not found"); sys.exit(0)

text = target.read_text()
if text.count("<BotmatrixToggleSwitch") >= 14 and "h-6 w-11" not in text:
    print("Settings toggles already patched")
    sys.exit(0)

if "BotmatrixToggleSwitch" not in text:
    if "from './ConfirmationModal'" in text:
        text = text.replace(
            "import { ConfirmationModal } from './ConfirmationModal';",
            "import { ConfirmationModal } from './ConfirmationModal';\nimport { BotmatrixToggleSwitch } from './BotmatrixToggleSwitch';",
        )
    else:
        text = text.replace(
            "from 'lucide-react';",
            "from 'lucide-react';\nimport { BotmatrixToggleSwitch } from './BotmatrixToggleSwitch';",
            1,
        )

def replace_switch_near(text, unique_snippet, replacement):
    i = text.find(unique_snippet)
    if i < 0:
        return text, False
    start = text.rfind("<button", 0, i)
    end = text.find("</button>", i)
    if start < 0 or end < 0:
        return text, False
    end += len("</button>")
    return text[:start] + replacement + text[end:], True

# Generic: any remaining role=switch with h-6 w-11
pat = re.compile(
    r'<button\b([^>]*)>(?:(?!</button>).)*?h-6 w-11(?:(?!</button>).)*?</button>',
    re.S,
)

def generic_repl(m):
    full = m.group(0)
    cm = re.search(r'aria-checked=\{([^{}]+)\}', full)
    checked = cm.group(1).strip() if cm else None
    om = re.search(r'onClick=\{((?:[^{}]|\([^{}]*\))*)\}', full)
    onclick = om.group(1).strip() if om else None
    if not checked or not onclick:
        return full
    if onclick.startswith('()'):
        on_change = onclick
    elif re.match(r'^[\w.]+$', onclick):
        on_change = f'() => {onclick}()'
    else:
        on_change = f'() => {{ {onclick}; }}'
    return (
        f'<BotmatrixToggleSwitch\n'
        f'                      checked={{!!({checked})}}\n'
        f'                      onChange={{{on_change}}}\n'
        f'                    />'
    )

text2, n = pat.subn(generic_repl, text)
print(f"generic replaced {n}")
text = text2

replacements = [
    (
        "onClick={handleToggleEmailNotifications}\n                      className={`relative inline-flex h-6 w-11",
        """<BotmatrixToggleSwitch
                      checked={!!settings.emailNotifications}
                      onChange={() => handleToggleEmailNotifications()}
                    />""",
    ),
    (
        "onClick={handleToggleDisableAnimations}\n                      className={`relative inline-flex h-6 w-11",
        """<BotmatrixToggleSwitch
                      checked={!!settings.disableAnimations}
                      onChange={() => handleToggleDisableAnimations()}
                    />""",
    ),
    (
        "onClick={handleToggleDeletePermission}\n                      className={`relative inline-flex h-6 w-11",
        """<BotmatrixToggleSwitch
                      checked={!!settings.allowBotCodeToDeleteBots}
                      onChange={() => handleToggleDeletePermission()}
                    />""",
    ),
    (
        'id="pref-toggle-notifications-btn"',
        """<BotmatrixToggleSwitch
                      checked={settings.notificationsEnabled !== false}
                      onChange={() => patchSettings({ notificationsEnabled: settings.notificationsEnabled === false }, settings.notificationsEnabled === false ? 'Notifications turned on' : 'Notifications turned off')}
                    />""",
    ),
    (
        'id="pref-toggle-popups-btn"',
        """<BotmatrixToggleSwitch
                      checked={settings.browserPopups !== false}
                      onChange={() => { const on = settings.browserPopups === false; if (on && 'Notification' in window && Notification.permission === 'default') Notification.requestPermission().catch(() => {}); patchSettings({ browserPopups: on }, on ? 'Browser pop-ups turned on' : 'Browser pop-ups turned off'); }}
                    />""",
    ),
    (
        "id={`pref-toggle-type-${t.key}`}",
        """<BotmatrixToggleSwitch
                                  checked={!!on}
                                  onChange={() => patchSettings({ notificationTypes: { ...(settings.notificationTypes || {}), [t.key]: !on } }, `${t.label} notifications ${on ? 'turned off' : 'turned on'}`)}
                                />""",
    ),
]

for snippet, repl in replacements:
    text, ok = replace_switch_near(text, snippet, repl)
    print(snippet[:40], "OK" if ok else "skip")

print("remaining h-6 w-11", text.count("h-6 w-11"))
print("BotmatrixToggleSwitch", text.count("<BotmatrixToggleSwitch"))
target.write_text(text)
print("patched", target)
