import fs from 'node:fs'; import path from 'node:path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\//, '')), '..');
const files = ['src/world.js', 'src/renderer.js', 'index.html', 'src/shaders/common.glsl', 'src/shaders/terrain.glsl', 'src/shaders/atmos.glsl', 'src/shaders/plane.glsl', 'src/shaders/scene.glsl', 'src/shaders/bake.glsl', 'src/shaders/post.glsl', 'scripts/render.mjs', 'scripts/encode.mjs', 'scripts/check_flight.mjs', 'scripts/stats.mjs'];
let total = 0;
for (const f of files) { const p = path.join(root, f); if (!fs.existsSync(p)) continue; const n = fs.readFileSync(p, 'utf8').split('\n').length; total += n; console.log(String(n).padStart(6), f); }
console.log(String(total).padStart(6), 'TOTAL');
