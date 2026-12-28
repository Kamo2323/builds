// The picture on the thin curved screen: one white line that is engine speed on the left, the road ahead in the middle, music on the right.
import * as THREE from 'three/webgpu';
import { Fn, If, uv, vec2, vec3, vec4, float, uniform, uniformArray, texture, mix, smoothstep, clamp, abs, max, min, pow, exp, sin, cos, fract, floor, sqrt, fwidth, length, step, select } from 'three/tsl';
import { setReactive } from '../shared/material.js';
const W = 1.12, X0 = .195;                                      // metres. X0: middle of the driver's part
export async function makeScreen(base) {
  const [tex, box] = await Promise.all([new THREE.TextureLoader().loadAsync(base + 'letters.png'), fetch(base + 'letters.json').then(r => r.json())]); tex.flipY = false; tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; tex.anisotropy = 8;
  const road = new Float32Array(512); for (let i = 0; i < 512; i++) { const a = i / 512 * Math.PI * 2; road[i] = .5 + .21 * Math.sin(a * 2 + .4) + .13 * Math.sin(a * 5 + 1.1) + .07 * Math.sin(a * 11 + 2.2) + .04 * Math.sin(a * 23); }
  const roadTex = new THREE.DataTexture(road, 512, 1, THREE.RedFormat, THREE.FloatType); roadTex.wrapS = THREE.RepeatWrapping; roadTex.magFilter = roadTex.minFilter = THREE.LinearFilter; roadTex.needsUpdate = true; const bars = new Uint8Array(32 * 4), barTex = new THREE.DataTexture(bars, 32, 1); barTex.needsUpdate = true;
  const u = { rpm: uniform(1000), bright: uniform(.95), way: uniform(0), on: uniform(1), shift: uniform(0), song: uniform(1), glyph: uniformArray([0, 1, 2, 3].map(() => new THREE.Vector4()), 'vec4') }, digit = c => box[c], shown = [-1, -1, -1, -1], put = (i, c) => { if (shown[i] === c) return; shown[i] = c; const b = c === '' ? [0, 0, 0, 0] : digit(c); u.glyph.array[i].set(b[0], b[1], b[2], b[3]); };
  const ink = (at, b) => { const d = texture(tex, at).r, w = max(fwidth(d), .02), k = smoothstep(float(.5).sub(w), float(.5).add(w), d); return k; };
  // p: metres, c: middle of the line of letters, h: letter height
  const word = (p, name, x, y, h, right = 0) => { const b = box[name], q = vec2(p.x.sub(x).div(h), y.sub(p.y).div(h)), s = vec2(b[4], b[5]), t = vec2(q.x.div(s.x), q.y.div(s.y).add(.5)); const inn = step(0, t.x).mul(step(t.x, 1)).mul(step(0, t.y)).mul(step(t.y, 1)); return ink(vec2(b[0], b[1]).add(clamp(t, 0, 1).mul(vec2(b[2] - b[0], b[3] - b[1]))), b).mul(inn); };
  const glyph = (p, i, x, y, h) => { const b = u.glyph.element(i), s = b.zw.sub(b.xy).mul(vec2(2048, 512)).div(130), q = vec2(p.x.sub(x).div(h), y.sub(p.y).div(h)), t = q.div(max(s, vec2(.01))).add(.5), inn = step(0, t.x).mul(step(t.x, 1)).mul(step(0, t.y)).mul(step(t.y, 1)); return ink(b.xy.add(clamp(t, 0, 1).mul(b.zw.sub(b.xy))), b).mul(inn).mul(step(.01, s.x)); };
  const m = new THREE.MeshPhysicalNodeMaterial({ metalness: 0, roughness: .10, color: new THREE.Color(.0025, .0026, .003) }); m.ior = 1.5;
  const picture = Fn(() => {
    const p = vec2(uv(0).x.mul(W), uv(0).y.oneMinus().mul(.1505).add(.56)).toVar(), q = abs(p.x.sub(W / 2)).div(.56).toVar(), yb = float(.6015).sub(pow(q, 2.2).mul(.012)).toVar(), yt = float(.7095).sub(q.mul(q).mul(.046)).toVar(), px = max(length(vec2(fwidth(p.x), fwidth(p.y))).mul(.5), .00012).toVar(), c = vec3(0).toVar(), white = vec3(.93, .97, 1), red = vec3(1, .06, .035);
    const line = (d, w) => smoothstep(px.add(w), max(w.sub(px), 0), abs(d)).mul(min(float(1), w.mul(2.4).div(px)));
    // one line: hump of the engine speed, then the road ahead
    const hump = x => { const t = clamp(x.sub(X0).div(.150), -1, 1), k = cos(t.mul(Math.PI)).mul(.5).add(.5); return pow(k, .82); }, right = smoothstep(.40, .47, p.x), roadAt = x => texture(roadTex, vec2(x.mul(.55).add(u.way), .5)).r;
    const base = yb.add(.0135), f = x => base.add(hump(x).mul(yt.sub(yb).sub(.0265))).add(right.mul(roadAt(x).mul(.036).add(.006))), y = f(p.x).toVar(), e = .0015, sl = f(p.x.add(e)).sub(f(p.x.sub(e))).div(2 * e), d = p.y.sub(y).div(sqrt(sl.mul(sl).add(1))).toVar(), ends = smoothstep(.030, .040, p.x).mul(smoothstep(1.088, 1.078, p.x));
    const from = .058, to = .332, now = mix(float(from), float(to), clamp(u.rpm.div(9000), 0, 1)), cluster = smoothstep(.40, .36, p.x), lit = smoothstep(now.add(.0006), now.sub(.0006), p.x), hot = smoothstep(.303, .306, p.x).mul(cluster), way = right.mul(smoothstep(.800, .790, p.x));
    const dim = mix(float(.26), float(1), cluster.mul(lit).add(way.mul(.55)).min(1)); c.addAssign(mix(white, red, hot).mul(line(d, float(.00062))).mul(dim).mul(ends).mul(smoothstep(.806, .800, p.x).add(cluster).min(1)));
    c.addAssign(white.mul(exp(d.div(.0016).mul(d.div(.0016)).negate())).mul(cluster).mul(lit).mul(.16)); c.addAssign(white.mul(smoothstep(.0021, .0014, length(vec2(p.x.sub(now), p.y.sub(f(now)))))).mul(1.5));      // the running point
    const tk = p.x.sub(from).div((to - from) / 9), tn = abs(fract(tk.add(.5)).sub(.5)).mul((to - from) / 9), th = abs(fract(tk.mul(5).add(.5)).sub(.5)).mul((to - from) / 45), inside = step(from - .001, p.x).mul(step(p.x, to + .001)), up = p.y.sub(y);
    c.addAssign(mix(white, red, hot).mul(line(tn, float(.0004))).mul(smoothstep(.0028, .0032, up)).mul(smoothstep(.0088, .0084, up)).mul(inside).mul(.9)); c.addAssign(mix(white, red, hot).mul(line(th, float(.00026))).mul(smoothstep(.0028, .0032, up)).mul(smoothstep(.0056, .0052, up)).mul(inside).mul(.42));
    // speed, gear
    const cy = yb.add(.0415), h = .0345; c.addAssign(white.mul(glyph(p, 0, X0 - .0225, cy, h).add(glyph(p, 1, X0, cy, h)).add(glyph(p, 2, X0 + .0225, cy, h)).min(1))); c.addAssign(white.mul(word(p, 'kmh', X0 + .038, yb.add(.0275), .0052)).mul(.55));
    c.addAssign(mix(white, red, u.shift).mul(glyph(p, 3, .385, yb.add(.052), .024))); c.addAssign(white.mul(line(length(vec2(p.x.sub(.385), p.y.sub(yb.add(.052)))).sub(.0205), float(.00035))).mul(.35));
    // the road ahead: place, posts under the line, where we are
    c.addAssign(white.mul(word(p, 'road', .468, yt.sub(.017), .0062)).mul(.75)); const pt = abs(fract(p.x.mul(1 / .032).add(u.way.mul(56.8)).add(.5)).sub(.5)).mul(.032); c.addAssign(white.mul(line(pt, float(.00028))).mul(step(yb.add(.010), p.y)).mul(step(p.y, y)).mul(way).mul(.20)); const here = .52; c.addAssign(red.mul(smoothstep(.0030, .0022, length(vec2(p.x.sub(here), p.y.sub(f(float(here))))))).mul(1.4)); c.addAssign(red.mul(line(p.x.sub(here), float(.0003))).mul(step(yb.add(.010), p.y)).mul(step(p.y, y)).mul(.8));
    // music
    const bx = p.x.sub(.842).div(.0072), bi = floor(bx), bh = texture(barTex, vec2(bi.add(.5).div(32), .5)).r, bw = abs(fract(bx).sub(.5)), on = step(0, bi).mul(step(bi, 27.5)), by = yb.add(.0125); c.addAssign(white.mul(smoothstep(.27, .22, bw)).mul(on).mul(step(by, p.y)).mul(smoothstep(px, float(0), p.y.sub(by.add(bh.mul(.026)).add(.0008)))).mul(.62).mul(u.song)); c.addAssign(white.mul(word(p, 'song', .840, yt.sub(.0125), .0068).mul(.95).add(word(p, 'band', .840, yt.sub(.0225), .0050).mul(.5))).mul(u.song));
    return c.mul(u.on);
  })();
  m.emissiveNode = picture.mul(u.bright); m.name = 'cabin screen'; setReactive(m, .3);
  let peak = 0; const lev = new Float32Array(32);
  return { material: m, u, road: roadTex, dispose() { tex.dispose(); roadTex.dispose(); barTex.dispose(); m.dispose(); },
    // s: speed in m/s, rpm, gear (-1, 0, 1..6), way in metres driven, music: Float32Array of levels 0..1 or null
    draw(s, dt, time) { if (s.unseen) return;      // the playing car says so when nothing behind its glass is drawn
      const v = Math.min(399, Math.round(Math.abs(s.speed) * 3.6)), a = v >= 100 ? String(Math.floor(v / 100)) : '', b = v >= 10 ? String(Math.floor(v / 10) % 10) : ''; put(0, a); put(1, b); put(2, String(v % 10)); put(3, s.gear < 0 ? 'R' : s.gear === 0 ? 'N' : String(Math.min(9, s.gear)));
      u.rpm.value += (s.rpm - u.rpm.value) * Math.min(1, dt * 18); u.shift.value = s.rpm > 7900 ? 1 : 0; u.way.value = (s.way / 3300) % 1;
      for (let i = 0; i < 28; i++) { let l; if (s.music) l = s.music[i * s.music.length / 28 | 0]; else { const t = time * 2.05, k = Math.max(0, 1 - ((t * 1) % 1) * 2.2), o = Math.max(0, 1 - ((t * 2 + .5) % 1) * 3); l = (.25 + .5 * Math.exp(-i / 5) * k + .35 * Math.exp(-(((i - 17) / 7) ** 2)) * o) * (.55 + .45 * Math.sin(i * 12.9 + Math.floor(t * 4) * 7.3) ** 2) + .1 * Math.sin(i * .9 + t * 3) ** 2; } lev[i] = Math.max(l, lev[i] - dt * 3.2); bars[i * 4] = Math.min(255, lev[i] * 255); } barTex.needsUpdate = true;
    } };
}
