#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
let b64 = '';
for (let i = 0; i < 10; i++) {
  const p = path.join(__dirname, 'pui_b64_' + i + '.txt');
  if (!fs.existsSync(p)) break;
  b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
}
if (!b64) {
  console.warn('patch_settings_ui: no pui_b64 parts');
  process.exit(0);
}
const code = Buffer.from(b64, 'base64').toString('utf8');
const tmp = path.join(__dirname, '_pui_run.mjs');
fs.writeFileSync(tmp, code);
const r = spawnSync(process.execPath, [tmp], { stdio: 'inherit' });
try { fs.unlinkSync(tmp); } catch (e) {}
process.exit(r.status || 0);
