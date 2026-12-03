#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const d = path.dirname(fileURLToPath(import.meta.url));
let b64 = '';
for (let i = 0; i < 20; i++) {
  const p = path.join(d, 'tf' + i + '.b64');
  if (!fs.existsSync(p)) break;
  b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
}
if (!b64) {
  console.warn('restore_ut: no tf*.b64');
  process.exit(0);
}
const code = Buffer.from(b64, 'base64').toString('utf8');
const out = path.join(d, '../src/components/BotmatrixToggleSwitch.tsx');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, code);
console.log('user toggle written', code.length, code.includes('M 41.5 3.0') ? 'FULL_BM' : 'MISSING');
