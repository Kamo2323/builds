// What the puddles see: the crowns and the sea above the player, drawn by a wide camera that looks straight up.
// Beyond the edge of the picture the same crowns are read again backwards, a stretched edge would draw stripes. Two pictures take turns. A new one is drawn when the player has moved a few metres, and the old one fades into it.
import * as THREE from 'three/webgpu';
import { Fn, If, vec3, int, ivec2, textureLoad, uniform, mix, max } from 'three/tsl';
import { U } from './env.js';
import { extra } from './ambient.js';
import { L } from './level.js'; import { view } from './many.js'; import { share } from './lean.js';
const FOV = 142, TAN = Math.tan(FOV * Math.PI / 360), LEV = 0, ROOF = 11, STEP = [5, 5, 5, 5, 6, 7, 8, 8]; // ROOF: metres from the camera to the crowns, keeps the picture in place while the player walks
let SIZE = 1536; const shot = n => { const rt = new THREE.RenderTarget(SIZE, SIZE, { type: THREE.HalfFloatType, depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); // nearest: read without a sampler, the ground shader has none left
  rt.texture.name = 'above_' + n; return { rt, at: uniform(new THREE.Vector3(0, -999, 0)), n: uniform(SIZE) }; }; // n: how many pixels of its edge are in use
const EDGE = [1, 1, .9, .75, .7, .6, .5, .5];
export class Above {
  constructor(G) {
    SIZE = [1536, 1152, 896][L.mem] ?? 1536; this.G = G; this.a = shot('a'); this.b = shot('b'); this.k = uniform(1); this.cur = 1; this.n = 0; this.live = false; this.more = []; this.on = uniform(0); this.cam = new THREE.PerspectiveCamera(FOV, 1, .3, 700); this.cam.up.set(0, 0, -1); this.cam.layers.enable(4); share([this.k, this.on, this.a.at, this.b.at, this.a.n, this.b.n]);
    const one = (s, P, d) => {
      const n = s.n, top = s.at.y.add(ROOF).sub(P.y).max(1), q = P.xz.add(d.xz.mul(top.div(d.y.max(.02)))).sub(s.at.xz).div(ROOF * TAN).toVar(), l = max(q.x.abs(), q.y.abs()).max(.0001), far = l.sub(.94).max(0), e = q.mul(l.min(.94).sub(far.mul(-1.2).exp().oneMinus().mul(.55)).div(l)), t = e.mul(vec3(-1, 1, 0).xy).mul(.5).add(.5).mul(n).sub(.5).toVar(), c = ivec2(t.floor()).toVar(), f = t.fract().toVar();
      const g = (x, y) => textureLoad(s.rt.texture, c.add(ivec2(x, y)).clamp(ivec2(0), ivec2(int(n).sub(1))), int(LEV)).rgb; return mix(mix(g(0, 0), g(1, 0), f.x), mix(g(0, 1), g(1, 1), f.x), f.y);
    };
    // P: where the light is reflected, d: the reflected direction
    extra.above = Fn(([P, d]) => { const c = vec3(0).toVar(); If(this.k.lessThan(1), () => { c.addAssign(one(this.a, P, d).mul(this.k.oneMinus())); }); If(this.k.greaterThan(0), () => { c.addAssign(one(this.b, P, d).mul(this.k)); }); return mix(U.ambTop.mul(.35), c.min(8).mul(1.35).add(U.fogCol.mul(.04)), this.on); });
  }
  go() { this.live = true; this.on.value = 1; } // recordings start with everything
  // Its shaders come after the title is on the screen, two things per picture, so nobody waits for them. Until then puddles show the light from above without the crowns.
  build(cam) {
    const { G } = this; if (!this.todo) { const no = new Set(this.off()), l = this.todo = []; const walk = o => { if (no.has(o)) return; if ((o.isMesh || o.isPoints || o.isSprite) && o.layers.test(this.cam.layers) && ![o.material].flat().every(m => m.transparent)) l.push(o); o.children.forEach(walk); }; walk(G.s); l.push(...this.more); } if (this.live && (!this.todo.length || this.k.value !== this.cur) || G.play && (G.first.length || G.wait.size > 2)) return; // one new thing at a time during play
    if (!this.todo.length) { if (!G.wait.size) { this.live = true; this.n = 9; this.draw(this.b, cam, ...this.over(cam)); this.cur = this.k.value = 1; } return; }
    const now = this.todo.splice(0, G.play ? 1 : 2), was = []; G.s.traverse(o => { if (o.isMesh || o.isPoints || o.isSprite) { was.push([o, o.visible, o.frustumCulled]); o.visible = false; } }); this.now = new Set(); for (const o of now) { o.visible = true; o.frustumCulled = false; for (let p = o.parent; p; p = p.parent) { this.now.add(p); was.push([p, p.visible, p.frustumCulled]); p.visible = true; } }
    this.draw(this.live && this.cur ? this.a : this.b, cam, ...this.over(cam)); for (const [o, v, f] of was.reverse()) { o.visible = v; o.frustumCulled = f; } this.now = null;
  }
  add(l) { if (l.length) (this.todo || this.more).push(...l.filter(o => o.layers.test(this.cam.layers) && ![o.material].flat().every(m => m.transparent))); }
  over(cam) { const e = cam.matrixWorld.elements; return [e[12], e[13] + .5, e[14]]; }
  off() { const { G } = this; return [G.cam, G.terrain, G.turf, G.drops?.o, ...(G.mobs?.l || []).map(m => m.o)].filter(o => o); }
  update(cam, dt) {
    if (!this.live) return; this.on.value = Math.min(1, this.on.value + dt / .7);
    const e = cam.matrixWorld.elements, x = e[12], y = e[13], z = e[14], p = (this.cur ? this.b : this.a).at.value, d = Math.hypot(x - p.x, z - p.z); this.n++;
    this.k.value += Math.max(-dt / .7, Math.min(dt / .7, this.cur - this.k.value));
    const early = this.n === 2 || this.n === 8, jump = early || d > 25; if (!jump && (this.k.value !== this.cur || d < (STEP[L.card] ?? 8) && Math.abs(y - p.y) < 6)) return; // the first pictures come before the shadows are ready
    if (!jump) { const { sh } = this.G; if (sh.all !== 2) { sh.all = 1; return; } sh.all = 0; } // first the shadows outside the view, then this picture
    this.cur = 1 - this.cur; this.draw(this.cur ? this.b : this.a, cam, x, y + .5, z); if (jump) this.k.value = this.cur;
  }
  draw(to, cam, x, y, z) {
    const { G, cam: c } = this, r = G.r; if (!r) return; to.at.value.set(x, y, z); const n = to.n.value = Math.round(SIZE * (EDGE[L.card] ?? .5)); to.rt.viewport.set(0, 0, n, n); c.position.set(x, y, z); c.lookAt(x, y + 1, z); c.updateMatrixWorld(); if (c.coordinateSystem !== cam.coordinateSystem) { c.coordinateSystem = cam.coordinateSystem; c.updateProjectionMatrix(); }
    view.set(c, false); G.flora?.cull(c); for (const m of G.many) m.cull();
    const off = this.off().filter(o => o.visible && !this.now?.has(o)), near = G.sh.rings[0].s, was = near.autoUpdate; for (const o of off) o.visible = false; near.autoUpdate = false; const T0 = r.transparent; r.transparent = false;
    const st = THREE.RendererUtils.resetRendererState(r, {}); r.setRenderTarget(to.rt); r.setClearColor(0x000000, 0); r.render(G.s, c); r.setRenderTarget(null); THREE.RendererUtils.restoreRendererState(r, st);
    r.transparent = T0; near.autoUpdate = was; for (const o of off) o.visible = true;
  }
}
