#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const partsDir = path.join(__dirname, 'mybots_b64');
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');
const files = fs.readdirSync(partsDir).filter(f => f.endsWith('.b64')).sort();
const b64 = files.map(f => fs.readFileSync(path.join(partsDir, f), 'utf8').replace(/\s+/g, '')).join('');
const gz = Buffer.from(b64, 'base64');
const buf = zlib.gunzipSync(gz);
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, buf);
const text = buf.toString('utf8');
if (!text.includes('export const MyBotsView') && !text.includes('export function MyBotsView')) {
  console.error('MyBotsView restore failed: no export');
  process.exit(1);
}
console.log('restored MyBotsView', buf.length, 'from', files.length, 'gzip parts');
