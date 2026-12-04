#!/usr/bin/env python3
"""Fix Replace All prop + regex; Settings plan resetsOn display fallback."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

modal = ROOT / "src" / "components" / "ReplaceAllDiffModal.tsx"
if modal.exists():
    t = modal.read_text()
    if "onConfirmReplaceAll" not in t:
        t = t.replace(
            "onConfirm: (selectedCommandIds: string[]) => void;",
            "onConfirm?: (selectedCommandIds: string[]) => void;\n  onConfirmReplaceAll?: (selectedCommandIds: string[]) => void;",
        )
        t = t.replace(
            "  onConfirm,\n  searchQuery,",
            "  onConfirm,\n  onConfirmReplaceAll,\n  searchQuery,",
        )
        if "onConfirm(selectedIds)" in t:
            t = t.replace(
                "onConfirm(selectedIds)",
                "(onConfirm || onConfirmReplaceAll)?.(selectedIds)",
            )
        modal.write_text(t)
        print("modal prop alias")
    else:
        print("modal already")

studio = ROOT / "src" / "components" / "BotStudioView.tsx"
if studio.exists():
    st = studio.read_text()
    if "onConfirmReplaceAll={handleApplyReplaceAll}" in st and "onConfirm={handleApplyReplaceAll}" not in st:
        st = st.replace(
            "onConfirmReplaceAll={handleApplyReplaceAll}",
            "onConfirm={handleApplyReplaceAll}\n        onConfirmReplaceAll={handleApplyReplaceAll}",
        )
        print("studio onConfirm wired")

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
        print("studio regex fix")
    studio.write_text(st)

sv = ROOT / "src" / "components" / "SettingsView.tsx"
if sv.exists():
    t = sv.read_text()
    if "getSettings().then((st" not in t and "getPoints().then" in t:
        t = t.replace(
            """apiService.getPoints().then((p) => {
      setSettings((prev) => ({ ...prev, plan: { ...prev.plan, name: p.plan || prev.plan.name, remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));
    }).catch(() => {});""",
            """apiService.getPoints().then((p) => {
      setSettings((prev) => ({ ...prev, plan: { ...prev.plan, name: p.plan || prev.plan.name, remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));
    }).catch(() => {});
    apiService.getSettings().then((st: any) => {
      if (st?.plan) setSettings((prev) => ({ ...prev, plan: { ...prev.plan, ...st.plan } }));
    }).catch(() => {});""",
        )
        print("settings points+resets")

    if "settings.plan.resetsOn ||" not in t and "{settings.plan.resetsOn}" in t:
        t = t.replace(
            "{settings.plan.resetsOn}",
            "{settings.plan.resetsOn || (() => { const d = new Date(); const n = new Date(d.getFullYear(), d.getMonth() + 1, 1); return n.toISOString().slice(0, 10); })()}",
        )
        print("settings resetsOn display fallback")
    sv.write_text(t)

print("patch_support_replace_plan done")
