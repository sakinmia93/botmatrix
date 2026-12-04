#!/usr/bin/env node
/** Restore full MyBotsView.tsx from embedded base64 chunks (works offline / private repo). */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');

function fromChunks() {
  const parts = [];
  for (let i = 0; i < 8; i++) {
    const p = path.join(__dirname, `mb${i}.b64`);
    if (!fs.existsSync(p)) throw new Error('missing ' + p);
    parts.push(fs.readFileSync(p, 'utf8').trim());
  }
  return Buffer.from(parts.join(''), 'base64').toString('utf8');
}

let src;
try {
  src = fromChunks();
  if (!src || src.length < 10000 || !src.includes('export const MyBotsView')) {
    throw new Error('bad chunk payload len=' + (src && src.length));
  }
} catch (e) {
  console.error('restore_mybots FAILED', e);
  process.exit(1);
}

fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, src);
console.log('restore_mybots: OK', src.length, 'bytes ->', out);
