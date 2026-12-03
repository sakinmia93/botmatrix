#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, 'patch_settings_ui.mjs');
const chunks = [];
for (let i = 0; i < 20; i++) {
  const p = path.join(__dirname, 'pui_parts', 'part' + i + '.txt');
  if (!fs.existsSync(p)) break;
  chunks.push(fs.readFileSync(p, 'utf8'));
}
if (!chunks.length) {
  console.warn('assemble_patch_settings: no parts');
  process.exit(0);
}
fs.writeFileSync(out, chunks.join(''));
console.log('assembled', out, 'bytes', chunks.join('').length);
const r = spawnSync(process.execPath, [out], { stdio: 'inherit' });
process.exit(r.status || 0);
