// Shallow water in one basin. Second order finite volumes with hydrostatic reconstruction (Audusse and others 2004): still water stays exactly still
// over any ground, dry cells never go negative, steep fronts stay steep. Bodies press on the water, so wakes come out by themselves.
struct Body { a: vec4f, b: vec4f, c: vec4f };      // a: x z cos sin, b: half length, half width, press (metres of water), drag 0..1, c: speed x, speed z
struct U {
  nx: u32, nz: u32, cell: f32, dt: f32,
  x0: f32, z0: f32, base: f32, time: f32,
  gate: vec4f,                                     // flow per metre of width, jet speed, water height at the mouth, silt of the inflow
  gdir: vec2f, bodies: u32, frameDt: f32,
  look: vec4f,                                     // foam life in seconds, silt life, drying speed (metres a second), foam gain
  body: array<Body, 4>,
};
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> G: array<vec2f>;            // ground height, kind: 0 open, 1 solid, 2 open and at the gate
@group(0) @binding(2) var<storage, read> A: array<vec4f>;            // water level, flow x, flow z (depth times speed)
@group(0) @binding(3) var<storage, read_write> B: array<vec4f>;
const g9 = 9.81; const EPS = 1e-4; const DRY = 2e-3;
struct C { eta: f32, h: f32, v: vec2f, z: f32, kind: f32 };
fn cell(i: i32, j: i32) -> C {
  if (i < 0 || j < 0 || i >= i32(u.nx) || j >= i32(u.nz)) { return C(0., 0., vec2f(0), 0., 1.); }
  let k = u32(j) * u.nx + u32(i); let q = G[k]; let s = A[k]; let h = max(s.x - q.x, 0.0);
  let v = select(vec2f(0), s.yz * (2.0 * h / (h * h + max(h * h, 4e-6))), h > EPS); return C(max(s.x, q.x), h, v, q.x, q.y);
}
fn mm(a: f32, b: f32) -> f32 { return select(0.0, select(max(a, b), min(a, b), a > 0.0), a * b > 0.0); }
fn mm3(a: f32, b: f32, c: f32) -> f32 { return mm(mm(1.3 * (b - a), 1.3 * (c - b)), .5 * (c - a)); }
struct F { eta: f32, h: f32, v: vec2f, z: f32 };
// value of cell c at its side towards +axis (s = 1) or -axis (s = -1); a and b are the cells before and after it on that axis
fn side(a: C, c: C, b: C, s: f32) -> F {
  if (a.kind == 1. || b.kind == 1. || a.h < DRY || b.h < DRY || c.h < DRY) { return F(c.eta, c.h, c.v, c.z); }
  let h = c.h + .5 * s * mm3(a.h, c.h, b.h); let e = c.eta + .5 * s * mm3(a.eta, c.eta, b.eta);
  return F(e, h, vec2f(c.v.x + .5 * s * mm3(a.v.x, c.v.x, b.v.x), c.v.y + .5 * s * mm3(a.v.y, c.v.y, b.v.y)), e - h);
}
// flow through a side, x is across the side. HLL with a contact wave for the sideways speed
fn flow(hl: f32, vl: vec2f, hr: f32, vr: vec2f) -> vec3f {
  if (hl < EPS && hr < EPS) { return vec3f(0); }
  let cl = sqrt(g9 * hl); let cr = sqrt(g9 * hr); var sl = min(vl.x - cl, vr.x - cr); var sr = max(vl.x + cl, vr.x + cr);
  if (hl < EPS) { sl = vr.x - 2. * cr; } if (hr < EPS) { sr = vl.x + 2. * cl; }
  let fl = vec2f(hl * vl.x, hl * vl.x * vl.x + .5 * g9 * hl * hl); let fr = vec2f(hr * vr.x, hr * vr.x * vr.x + .5 * g9 * hr * hr);
  var f = fl; if (sl < 0. && sr > 0.) { f = (sr * fl - sl * fr + sl * sr * vec2f(hr - hl, hr * vr.x - hl * vl.x)) / (sr - sl); } else if (sr <= 0.) { f = fr; }
  return vec3f(f, f.x * select(vr.y, vl.y, f.x > 0.));
}
// flow through the side between left cell face l and right cell face r, seen from the left (w = l) or the right (w = r) cell, with the ground correction
fn faceL(l: F, r: F) -> vec3f { let z = max(l.z, r.z); let hl = max(0., l.eta - z); let hr = max(0., r.eta - z); var f = flow(hl, l.v, hr, r.v); f.y += .5 * g9 * (l.h * l.h - hl * hl); return f; }
fn faceR(l: F, r: F) -> vec3f { let z = max(l.z, r.z); let hl = max(0., l.eta - z); let hr = max(0., r.eta - z); var f = flow(hl, l.v, hr, r.v); f.y += .5 * g9 * (r.h * r.h - hr * hr); return f; }
fn wall(c: F) -> vec3f { return vec3f(0., .5 * g9 * c.h * c.h + max(0., 0.) , 0.); }
fn wallAt(c: F, s: f32) -> vec3f { let f = flow(select(c.h, c.h, true), vec2f(c.v.x * s, c.v.y), c.h, vec2f(-c.v.x * s, c.v.y)); return vec3f(0., f.y, 0.); }
fn gateAt(c: F) -> vec3f { let hi = u.gate.x / max(u.gate.y, .1); return vec3f(u.gate.x, u.gate.x * u.gate.y + .5 * g9 * hi * hi, 0.); }
fn sw(f: F) -> F { return F(f.eta, f.h, f.v.yx, f.z); }
fn press(p: vec2f) -> f32 { var s = 0.; for (var k = 0u; k < u.bodies; k++) { let b = u.body[k]; let d = p - b.a.xy; let l = vec2f(dot(d, b.a.zw), dot(d, vec2f(-b.a.w, b.a.z))); let e = abs(l) / b.b.xy; s += b.b.z * (1. - smoothstep(.55, 1.15, e.x)) * (1. - smoothstep(.55, 1.15, e.y)); } return s; }
@compute @workgroup_size(8, 8) fn advance(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= u.nx || id.y >= u.nz) { return; }
  let i = i32(id.x); let j = i32(id.y); let k = id.y * u.nx + id.x; let c = cell(i, j); let G0 = G[k];
  if (c.kind == 1.) { B[k] = vec4f(G0.x, 0., 0., 0.); return; }
  let xm = cell(i - 1, j); let xp = cell(i + 1, j); let zm = cell(i, j - 1); let zp = cell(i, j + 1);
  let cr = side(xm, c, xp, 1.); let cl = side(xm, c, xp, -1.); let cb = side(zm, c, zp, 1.); let ct = side(zm, c, zp, -1.);
  var fr: vec3f; var fl: vec3f; var fb: vec3f; var ft: vec3f;                 // each as (mass, across, along)
  if (xp.kind == 1.) { if (c.kind == 2. && u.gdir.x < -.5) { let q = gateAt(cr); fr = vec3f(-q.x, q.y, 0.); } else { fr = wallAt(cr, 1.); } } else { fr = faceL(cr, side(c, xp, cell(i + 2, j), -1.)); }
  if (xm.kind == 1.) { if (c.kind == 2. && u.gdir.x > .5) { fl = gateAt(cl); } else { fl = wallAt(cl, -1.); } } else { fl = faceR(side(cell(i - 2, j), xm, c, 1.), cl); }
  if (zp.kind == 1.) { if (c.kind == 2. && u.gdir.y < -.5) { let q = gateAt(cb); fb = vec3f(-q.x, q.y, 0.); } else { fb = wallAt(sw(cb), 1.); } } else { fb = faceL(sw(cb), sw(side(c, zp, cell(i, j + 2), -1.))); }
  if (zm.kind == 1.) { if (c.kind == 2. && u.gdir.y > .5) { ft = gateAt(ct); } else { ft = wallAt(sw(ct), -1.); } } else { ft = faceR(sw(side(cell(i, j - 2), zm, c, 1.)), sw(ct)); }
  let r = u.dt / u.cell; var h = c.h; var q = c.v * c.h;
  h -= r * (fr.x - fl.x + fb.x - ft.x);
  q.x -= r * (fr.y - fl.y + fb.z - ft.z + .5 * g9 * (cl.h + cr.h) * (cr.z - cl.z));
  q.y -= r * (fr.z - fl.z + fb.y - ft.y + .5 * g9 * (ct.h + cb.h) * (cb.z - ct.z));
  h = max(h, 0.);
  if (u.bodies > 0u && h > EPS) {
    let p = vec2f(u.x0, u.z0) + (vec2f(id.xy) + .5) * u.cell; let e = u.cell;
    let P0 = press(p); if (P0 > 0. || press(p + vec2f(e, 0.)) + press(p - vec2f(e, 0.)) + press(p + vec2f(0., e)) + press(p - vec2f(0., e)) > 0.) {
      q -= u.dt * g9 * h * vec2f(min(press(p + vec2f(e, 0.)), h * 1.5) - min(press(p - vec2f(e, 0.)), h * 1.5), min(press(p + vec2f(0., e)), h * 1.5) - min(press(p - vec2f(0., e)), h * 1.5)) / (2. * e);
      for (var m = 0u; m < u.bodies; m++) { let b = u.body[m]; let d = p - b.a.xy; let l = abs(vec2f(dot(d, b.a.zw), dot(d, vec2f(-b.a.w, b.a.z)))) / b.b.xy; if (all(l < vec2f(1.))) { q = mix(q, b.c.xy * h, 1. - exp(-u.dt * 12. * b.b.w)); } }
    }
  }
  if (h > EPS) { let s = length(q) / h; q /= 1. + u.dt * g9 * .0004 * s / pow(max(h, .01), 1.3333); let m = length(q) / h; if (m > 9.) { q *= 9. / m; } } else { q = vec2f(0); }
  B[k] = vec4f(G0.x + h, q, 0.);
}
