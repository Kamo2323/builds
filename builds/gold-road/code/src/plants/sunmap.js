// The plants' own sun map, in colour. Every leaf multiplies the light it lets through into picture A.
// Picture B holds the plant surface nearest to the sun (red) and farthest from it (green, negative), in metres from the middle of the map.
// sunTint(worldPosition) gives 1 in front of the first leaf and fades to the full product behind the last one. A deck below stays grey, because its own shadow map does that.
import * as THREE from 'three/webgpu';
import { Fn, vec2, vec3, vec4, float, uniform, texture, dot, max, min, clamp, mix, pow, log2, fract, sin, cos, screenCoordinate, smoothstep, select, If, mrt } from 'three/tsl';
export class SunMap {
  constructor(sunDir, { size = 2048, span = 44, deep = 60 } = {}) {
    this.D = sunDir.clone().normalize(); this.R = new THREE.Vector3(0, 1, 0).cross(this.D).normalize(); this.U = this.D.clone().cross(this.R).normalize(); this.size = size; this.span = span; this.deep = deep;
    this.cam = new THREE.OrthographicCamera(-span / 2, span / 2, span / 2, -span / 2, 0, deep * 2); this.cam.matrixAutoUpdate = false; this.mid = uniform(new THREE.Vector3()); this.half = uniform(span / 2); this.on = uniform(1);
    const t = this.rt = new THREE.RenderTarget(size, size, { count: 2, depthBuffer: false, generateMipmaps: false }); t.name = 'plant sun map'; const [a, b] = t.textures; a.name = 'tint'; a.type = THREE.UnsignedByteType; a.format = THREE.RGBAFormat; a.colorSpace = THREE.NoColorSpace; a.generateMipmaps = true; a.minFilter = THREE.LinearMipmapLinearFilter; a.magFilter = THREE.LinearFilter;
    b.name = 'span'; b.type = THREE.HalfFloatType; b.format = THREE.RGFormat; b.minFilter = b.magFilter = THREE.NearestFilter; b.generateMipmaps = false; for (const x of [a, b]) x.wrapS = x.wrapT = THREE.ClampToEdgeWrapping;
    const mul = new THREE.BlendMode(THREE.CustomBlending); Object.assign(mul, { blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendEquation: THREE.AddEquation }); const big = new THREE.BlendMode(THREE.CustomBlending); Object.assign(big, { blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.MaxEquation });
    this.mrt = mrt({ tint: vec4(1), span: vec4(0) }); this.mrt.setBlendMode('tint', mul); this.mrt.setBlendMode('span', big); this.mrt.setClearColor('tint', new THREE.Color(1, 1, 1), 1); this.mrt.setClearColor('span', new THREE.Color(-999, -999, 0), 0);
    this.scene = new THREE.Scene(); this.uR = vec3(...this.R); this.uU = vec3(...this.U); this.uD = vec3(...this.D);
  }
  // What a caster writes: colour let through, and its height towards the sun
  out(tint, pos) { const z = pos.sub(this.mid).dot(this.uD); return mrt({ tint: vec4(tint, 1), span: vec4(z, z.negate(), 0, 0) }); }
  aim(p) {   // keeps the map on whole texels, so nothing crawls
    const s = this.span / this.size, u = Math.round(p.dot(this.R) / s) * s, v = Math.round(p.dot(this.U) / s) * s, d = Math.round(p.dot(this.D)); this.mid.value.set(0, 0, 0).addScaledVector(this.R, u).addScaledVector(this.U, v).addScaledVector(this.D, d);
    const m = this.cam.matrixWorld.makeBasis(this.R, this.U, this.D); m.setPosition(this.mid.value.x + this.D.x * this.deep, this.mid.value.y + this.D.y * this.deep, this.mid.value.z + this.D.z * this.deep); this.cam.matrix.copy(m); this.cam.matrixWorldInverse.copy(m).invert(); this.cam.updateProjectionMatrix();
  }
  draw(r) { const m = r.getMRT(), t = r.getRenderTarget(), a = r.autoClear; r.autoClear = true; r.setMRT(this.mrt); r.setRenderTarget(this.rt); r.render(this.scene, this.cam); r.setRenderTarget(t); r.setMRT(m); r.autoClear = a; }
  tint = Fn(([p]) => {
    const A = this.rt.textures[0], B = this.rt.textures[1], q = p.sub(this.mid).toVar(), uv = vec2(q.dot(this.uR), q.dot(this.uU).negate()).div(this.half.mul(2)).add(.5).toVar(), z = q.dot(this.uD).toVar(), o = vec3(1).toVar(), px = 1 / this.size;
    const edge = max(uv.x.sub(.5).abs(), uv.y.sub(.5).abs()).toVar();
    If(edge.lessThan(.499), () => {
      const n = fract(sin(screenCoordinate.xy.dot(vec2(12.9898, 78.233))).mul(43758.5453)).mul(6.2832).toVar(), c = cos(n).toVar(), s = sin(n).toVar();
      // how far above are the leaves that shade this spot? The sun is 0.53 degrees wide, so edges grow by 9 mm for every metre
      const near = float(-999).toVar(), far = float(999).toVar(), gap = float(0).toVar(), w = float(0).toVar();
      for (const [x, y] of [[0, 0], [2.6, .8], [-.8, 2.6], [-2.6, -.8], [.8, -2.6]]) { const e = texture(B, uv.add(vec2(c.mul(x).sub(s.mul(y)), s.mul(x).add(c.mul(y))).mul(px))).level(0).rg.toVar(), g = e.y.negate().sub(z).max(e.x.sub(z).mul(.25)), k = select(e.x.greaterThan(z.add(.03)), float(1), float(0)).toVar(); if (x === 0) { near.assign(e.x); far.assign(e.y.negate()); } gap.addAssign(g.max(0).mul(k)); w.addAssign(k); }
      If(w.greaterThan(0), () => {
        const wide = gap.div(w).mul(.0093).div(this.span / this.size).add(1).toVar(), lod = log2(wide.mul(.62)).max(0).toVar(), t = vec3(0).toVar(), rad = wide.mul(.42).mul(px);
        for (const [x, y] of [[.35, .6], [-.6, .35], [-.35, -.6], [.6, -.35]]) t.addAssign(texture(A, uv.add(vec2(c.mul(x).sub(s.mul(y)), s.mul(x).add(c.mul(y))).mul(rad))).level(lod).rgb); t.mulAssign(.25);
        const f = near.sub(z).sub(.03).div(max(near.sub(far), .06)).clamp(0, 1).toVar(), below = smoothstep(0, .35, far.sub(z)); o.assign(mix(pow(max(t, .0015), vec3(f)), t, below));
        o.assign(select(near.greaterThan(z.add(.03)).or(below.greaterThan(0)), o, mix(vec3(1), t, w.sub(1).mul(.12).max(0))));
      });
      o.assign(mix(o, vec3(1), smoothstep(.46, .499, edge)));
    });
    return mix(vec3(1), o, this.on);
  });
}
