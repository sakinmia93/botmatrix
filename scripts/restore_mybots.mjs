#!/usr/bin/env node
/** Restore original MyBotsView.tsx design from known-good commit (not the simplified stub). */
import fs from 'fs';
import path from 'path';
import https from 'https';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const out = path.join(__dirname, '../src/components/MyBotsView.tsx');
const url =
  'https://raw.githubusercontent.com/sakinmia93/botmatrix/8c289deb6228817bb0c28e764459976d945d294a/src/components/MyBotsView.tsx';

function get(u) {
  return new Promise((resolve, reject) => {
    https
      .get(u, (res) => {
        if (res.statusCode && res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
          get(res.headers.location).then(resolve, reject);
          return;
        }
        if (res.statusCode !== 200) {
          reject(new Error('HTTP ' + res.statusCode));
          return;
        }
        const chunks = [];
        res.on('data', (c) => chunks.push(c));
        res.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
      })
      .on('error', reject);
  });
}

const src = await get(url);
if (!src || src.length < 10000 || !src.includes('export const MyBotsView')) {
  console.error('restore_mybots: bad download, len=', src && src.length);
  process.exit(1);
}
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, src);
console.log('restore_mybots: restored MyBotsView.tsx', src.length, 'bytes');
