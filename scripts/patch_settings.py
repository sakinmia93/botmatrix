import pathlib
p = pathlib.Path("src/components/SettingsView.tsx")
if not p.exists():
    raise SystemExit(0)
t = p.read_text(encoding="utf-8")
label = "User Email (Gmail)"
i = t.find(label)
if i < 0:
    print("gmail label missing")
else:
    slice_ = t[i:i+1500]
    if "title={showEmail ? 'Hide email' : 'Show email'}" in slice_ and "p-3 rounded-2xl bg-slate-100 hover:bg-slate-200" in slice_:
        print("gmail already patched")
    else:
        start = t.find('<div className="p-3.5 rounded-2xl', i)
        v = t.find("Verified", start)
        sp = t.find("</span>", v)
        end = t.find("</div>", sp) + 6
        NEW = (
            '<div className="flex items-center gap-1.5 sm:gap-2 w-full min-w-0 max-w-full">\n'
            '                    <div className="flex-1 min-w-0 p-3 rounded-2xl bg-slate-100/90 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 flex items-center gap-2 overflow-hidden">\n'
            '                      <span className="font-mono text-xs font-semibold truncate select-all text-slate-900 dark:text-slate-100 min-w-0 flex-1">\n'
            '                        {showEmail\n'
            "                          ? (settings.email || '')\n"
            '                          : (() => {\n'
            "                              const [a, d] = String(settings.email || '').split('@');\n"
            "                              return ((a || '').slice(0, 1) + '\\u2022'.repeat(Math.max(3, (a || '').length - 1)) + '@' + (d || ''));\n"
            '                            })()}\n'
            '                      </span>\n'
            '                      <span className="text-[10px] shrink-0 px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 font-sans font-bold">\n'
            '                        Verified\n'
            '                      </span>\n'
            '                    </div>\n'
            '                    <button type="button" onClick={() => setShowEmail((v) => !v)} title={showEmail ? \'Hide email\' : \'Show email\'} className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0">\n'
            '                      {showEmail ? (<EyeOff className="w-4 h-4 text-slate-600 dark:text-slate-400" />) : (<Eye className="w-4 h-4 text-blue-600 dark:text-blue-400" />)}\n'
            '                    </button>\n'
            '                    <button type="button" onClick={() => { try { navigator.clipboard.writeText(settings.email || \'\'); } catch {} onShowToast?.(\'Email copied\'); }} title="Copy email" className="p-3 rounded-2xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 cursor-pointer transition-colors shrink-0">\n'
            '                      <Copy className="w-4 h-4" />\n'
            '                    </button>\n'
            '                  </div>'
        )
        NEW = NEW.replace("\\u2022", "\u2022")
        if start > 0 and v > 0 and end > v:
            t = t[:start] + NEW + t[end:]
            print("gmail fixed")
        else:
            print("gmail markers failed", start, v, end)

om = "remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0 } }));"
if om in t and "resetsOn: (p as any).resetsOn" not in t:
    t = t.replace(om, "remainingPoints: p.planPoints ?? p.points, extraPoints: p.extraPoints ?? 0, resetsOn: (p as any).resetsOn || prev.plan.resetsOn || '' } }));")
    print("plan merge fixed")
if "{settings.plan.resetsOn}" in t and "settings.plan.resetsOn && String(settings.plan.resetsOn)" not in t:
    t = t.replace("{settings.plan.resetsOn}", "{(settings.plan.resetsOn && String(settings.plan.resetsOn).trim()) ? settings.plan.resetsOn : '\u2014'}")
    print("plan display fixed")
p.write_text(t, encoding="utf-8")
print("done")
