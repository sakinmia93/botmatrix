#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import https from 'https';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');

const URLS = [
  // known-good full My Bots page (~57KB)
  'https://raw.githubusercontent.com/sakinmia93/botmatrix/62f8c22a8a2b1e5fef8ff45bf8e3e524c68b11c2/src/components/MyBotsView.tsx',
];

function get(url) {
  return new Promise((resolve, reject) => {
    https.get(url, { headers: { 'User-Agent': 'botmatrix-restore' } }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
        get(res.headers.location).then(resolve, reject);
        return;
      }
      if (res.statusCode !== 200) {
        reject(new Error('HTTP ' + res.statusCode + ' for ' + url));
        return;
      }
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve(Buffer.concat(chunks)));
    }).on('error', reject);
  });
}

let buf = null;
for (const url of URLS) {
  try {
    console.log('fetching MyBotsView from', url);
    buf = await get(url);
    if (buf && buf.length > 40000) break;
  } catch (e) {
    console.warn('fetch failed', e.message);
  }
}

if (!buf || buf.length < 40000) {
  console.error('MyBotsView restore failed: could not download full file');
  process.exit(1);
}

const text = buf.toString('utf8');
if (!text.includes('export const MyBotsView') && !text.includes('export function MyBotsView')) {
  console.error('MyBotsView restore failed: no export');
  process.exit(1);
}

fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, buf);
console.log('restored MyBotsView', buf.length, 'bytes');
