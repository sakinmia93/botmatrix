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
  // Try multiple chunk naming schemes (legacy + current)
  const candidates = [
    ['mybots.p0.b64', 'mybots.p1.b64', 'mybots.p2.b64', 'mybots.p3.b64'],
    ['MyBotsView.part0.b64', 'MyBotsView.part1.b64', 'MyBotsView.part2.b64'],
  ];
  let restored = false;
  for (const names of candidates) {
    const paths = names.map((n) => path.join(__dirname, n));
    if (!paths.every((p) => fs.existsSync(p))) continue;
    const parts = paths.map((p) => fs.readFileSync(p, 'utf8').trim()).filter(Boolean);
    if (!parts.length) continue;
    let src;
    try {
      src = zlib.gunzipSync(Buffer.from(parts.join(''), 'base64')).toString('utf8');
    } catch {
      src = Buffer.from(parts.join(''), 'base64').toString('utf8');
    }
    if (src && src.includes('export const MyBotsView')) {
      fs.mkdirSync(path.dirname(out), { recursive: true });
      fs.writeFileSync(out, src);
      console.log('restore_mybots: OK', src.length);
      restored = true;
      break;
    }
  }
  if (!restored) {
    console.warn('restore_mybots: no chunks found, keeping existing MyBotsView');
  }
} catch (e) {
  console.warn('restore_mybots: skipped', e && e.message ? e.message : e);
}
process.exit(0);
