#!/usr/bin/env node
/** Patch SettingsView: Gmail row layout + plan resetsOn merge */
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

const oldGmail = `                  <div className="p-3.5 rounded-2xl bg-slate-100/90 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 text-slate-900 dark:text-white text-xs font-mono flex items-center justify-between">
                    <span className="font-semibold truncate min-w-0">
                      {showEmail ? settings.email : (() => { const [a, d] = String(settings.email || '').split('@'); return \`${(a || '').slice(0, 1)}${'•'.repeat(Math.max(3, (a || '').length - 1))}@${d || ''}\`; })()}
                    </span>
                    <button type="button" onClick={() => setShowEmail((v) => !v)} title={showEmail ? 'Hide email' : 'Show email'} className="ml-2 p-1 text-slate-500 hover:text-slate-800 dark:hover:text-white cursor-pointer shrink-0">
                      {showEmail ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                    </button>
                    <button type="button" onClick={() => { try { navigator.clipboard.writeText(settings.email || ''); } catch {} onShowToast?.('Email copied'); }} title="Copy email" className="mr-2 p-1 text-slate-500 hover:text-slate-800 dark:hover:text-white cursor-pointer shrink-0">
                      <Copy className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-[10px] shrink-0 px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 font-sans font-bold">
                      Verified
                    </span>
                  </div>`;

const newGmail = `                  <div className="flex items-center gap-1.5 sm:gap-2 w-full min-w-0 max-w-full">
                    <div className="flex-1 min-w-0 p-3 rounded-2xl bg-slate-100/90 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 flex items-center gap-2 overflow-hidden">
                      <span className="font-mono text-xs font-semibold truncate select-all text-slate-900 dark:text-slate-100 min-w-0 flex-1">
                        {showEmail
                          ? (settings.email || '')
                          : (() => {
                              const [a, d] = String(settings.email || '').split('@');
                              return \`${(a || '').slice(0, 1)}${'•'.repeat(Math.max(3, (a || '').length - 1))}@${d || ''}\`;
                            })()}
                      </span>
                      <span className="text-[10px] shrink-0 px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 font-sans font-bold">
                        Verified
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => setShowEmail((v) => !v)}
                      title={showEmail ? 'Hide email' : 'Show email'}
                      className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0"
                    >
                      {showEmail ? (
                        <EyeOff className="w-4 h-4 text-slate-600 dark:text-slate-400" />
                      ) : (
                        <Eye className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        try {
                          navigator.clipboard.writeText(settings.email || '');
                        } catch {}
                        onShowToast?.('Email copied');
                      }}
                      title="Copy email"
                      className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                  </div>`;

if (t.includes(oldGmail)) {
  t = t.replace(oldGmail, newGmail);
  console.log('patch_settings_ui: gmail layout fixed');
} else if (t.includes('API Key') && t.includes('showEmail')) {
  console.log('patch_settings_ui: gmail pattern skipped (already different)');
} else {
  console.warn('patch_settings_ui: gmail pattern not found');
}

const oldMerge = 'remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));';
if (t.includes(oldMerge) && !t.includes('resetsOn: (p as any).resetsOn')) {
  t = t.replace(
    oldMerge,
    "remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0, resetsOn: (p as any).resetsOn || prev.plan.resetsOn || '' } }));",
  );
  console.log('patch_settings_ui: plan resetsOn merge fixed');
}

fs.writeFileSync(file, t);
console.log('patch_settings_ui: done');
