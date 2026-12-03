#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const d = path.dirname(fileURLToPath(import.meta.url));
const pub = path.join(d, '../public');
fs.mkdirSync(pub, { recursive: true });
for (const label of ['on', 'off']) {
  let b64 = '';
  for (const suf of ['aa', 'ab', 'ac', 'ad']) {
    for (const half of [0, 1]) {
      const p = path.join(d, 's_' + label + '_' + suf + '_' + half + '.b64');
      if (fs.existsSync(p)) b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
    }
  }
  if (!b64) {
    console.warn('missing knob parts for', label);
    continue;
  }
  const out = path.join(pub, 'bm-knob-' + label + '.svg');
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  console.log('wrote', out, fs.statSync(out).size);
}
