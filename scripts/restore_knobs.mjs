#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import zlib from 'zlib';
const d = path.dirname(fileURLToPath(import.meta.url));
let b64 = '';
for (let i = 0; i < 20; i++) {
  const p = path.join(d, 'kz' + i + '.b64');
  if (!fs.existsSync(p)) break;
  b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
}
if (!b64) { console.warn('no kz parts'); process.exit(0); }
const buf = zlib.inflateSync(Buffer.from(b64, 'base64'));
let o = 0;
const onLen = buf.readUInt32BE(o); o += 4;
const on = buf.subarray(o, o + onLen); o += onLen;
const offLen = buf.readUInt32BE(o); o += 4;
const off = buf.subarray(o, o + offLen);
const pub = path.join(d, '../public');
fs.mkdirSync(pub, { recursive: true });
fs.writeFileSync(path.join(pub, 'bm-knob-on.svg'), on);
fs.writeFileSync(path.join(pub, 'bm-knob-off.svg'), off);
console.log('wrote knobs', on.length, off.length);
