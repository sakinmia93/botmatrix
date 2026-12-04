#!/usr/bin/env python3
"""Frontend: plan resetsOn + replace-all."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

sv = ROOT / "src" / "components" / "SettingsView.tsx"
if sv.exists():
    t = sv.read_text()
    t2 = t
    if "{settings.plan.resetsOn}" in t2 and "settings.plan.resetsOn &&" not in t2:
        t2 = t2.replace(
            "{settings.plan.resetsOn}",
            "{(settings.plan.resetsOn && settings.plan.resetsOn !== '-' && settings.plan.resetsOn !== '\u2026' && settings.plan.resetsOn !== '...') ? settings.plan.resetsOn : (() => { const d = new Date(); const n = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1)); return n.toISOString().slice(0, 10); })()}",
        )
    if "getSettings().then" not in t2 and "getPoints().then" in t2:
        t2 = t2.replace(
            """apiService.getPoints().then((p) => {
      setSettings((prev) => ({ ...prev, plan: { ...prev.plan, name: p.plan || prev.plan.name, remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));
    }).catch(() => {});""",
            """apiService.getPoints().then((p: any) => {
      setSettings((prev) => ({ ...prev, plan: { ...prev.plan, name: p.plan || prev.plan.name, remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0, resetsOn: p.resetsOn || prev.plan.resetsOn } }));
    }).catch(() => {});
    apiService.getSettings().then((st: any) => {
      if (st?.plan) setSettings((prev) => ({ ...prev, plan: { ...prev.plan, ...st.plan } }));
    }).catch(() => {});""",
        )
    if t2 != t:
        sv.write_text(t2)
        print("SettingsView plan date fixed")
    else:
        print("SettingsView already ok or pattern mismatch")

studio = ROOT / "src" / "components" / "BotStudioView.tsx"
if studio.exists():
    st = studio.read_text()
    if "onConfirm={handleApplyReplaceAll}" not in st and "onConfirmReplaceAll={handleApplyReplaceAll}" in st:
        st = st.replace(
            "onConfirmReplaceAll={handleApplyReplaceAll}",
            "onConfirm={handleApplyReplaceAll}\n        onConfirmReplaceAll={handleApplyReplaceAll}",
        )
        print("studio onConfirm")
    if "re.test(line)" in st:
        st = st.replace(
            """            const re = new RegExp(globalCodeSearch, matchCase ? 'g' : 'gi');
            if (re.test(line)) {
              matchedInLine = true;
              const matches = line.match(re);
              commandMatches += matches ? matches.length : 1;
              newLine = line.replace(re, replaceSearchText);
            }""",
            """            const flags = matchCase ? 'g' : 'gi';
            const re = new RegExp(globalCodeSearch, flags);
            const matches = line.match(re);
            if (matches && matches.length > 0) {
              matchedInLine = true;
              commandMatches += matches.length;
              newLine = line.replace(new RegExp(globalCodeSearch, flags), replaceSearchText);
            }""",
        )
        print("studio regex")
    studio.write_text(st)

modal = ROOT / "src" / "components" / "ReplaceAllDiffModal.tsx"
if modal.exists():
    t = modal.read_text()
    if "onConfirmReplaceAll" not in t:
        t = t.replace(
            "onConfirm: (selectedCommandIds: string[]) => void;",
            "onConfirm?: (selectedCommandIds: string[]) => void;\n  onConfirmReplaceAll?: (selectedCommandIds: string[]) => void;",
        )
        t = t.replace("  onConfirm,\n  searchQuery,", "  onConfirm,\n  onConfirmReplaceAll,\n  searchQuery,")
        t = t.replace("onConfirm(selectedIds)", "(onConfirm || onConfirmReplaceAll)?.(selectedIds)")
        modal.write_text(t)
        print("modal alias")

print("patch_support_replace_plan done")
