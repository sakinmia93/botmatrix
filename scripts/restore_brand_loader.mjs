import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const parts = [];
for (let i = 0; i < 4; i++) {
  const p = path.join(root, 'scripts', `bl_chunk_${i}.b64`);
  if (!fs.existsSync(p)) {
    console.log('missing', p);
    process.exit(0);
  }
  parts.push(fs.readFileSync(p, 'utf8').trim());
}
const out = path.join(root, 'src', 'components', 'BotmatrixBrandLoader.tsx');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, Buffer.from(parts.join(''), 'base64'));
console.log('restored BotmatrixBrandLoader.tsx', fs.statSync(out).size);
