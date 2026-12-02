#!/usr/bin/env node
/** Restore full MyBotsView.tsx before vite build. Tries network, then fails hard. */
import fs from 'fs';
import path from 'path';
import https from 'https';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');
const URLS = [
  'https://raw.githubusercontent.com/sakinmia93/botmatrix/8c289deb6228817bb0c28e764459976d945d294a/src/components/MyBotsView.tsx',
  'https://cdn.jsdelivr.net/gh/sakinmia93/botmatrix@8c289deb6228817bb0c28e764459976d945d294a/src/components/MyBotsView.tsx',
];

function get(u) {
  return new Promise((resolve, reject) => {
    const req = https.get(u, { headers: { 'User-Agent': 'botmatrix-restore' } }, (res) => {
      if (res.statusCode && res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
        get(res.headers.location).then(resolve, reject);
        return;
      }
      if (res.statusCode !== 200) {
        reject(new Error('HTTP ' + res.statusCode + ' for ' + u));
        return;
      }
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    });
    req.on('error', reject);
    req.setTimeout(60000, () => {
      req.destroy();
      reject(new Error('timeout ' + u));
    });
  });
}

let src = null;
let lastErr = null;
for (const u of URLS) {
  try {
    src = await get(u);
    if (src && src.length > 10000 && src.includes('export const MyBotsView')) break;
    lastErr = new Error('bad payload from ' + u + ' len=' + (src && src.length));
    src = null;
  } catch (e) {
    lastErr = e;
    src = null;
  }
}

if (!src) {
  console.error('restore_mybots FAILED', lastErr);
  process.exit(1);
}

fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, src);
console.log('restore_mybots: OK', src.length, 'bytes ->', out);
