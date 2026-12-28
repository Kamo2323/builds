// Looks around from many points with rays, once, while loading: how open each spot of the car is, how dark the road under it gets, the first light on the test street.
import { TRACE } from './trace.js'; import { AXIS } from '../light/wgsl.js';
const v = a => `vec3f(${a.map(x => x.toFixed(6)).join(', ')})`;
const CODE = /* wgsl */`${TRACE}
struct B { n: u32, rays: u32, places: u32, what: u32, far: f32, sun: f32, first: u32, pad: u32, open: vec4f, below: vec4f };
@group(0) @binding(3) var<uniform> U: B;
@group(0) @binding(4) var<storage, read> points: array<vec4f>;          // place, then direction
@group(0) @binding(5) var<storage, read_write> out_: array<vec4f>;      // light rgb and openness, then mean open direction
const L = ${v(AXIS.L)};
@compute @workgroup_size(64) fn main(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x + U.first; if (i >= U.n) { return; } let p = points[i * 2u].xyz; let n = normalize(points[i * 2u + 1u].xyz); let a = select(vec3f(0., 1., 0.), vec3f(1., 0., 0.), abs(n.y) > .9); let x = normalize(cross(a, n)); let y = cross(n, x);
  var sum = vec3f(0.); var free = 0.; var bent = vec3f(0.); let turn = fract(sin(dot(p, vec3f(12.99, 78.23, 37.72))) * 43758.5);
  for (var k = 0u; k < U.rays; k++) {
    let u = (f32(k) + .5) / f32(U.rays); let r = sqrt(u); let f = f32(k) * 2.3999632 + turn * 6.2831853; let d = normalize(x * (cos(f) * r) + y * (sin(f) * r) + n * sqrt(1. - u));
    if (!trace(p + n * .004, d, U.far, n, U.what, U.places)) { free += 1.; bent += d; sum += mix(U.below.rgb, U.open.rgb, smoothstep(-.12, .12, d.y)); continue; }
    if (U.sun > 0.) { let T = tris[H.tri]; let m = hitNormal(); let q = p + n * .004 + d * H.t + m * .01; let nl = dot(m, L); var lit = unpackC(T.f) * 8.; if (nl > 0.) { if (!trace(q, L, 80., m, U.what, U.places)) { lit += unpackC(T.c) * nl * U.sun / 3.14159265; } } sum += lit * 3.14159265; }
  }
  out_[i * 2u] = vec4f(sum, free) / f32(U.rays); out_[i * 2u + 1u] = vec4f(select(n, normalize(bent), dot(bent, bent) > 1e-6), 1.);
}`;
export class Gather {
  constructor(device) { this.d = device; }
  async build() { const m = this.d.createShaderModule({ label: 'gather', code: CODE }); this.p = await this.d.createComputePipelineAsync({ label: 'gather', layout: 'auto', compute: { module: m, entryPoint: 'main' } }); return this; }
  // points: Float32Array, 8 numbers each (place, 0, direction, 0). Gives 8 numbers each back: light rgb, openness, open direction, 1
  async run(shapes, points, { rays = 128, what = 3, far = 60, sun = 0, open = [2, 2.4, 3], below = [.8, .8, .75] } = {}) {
    const d = this.d, n = points.length / 8, S = GPUBufferUsage, bytes = points.byteLength, src = d.createBuffer({ size: bytes, usage: S.STORAGE | S.COPY_DST }), out = d.createBuffer({ size: bytes, usage: S.STORAGE | S.COPY_SRC }), read = d.createBuffer({ size: bytes, usage: S.MAP_READ | S.COPY_DST }); d.queue.writeBuffer(src, 0, points);
    const step = Math.max(1, Math.floor(4e6 / rays / 64)) * 64, used = [src, out, read]; for (let first = 0; first < n; first += step) {
      const data = new ArrayBuffer(64), u = new Uint32Array(data), f = new Float32Array(data); u.set([Math.min(n, first + step), rays, shapes.count, what]); f[4] = far; f[5] = sun; u[6] = first; f.set([...open, 0, ...below, 0], 8); const ub = d.createBuffer({ size: 64, usage: S.UNIFORM | S.COPY_DST }); used.push(ub); d.queue.writeBuffer(ub, 0, data);
      const e = d.createCommandEncoder(), p = e.beginComputePass(); p.setPipeline(this.p); p.setBindGroup(0, d.createBindGroup({ layout: this.p.getBindGroupLayout(0), entries: [...shapes.entries(), ...[ub, src, out].map((buffer, i) => ({ binding: 3 + i, resource: { buffer } }))] })); p.dispatchWorkgroups(Math.ceil((Math.min(n, first + step) - first) / 64)); p.end(); d.queue.submit([e.finish()]); await d.queue.onSubmittedWorkDone();
    }
    const e = d.createCommandEncoder(); e.copyBufferToBuffer(out, 0, read, 0, bytes); d.queue.submit([e.finish()]); await read.mapAsync(GPUMapMode.READ); const r = new Float32Array(read.getMappedRange()).slice(); read.unmap(); used.forEach(b => b.destroy()); return r;
  }
}
