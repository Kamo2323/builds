// node tools/clip/make.mjs <out.js> [key=value]... : joins the pilot and the clip and fills in the numbers
import fs from 'node:fs'; import path from 'node:path'; const [out, ...kv] = process.argv.slice(2), here = import.meta.dirname;
const D = { ...JSON.parse(fs.readFileSync(path.join(here, 'clip.json'), 'utf8')), ...Object.fromEntries(kv.map(s => { const i = s.indexOf('='); return [s.slice(0, i), s.slice(i + 1)]; })) };
let s = fs.readFileSync(path.join(here, 'pilot.js'), 'utf8') + fs.readFileSync(path.join(here, 'clip.js'), 'utf8'); for (const k in D) s = s.replace(new RegExp('\\b' + k + '\\b', 'g'), D[k]); fs.writeFileSync(out, s);
