#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');
const parts = [];
for (let i = 0; i < 4; i++) {
  parts.push(fs.readFileSync(path.join(__dirname, 'mybots.p' + i + '.b64'), 'utf8').trim());
}
const src = zlib.gunzipSync(Buffer.from(parts.join(''), 'base64')).toString('utf8');
if (!src.includes('export const MyBotsView')) throw new Error('bad payload ' + src.length);
fs.writeFileSync(out, src);
console.log('restore_mybots: OK', src.length);
