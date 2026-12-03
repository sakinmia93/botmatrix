#!/usr/bin/env node
/** Patch SettingsView: Gmail layout (API-key style) + plan resetsOn merge */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const file = path.join(__dirname, '../src/components/SettingsView.tsx');
if (!fs.existsSync(file)) {
  console.warn('patch_settings_ui: SettingsView.tsx missing');
  process.exit(0);
}
let t = fs.readFileSync(file, 'utf8');
let changes = 0;

// --- Gmail: find by unique markers and replace the inner div ---
const gmailLabel = 'User Email (Gmail)';
const gmailIdx = t.indexOf(gmailLabel);
if (gmailIdx === -1) {
  console.warn('patch_settings_ui: Gmail label not found');
} else if (t.includes('same interaction model as API Key') || t.includes('value+Verified inside box')) {
  console.log('patch_settings_ui: gmail already patched');
} else {
  const after = t.slice(gmailIdx);
  const divStartRel = after.indexOf('<div className="p-3.5 rounded-2xl');
  if (divStartRel === -1) {
    console.warn('patch_settings_ui: gmail box div not found');
  } else {
    const absStart = gmailIdx + divStartRel;
    const verifiedEnd = t.indexOf('Verified', absStart);
    const closeDiv = t.indexOf('</div>', verifiedEnd);
    if (verifiedEnd === -1 || closeDiv === -1) {
      console.warn('patch_settings_ui: could not locate gmail box end');
    } else {
      const absEnd = closeDiv + '</div>'.length;
      const replacement =
        '<div className="flex items-center gap-1.5 sm:gap-2 w-full min-w-0 max-w-full">\n' +
        '                    <div className="flex-1 min-w-0 p-3 rounded-2xl bg-slate-100/90 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 flex items-center gap-2 overflow-hidden">\n' +
        '                      <span className="font-mono text-xs font-semibold truncate select-all text-slate-900 dark:text-slate-100 min-w-0 flex-1">\n' +
        "                        {showEmail\n" +
        "                          ? (settings.email || '')\n" +
        '                          : (() => {\n' +
        "                              const [a, d] = String(settings.email || '').split('@');\n" +
        "                              return `${(a || '').slice(0, 1)}${'•'.repeat(Math.max(3, (a || '').length - 1))}@${d || ''}`;\n" +
        '                            })()}\n' +
        '                      </span>\n' +
        '                      <span className="text-[10px] shrink-0 px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 font-sans font-bold">\n' +
        '                        Verified\n' +
        '                      </span>\n' +
        '                    </div>\n' +
        '                    <button\n' +
        '                      type="button"\n' +
        '                      onClick={() => setShowEmail((v) => !v)}\n' +
        "                      title={showEmail ? 'Hide email' : 'Show email'}\n" +
        '                      className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0"\n' +
        '                    >\n' +
        '                      {showEmail ? (\n' +
        '                        <EyeOff className="w-4 h-4 text-slate-600 dark:text-slate-400" />\n' +
        '                      ) : (\n' +
        '                        <Eye className="w-4 h-4 text-blue-600 dark:text-blue-400" />\n' +
        '                      )}\n' +
        '                    </button>\n' +
        '                    <button\n' +
        '                      type="button"\n' +
        '                      onClick={() => {\n' +
        '                        try {\n' +
        "                          navigator.clipboard.writeText(settings.email || '');\n" +
        '                        } catch {}\n' +
        "                        onShowToast?.('Email copied');\n" +
        '                      }}\n' +
        '                      title="Copy email"\n' +
        '                      className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0"\n' +
        '                    >\n' +
        '                      <Copy className="w-4 h-4" />\n' +
        '                    </button>\n' +
        '                  </div>';
      t = t.slice(0, absStart) + replacement + t.slice(absEnd);
      changes += 1;
      console.log('patch_settings_ui: gmail layout fixed');
    }
  }
}

// --- plan resetsOn merge ---
const oldMerge = 'remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));';
if (t.includes(oldMerge) && !t.includes('resetsOn: (p as any).resetsOn')) {
  t = t.replace(
    oldMerge,
    "remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0, resetsOn: (p as any).resetsOn || prev.plan.resetsOn || '' } }));",
  );
  changes += 1;
  console.log('patch_settings_ui: plan resetsOn merge fixed');
}

// --- Resets on display fallback ---
if (t.includes('{settings.plan.resetsOn}') && !t.includes('settings.plan.resetsOn && String(settings.plan.resetsOn)')) {
  t = t.replace(
    '{settings.plan.resetsOn}',
    "{(settings.plan.resetsOn && String(settings.plan.resetsOn).trim()) ? settings.plan.resetsOn : '—'}",
  );
  changes += 1;
  console.log('patch_settings_ui: resetsOn display fallback');
}

fs.writeFileSync(file, t);
console.log('patch_settings_ui: done changes=' + changes);
