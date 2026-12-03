#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
const d = path.dirname(fileURLToPath(import.meta.url));
let s = '';
for (let i = 0; i < 30; i++) {
  const p = path.join(d, 're' + i + '.txt');
  if (!fs.existsSync(p)) break;
  s += fs.readFileSync(p, 'utf8');
}
if (!s) {
  console.warn('restore_ut: no re*.txt');
  process.exit(0);
}
const embed = path.join(d, '_restore_ut_embed.mjs');
fs.writeFileSync(embed, s);
const r = spawnSync(process.execPath, [embed], { stdio: 'inherit', cwd: path.join(d, '..') });
process.exit(r.status || 0);
