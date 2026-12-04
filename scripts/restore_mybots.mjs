#!/usr/bin/env node
/** Optional restore of MyBotsView.tsx. Never fails the build. */
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');

function alreadyGood() {
  try {
    const cur = fs.readFileSync(out, 'utf8');
    return cur.includes('export const MyBotsView') && cur.length > 2000;
  } catch {
    return false;
  }
}

if (alreadyGood()) {
  console.log('restore_mybots: skip (MyBotsView already present)');
  process.exit(0);
}

try {
  const parts = [];
  for (let i = 0; i < 4; i++) {
    const p = path.join(__dirname, 'mybots.p' + i + '.b64');
    if (!fs.existsSync(p)) throw new Error('missing ' + p);
    parts.push(fs.readFileSync(p, 'utf8').trim());
  }
  const src = zlib.gunzipSync(Buffer.from(parts.join(''), 'base64')).toString('utf8');
  if (!src.includes('export const MyBotsView')) throw new Error('bad payload');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, src);
  console.log('restore_mybots: OK', src.length);
} catch (e) {
  console.warn('restore_mybots: skipped', e && e.message ? e.message : e);
  process.exit(0);
}
