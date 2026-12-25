// node get-assets.mjs : gets the models, plants and pictures (102 MB) from the hosted game into public/a.
// The hosted game carries a list { name: [file, bytes, packing] }. This saves the files and writes the same list to public/files.js, where src/core/net.js looks for it.
import fs from 'node:fs'; import path from 'node:path';
const site = (process.env.OD_SITE || 'https://playoverdeep.pages.dev').replace(/\/$/, ''), out = path.join(import.meta.dirname, 'public');
const get = async u => { for (let go = 0; ; go++) try { const r = await fetch(`${site}/${u}`); if (!r.ok) throw new Error(`${u} answered ${r.status}`); return Buffer.from(await r.arrayBuffer()); } catch (e) { if (go > 3) throw e; await new Promise(q => setTimeout(q, 500 * 2 ** go)); } };

const game = (await get('')).toString().match(/a\/game-[a-z0-9]+\.js/)?.[0]; if (!game) throw new Error('found no game script on ' + site);
const js = (await get(game)).toString(), at = js.indexOf('{"assets/'), end = js.indexOf(']}', at) + 2; if (at < 0) throw new Error('found no list of files in ' + game);
const list = JSON.parse(js.slice(at, end)), todo = Object.values(list), all = todo.reduce((s, f) => s + f[1], 0); let have = 0;
for (const [f] of todo) if (!/^a\/[a-z0-9]+\.(z|avif)$/.test(f)) throw new Error('unexpected file name ' + f);
fs.mkdirSync(path.join(out, 'a'), { recursive: true });
await Promise.all(Array.from({ length: 5 }, async () => { for (let f; (f = todo.shift());) {
  const [name, size] = f, to = path.join(out, name);
  if (!fs.existsSync(to) || fs.statSync(to).size !== size) { const b = await get(name); if (b.length !== size) throw new Error(`${name} came with ${b.length} of ${size} bytes`); fs.writeFileSync(to, b); }
  have += size; process.stdout.write(`\r${Math.round(have / 1e6)} of ${Math.round(all / 1e6)} MB `);
} }));
fs.writeFileSync(path.join(out, 'files.js'), `globalThis.__FILES__ = ${JSON.stringify(list)};\n`);
console.log(`\n${Object.keys(list).length} files. Now: node serve.mjs 8137`);
