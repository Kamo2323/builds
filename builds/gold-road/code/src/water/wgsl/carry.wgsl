// What the flood carries: foam, dirt, the height it has wetted, the dust still lying on dry ground. Then the pictures that the surface, the nets and the materials read.
struct Body { a: vec4f, b: vec4f, c: vec4f };
struct U { nx: u32, nz: u32, cell: f32, dt: f32, x0: f32, z0: f32, base: f32, time: f32, gate: vec4f, gdir: vec2f, bodies: u32, frameDt: f32, look: vec4f, body: array<Body, 4> };
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> G: array<vec2f>;
@group(0) @binding(2) var<storage, read> A: array<vec4f>;
@group(0) @binding(3) var<storage, read> P: array<vec4f>;              // foam, dirt, wetted height, dust
@group(0) @binding(4) var<storage, read_write> Q: array<vec4f>;
@group(0) @binding(5) var OA: texture_storage_2d<rgba16float, write>;  // level above base, speed x, speed z, depth (negative: cells to the water)
@group(0) @binding(6) var OB: texture_storage_2d<rgba16float, write>;  // slope x, slope z, foam, dirt
@group(0) @binding(7) var OC: texture_storage_2d<rgba16float, write>;  // wetted height above base, ground above base, solid, churn
@group(0) @binding(8) var<storage, read_write> K: array<vec4f>;        // every fourth cell for the processor
@group(0) @binding(9) var<storage, read_write> E: array<vec2f>;        // drawn level and cover
fn ix(i: i32, j: i32) -> u32 { return u32(clamp(j, 0, i32(u.nz) - 1)) * u.nx + u32(clamp(i, 0, i32(u.nx) - 1)); }
fn dep(k: u32) -> f32 { return max(A[k].x - G[k].x, 0.); }
fn vel(k: u32) -> vec2f { let h = dep(k); return select(vec2f(0), A[k].yz / max(h, .004), h > .001); }
fn tr(p: vec2f) -> vec2f { let f = floor(p); let w = p - f; let i = i32(f.x); let j = i32(f.y); var s = vec2f(0); var t = 0.;
  for (var b = 0; b < 2; b++) { for (var a = 0; a < 2; a++) { let k = ix(i + a, j + b); let c = select(0., 1., G[k].y != 1. && dep(k) > .001) * mix(1. - w.x, w.x, f32(a)) * mix(1. - w.y, w.y, f32(b)); s += P[k].xy * c; t += c; } } return s / max(t, 1e-4); }
@compute @workgroup_size(8, 8) fn carry(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= u.nx || id.y >= u.nz) { return; }
  let i = i32(id.x); let j = i32(id.y); let k = ix(i, j); let h = dep(k); var o = P[k]; let dt = u.frameDt;
  if (G[k].y == 1.) { Q[k] = vec4f(0., 0., max(o.z - u.look.z * dt, -50.), 0.); return; }
  if (h < .001) { Q[k] = vec4f(o.x * exp(-dt * .6), o.y, max(o.z - u.look.z * dt, -50.), o.w); return; }
  let v = vel(k); let t = tr(vec2f(f32(i), f32(j)) - v * dt / u.cell);
  let vr = vel(ix(i + 1, j)); let vl = vel(ix(i - 1, j)); let vb = vel(ix(i, j + 1)); let vt = vel(ix(i, j - 1));
  let div = (vr.x - vl.x + vb.y - vt.y) / (2. * u.cell); let curl = (vb.x - vt.x - vr.y + vl.y) / (2. * u.cell);
  let e = A[k].x; let gx = max(abs(max(A[ix(i + 1, j)].x, G[k].x) - e), abs(max(A[ix(i - 1, j)].x, G[k].x) - e)); let gz = max(abs(max(A[ix(i, j + 1)].x, G[k].x) - e), abs(max(A[ix(i, j - 1)].x, G[k].x) - e));
  let steep = min(max(gx, gz) / u.cell, 2.); let sp = length(v); let thin = 1. - smoothstep(.02, .10, h);
  let make = u.look.w * (max(-div - .9, 0.) * .9 + max(steep - .28, 0.) * 2.6 * smoothstep(.25, 1.2, sp) + abs(curl) * .04 * smoothstep(.6, 2.5, sp) + thin * smoothstep(1., 3., sp) * 1.3);
  o.x = min(t.x * exp(-dt / u.look.x) + make * dt, 1.25);
  let pick = o.w * (1. - exp(-dt * 6. * smoothstep(.1, .8, sp)));
  o.y = min(t.y * exp(-dt / u.look.y) + pick * min(.12 / max(h, .06), 1.5), 1.5); if (G[k].y == 2. && u.gate.x > .01) { o.y = max(o.y, u.gate.w); o.x = max(o.x, .55); }
  o.w -= pick; o.z = max(e, o.z - u.look.z * dt); Q[k] = o;
}
@compute @workgroup_size(8, 8) fn spread(@builtin(global_invocation_id) id: vec3u) {      // draw the level a few cells into dry ground, so the real kerb cuts the edge
  if (id.x >= u.nx || id.y >= u.nz) { return; }
  let i = i32(id.x); let j = i32(id.y); let k = ix(i, j); let h = dep(k); if (h > .002 && G[k].y != 1.) { E[k] = vec2f(A[k].x, h); return; }
  var s = 0.; var w = 0.; var near = 9.;
  for (var b = -4; b <= 4; b++) { for (var a = -4; a <= 4; a++) { let m = ix(i + a, j + b); let d = length(vec2f(f32(a), f32(b))); if (G[m].y != 1. && dep(m) > .002 && d < 4.6) { let c = 1. / (d * d * d); s += A[m].x * c; w += c; near = min(near, d); } } }
  if (w == 0.) { E[k] = vec2f(select(u.base, G[k].x - .02, G[k].y != 1.), -9.); return; }
  var e = s / w; if (G[k].y != 1. && G[k].x < e) { e = G[k].x - .004; } E[k] = vec2f(e, -near);
}
@compute @workgroup_size(8, 8) fn show(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= u.nx || id.y >= u.nz) { return; }
  let i = i32(id.x); let j = i32(id.y); let k = ix(i, j); let e = E[k]; let v = vel(k); let sx = (E[ix(i + 1, j)].x - E[ix(i - 1, j)].x) / (2. * u.cell); let sz = (E[ix(i, j + 1)].x - E[ix(i, j - 1)].x) / (2. * u.cell);
  let q = Q[k]; let vr = vel(ix(i + 1, j)); let vl = vel(ix(i - 1, j)); let vb = vel(ix(i, j + 1)); let vt = vel(ix(i, j - 1)); let churn = length(vec4f(vr - vl, vb - vt)) / (2. * u.cell);
  textureStore(OA, id.xy, vec4f(e.x - u.base, v, e.y)); textureStore(OB, id.xy, vec4f(clamp(vec2f(sx, sz), vec2f(-3), vec2f(3)), q.xy)); textureStore(OC, id.xy, vec4f(q.z - u.base, G[k].x - u.base, select(0., 1., G[k].y == 1.), churn));
  if (id.x % 4u == 2u && id.y % 4u == 2u) { K[(id.y / 4u) * (u.nx / 4u) + id.x / 4u] = vec4f(e.x, v, max(e.y, 0.)); }
}
