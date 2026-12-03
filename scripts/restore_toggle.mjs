#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const a = fs.readFileSync(path.join(__dirname, 'tc0.b64'), 'utf8').replace(/\s+/g, '');
const b = fs.readFileSync(path.join(__dirname, 'tc1.b64'), 'utf8').replace(/\s+/g, '');
const code = Buffer.from(a + b, 'base64').toString('utf8');
const out = path.join(__dirname, '../src/components/BotmatrixToggleSwitch.tsx');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, code);
console.log('wrote BotmatrixToggleSwitch.tsx', code.length);
