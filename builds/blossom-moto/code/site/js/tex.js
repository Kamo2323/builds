// Pictures for the graphics card. await tex('rock_face_03_c') loads assets/tex/rock_face_03_c.ktx2, compressed on the card (4 times smaller). Names ending in _c are colour, all others are data.
import * as T from 'three'
import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js'
let L = null; const all = new Map
export function tex(name,{repeat=true,aniso=8,srgb}={}) {
  if (all.has(name)) return all.get(name)
  const R = window.G?.ctx.R || window.R_; if (!L) { L = new KTX2Loader().setTranscoderPath('./vendor/jsm/libs/basis/').setWorkerLimit(3); L.detectSupport(R) }
  const p = L.loadAsync(name.includes('/') ? `./assets/${name}.ktx2` : `./assets/tex/${name}.ktx2`).then(t => { t.wrapS = t.wrapT = repeat ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.anisotropy = aniso; t.colorSpace = (srgb ?? /_c$/.test(name)) ? T.SRGBColorSpace : T.NoColorSpace; t.needsUpdate = true; return t })
  all.set(name, p); return p
}
export const texs = (...n) => Promise.all(n.map(x => tex(x)))
// geometry packed by tools/pack.py: await bin('rock/pillar_a') -> BufferGeometry (or an object of them when the file holds several)
export async function bin(path) {
  const b = await (await fetch(`./assets/${path}.bin`)).arrayBuffer(), n = new DataView(b).getUint32(0, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = 4+n+(4-n%4)%4, out = {}
  const K = {f4:Float32Array, u4:Uint32Array, u2:Uint16Array, i2:Int16Array, u1:Uint8Array, i1:Int8Array}
  for (const m of j.meshes) { const g = new T.BufferGeometry; for (const a of m.attrs) { const v = new K[a.t](b, o+a.o, a.n*a.k); if (a.name === 'index') g.setIndex(new T.BufferAttribute(v, 1)); else g.setAttribute(a.name, new T.BufferAttribute(v, a.k, a.norm)) } g.boundingSphere = new T.Sphere(new T.Vector3(...m.c), m.r); g.boundingBox = new T.Box3(new T.Vector3(...m.min), new T.Vector3(...m.max)); g.userData = m.extra || {}; out[m.name] = g }
  const k = Object.keys(out); return k.length === 1 && !j.many ? out[k[0]] : out
}
