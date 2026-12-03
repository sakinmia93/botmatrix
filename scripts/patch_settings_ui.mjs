#!/usr/bin/env node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const b64path = path.join(__dirname, 'pui.b64');
if (!fs.existsSync(b64path)) {
  console.warn('patch_settings_ui: pui.b64 missing');
  process.exit(0);
}
const code = Buffer.from(fs.readFileSync(b64path, 'utf8').replace(/\s+/g, ''), 'base64').toString('utf8');
const tmp = path.join(__dirname, '_pui_run.mjs');
fs.writeFileSync(tmp, code);
const r = spawnSync(process.execPath, [tmp], { stdio: 'inherit' });
try { fs.unlinkSync(tmp); } catch (e) {}
process.exit(r.status || 0);
