#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const d = path.dirname(fileURLToPath(import.meta.url));
const pub = path.join(d, '../public');
fs.mkdirSync(pub, { recursive: true });
for (const name of ['bm-knob-on', 'bm-knob-off']) {
  let b64 = '';
  for (let i = 0; i < 20; i++) {
    const p = path.join(d, name + '_' + i + '.b64');
    if (!fs.existsSync(p)) break;
    b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
  }
  if (!b64) { console.warn('missing', name); continue; }
  const out = path.join(pub, name + '.svg');
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  console.log('wrote', out, fs.statSync(out).size);
}
