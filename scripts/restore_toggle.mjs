#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
let b64 = '';
for (const name of ['q0.b64', 'q1.b64', 'q2.b64', 'q3.b64']) {
  const p = path.join(__dirname, name);
  if (fs.existsSync(p)) b64 += fs.readFileSync(p, 'utf8').replace(/\s+/g, '');
}
if (!b64) {
  console.warn('restore_toggle: missing q*.b64');
  process.exit(0);
}
const code = Buffer.from(b64, 'base64').toString('utf8');
const out = path.join(__dirname, '../src/components/BotmatrixToggleSwitch.tsx');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, code);
console.log('exact BotmatrixToggleSwitch written', code.length);
