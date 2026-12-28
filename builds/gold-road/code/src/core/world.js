// The one physics world (Jolt 1.1.2, one thread). Metres, kilograms, seconds, y up. Runs in the browser and in Node.
import initJolt from 'jolt-physics/wasm'; import { Vector3, Quaternion } from 'three'; import { SURFACES } from './events.js';
export const H = 1 / 120, GRAVITY = 9.81;
// What a body is. THIN is solid for everyone, but the camera looks past it: rails, poles, signs, stems.
export const LAYER = { WORLD: 0, THIN: 1, CAR: 2, THING: 3, HER: 4, MAN: 5, SCRAP: 6, DOOR: 11, LEAD: 12 };      // DOOR: the open door of her car, firm for people and for the camera, not there for anything else. LEAD: unseen faces that lead a car round something (thin: 'car'), nobody else feels them
// What a question may hit.
export const ASK = { SOLID: 7, CAMERA: 8, SIGHT: 9, GROUND: 10 };
const { WORLD, THIN, CAR, THING, HER, MAN, SCRAP, DOOR, LEAD } = LAYER, PAIRS = [[CAR, WORLD], [CAR, LEAD], [CAR, THIN], [CAR, CAR], [CAR, THING], [THING, WORLD], [THING, THIN], [THING, THING], [HER, WORLD], [HER, THIN], [HER, CAR], [HER, THING], [MAN, WORLD], [MAN, THIN], [MAN, CAR], [MAN, THING], [SCRAP, WORLD], [SCRAP, THIN], [SCRAP, CAR],
  [ASK.SOLID, WORLD], [ASK.SOLID, THIN], [ASK.SOLID, CAR], [ASK.SOLID, THING], [ASK.CAMERA, WORLD], [ASK.CAMERA, CAR], [ASK.CAMERA, DOOR], [HER, DOOR], [MAN, DOOR], [ASK.SIGHT, WORLD], [ASK.GROUND, WORLD], [ASK.GROUND, THIN]], LAYERS = 13;
const BLOCK = 2500;                                                       // triangles per collision block, about 1 to 2 ms to build
export const JOLT_WASM = '/node_modules/jolt-physics/dist/jolt-physics.wasm.wasm';

export async function createWorld({ events, wasm = globalThis.window ? JOLT_WASM : undefined, maxBodies = 16384 } = {}) {
  const J = await initJolt(wasm ? { locateFile: () => wasm } : {}); return new World(J, events, maxBodies);
}

// One movable body. position and quaternion are what to draw, already between two steps.
export class Thing {
  constructor(world, body, o) {
    this.world = world; this.body = body; this.id = new world.J.BodyID(body.GetID().GetIndexAndSequenceNumber()); this.p = world.J.getPointer(body) >> 2; this.name = o.name || ''; this.surface = o.surface || 'concrete'; this.layer = o.layer; this.floats = o.floats || 0; this.cell = o.cell; this.object = o.object || null; this.onHit = o.onHit || null; this.hitEvent = o.hitEvent ?? 'thing_hit'; this.data = o.data || null;
    const c = body.GetShape().GetCenterOfMass(); this.cx = c.GetX(); this.cy = c.GetY(); this.cz = c.GetZ(); this.a = new Float64Array(7); this.b = new Float64Array(7); this.position = new Vector3(); this.quaternion = new Quaternion(); this.live = true; this.quiet = 0; this.wet = 0; this.read(); this.a.set(this.b); this.draw(1);
  }
  read() { const F = this.world.J.HEAPF32, p = this.p, b = this.b, x = F[p + 4], y = F[p + 5], z = F[p + 6], w = F[p + 7], cx = this.cx, cy = this.cy, cz = this.cz, tx = 2 * (y * cz - z * cy), ty = 2 * (z * cx - x * cz), tz = 2 * (x * cy - y * cx);
    b[0] = F[p] - (cx + w * tx + y * tz - z * ty); b[1] = F[p + 1] - (cy + w * ty + z * tx - x * tz); b[2] = F[p + 2] - (cz + w * tz + x * ty - y * tx); b[3] = x; b[4] = y; b[5] = z; b[6] = w; }
  draw(t) { const a = this.a, b = this.b, s = a[3] * b[3] + a[4] * b[4] + a[5] * b[5] + a[6] * b[6] < 0 ? -1 : 1, u = 1 - t; this.position.set(a[0] * u + b[0] * t, a[1] * u + b[1] * t, a[2] * u + b[2] * t); this.quaternion.set(a[3] * u + b[3] * t * s, a[4] * u + b[4] * t * s, a[5] * u + b[5] * t * s, a[6] * u + b[6] * t * s).normalize(); if (this.object) { this.object.position.copy(this.position); this.object.quaternion.copy(this.quaternion); } }
  get velocity() { const v = this.body.GetLinearVelocity(); return VEL.set(v.GetX(), v.GetY(), v.GetZ()); }
  // Push it. Impulse in newton seconds, at a point in the world (else through the middle).
  push(ix, iy, iz, x, y, z) { const w = this.world; w.B.ActivateBody(this.id); w.v1.Set(ix, iy, iz); if (x === undefined) this.body.AddImpulse(w.v1); else { w.r1.Set(x, y, z); this.body.AddImpulse(w.v1, w.r1); } }
  // For moving floors, gates, lifts: call every step ('step'), she and loose things ride along.
  moveTo(x, y, z, qx = 0, qy = 0, qz = 0, qw = 1) { const w = this.world; w.r1.Set(x, y, z); w.q1.Set(qx, qy, qz, qw); this.body.MoveKinematic(w.r1, w.q1, H); w.B.ActivateBody(this.id); }
  // Puts it somewhere at once, without drawing the way there.
  place(x, y, z, qx = 0, qy = 0, qz = 0, qw = 1) { const w = this.world; w.r1.Set(x, y, z); w.q1.Set(qx, qy, qz, qw); w.v1.Set(0, 0, 0); w.B.SetPositionRotationAndVelocity(this.id, w.r1, w.q1, w.v1, w.v1); w.B.ActivateBody(this.id); this.read(); this.a.set(this.b); this.draw(1); }
  remove() { this.world.removeBody(this); }
}
const VEL = new Vector3();

export class World {
  constructor(J, events, maxBodies) {
    this.J = J; this.events = events; const table = new J.ObjectLayerPairFilterTable(LAYERS), bp = new J.BroadPhaseLayerInterfaceTable(LAYERS, 2), fixed = new J.BroadPhaseLayer(0), moving = new J.BroadPhaseLayer(1);
    for (let i = 0; i < LAYERS; i++) bp.MapObjectToBroadPhaseLayer(i, i === WORLD || i === THIN || i === LEAD ? fixed : moving); for (const [a, b] of PAIRS) table.EnableCollision(a, b);
    const s = new J.JoltSettings(); s.mMaxBodies = maxBodies; s.mMaxBodyPairs = 8192; s.mMaxContactConstraints = 4096; s.mObjectLayerPairFilter = table; s.mBroadPhaseLayerInterface = bp; s.mObjectVsBroadPhaseLayerFilter = new J.ObjectVsBroadPhaseLayerFilterTable(bp, 2, table, LAYERS);
    this.I = new J.JoltInterface(s); J.destroy(s); J.destroy(fixed); J.destroy(moving);
    this.S = this.I.GetPhysicsSystem(); this.B = this.S.GetBodyInterfaceNoLock(); this.N = this.S.GetNarrowPhaseQueryNoLock(); this.K = this.S.GetBodyLockInterfaceNoLock(); this.temp = this.I.GetTempAllocator(); this.gravity = new J.Vec3(0, -GRAVITY, 0); this.S.SetGravity(this.gravity);
    this.bpf = []; this.olf = []; for (let i = 0; i < LAYERS; i++) { this.bpf.push(new J.DefaultBroadPhaseLayerFilter(this.I.GetObjectVsBroadPhaseLayerFilter(), i)); this.olf.push(new J.DefaultObjectLayerFilter(this.I.GetObjectLayerPairFilter(), i)); }
    this.anyBody = new J.BodyFilter(); this.skip = new J.IgnoreMultipleBodiesFilter(); this.skip.Reserve(4); this.anyShape = new J.ShapeFilter();
    this.v1 = new J.Vec3(0, 0, 0); this.v2 = new J.Vec3(0, 0, 0); this.r1 = new J.RVec3(0, 0, 0); this.q1 = new J.Quat(0, 0, 0, 1); this.zero = new J.RVec3(0, 0, 0); this.up = new J.Vec3(0, 1, 0); this.one = new J.Vec3(1, 1, 1);
    // One stone for each surface, so a hit can tell what it hit.
    this.materials = {}; this.byMaterial = new Map(); for (const n of SURFACES) { const m = new J.PhysicsMaterial(); m.AddRef(); this.materials[n] = m; this.byMaterial.set(J.getPointer(m), n); }
    this.slots = [null]; this.free = []; this.things = []; this.cells = new Map(); this.jobs = []; this.movers = []; this.crowd = new J.CharacterVsCharacterCollisionSimple(); this.basins = []; this.waterFn = null; this.flow = { x: 0, z: 0 };
    this.stats = { blocks: 0, triangles: 0, buildMs: 0, steps: 0 };
    this.#queries(); this.#listen();
  }
  // Numbers straight out of the memory of the engine, because its small wrapper objects would have to be made anew for every question.
  #queries() {
    const J = this.J, ptr = o => J.getPointer(o) >> 2; this.ball = new J.SphereShape(1); this.ball.AddRef(); const m = J.RMat44.prototype.sIdentity(); this.cast = new J.RShapeCast(this.ball, this.one, m, this.up); this.cp = ptr(this.cast);
    this.castSet = new J.ShapeCastSettings(); this.castHit = new J.CastShapeClosestHitCollisionCollector(); this.ch = this.castHit.mHit; this.chp = ptr(this.ch); this.castBody = this.ch.mBodyID2; this.castSub = this.ch.mSubShapeID2;
    this.rayIn = new J.RRayCast(); this.rp = ptr(this.rayIn); this.raySet = new J.RayCastSettings(); this.rayHit = new J.CastRayClosestHitCollisionCollector(); this.rh = this.rayHit.mHit; this.rayBody = this.rh.mBodyID; this.raySub = this.rh.mSubShapeID2;
    this.fitSet = new J.CollideShapeSettings(); this.fitHit = new J.CollideShapeAnyHitCollisionCollector();
    this.hit = { fraction: 1, x: 0, y: 0, z: 0, nx: 0, ny: 1, nz: 0, surface: 'concrete', thing: null };
  }
  #found(body, sub) { const h = this.hit, b = this.K.TryGetBody(body), s = this.slots[b.GetUserData()]; h.thing = s instanceof Thing ? s : null; h.surface = h.thing ? h.thing.surface : this.surfaceOf(b.GetShape().GetMaterial(sub)); return b; }
  surfaceOf(material) { return this.byMaterial.get(this.J.getPointer(material)) || 'concrete'; }
  #ignore(t) { const u = this.also; /* one more body nobody feels: her own open door for the camera (camera.js) */ if (!t && !u) return this.anyBody; this.skip.Clear(); if (t) this.skip.IgnoreBody(t.id); if (u) this.skip.IgnoreBody(u.id); return this.skip; }
  // Thin line from o along d (d carries the length). Returns the shared `hit` or null. Copy what you keep.
  ray(ox, oy, oz, dx, dy, dz, ask = ASK.SOLID, ignore = null) {
    const J = this.J, F = J.HEAPF32, p = this.rp; F[p] = ox; F[p + 1] = oy; F[p + 2] = F[p + 3] = oz; F[p + 4] = dx; F[p + 5] = dy; F[p + 6] = F[p + 7] = dz;
    this.rayHit.Reset(); this.N.CastRay(this.rayIn, this.raySet, this.rayHit, this.bpf[ask], this.olf[ask], this.#ignore(ignore), this.anyShape); if (!this.rayHit.HadHit()) return null;
    const h = this.hit, f = h.fraction = this.rh.mFraction; h.x = ox + dx * f; h.y = oy + dy * f; h.z = oz + dz * f; const b = this.#found(this.rayBody, this.raySub); this.r1.Set(h.x, h.y, h.z); const n = b.GetWorldSpaceSurfaceNormal(this.raySub, this.r1); h.nx = n.GetX(); h.ny = n.GetY(); h.nz = n.GetZ(); return h;
  }
  // Ball of radius r from o along d. hit.fraction is how far the middle of the ball gets, x y z is the point of touch.
  sweep(r, ox, oy, oz, dx, dy, dz, ask = ASK.SOLID, ignore = null) {
    const F = this.J.HEAPF32, p = this.cp; F[p + 4] = F[p + 5] = F[p + 6] = F[p + 7] = r; F[p + 20] = ox; F[p + 21] = oy; F[p + 22] = oz; F[p + 24] = dx; F[p + 25] = dy; F[p + 26] = F[p + 27] = dz; F[p + 28] = ox - r; F[p + 29] = oy - r; F[p + 30] = F[p + 31] = oz - r; F[p + 32] = ox + r; F[p + 33] = oy + r; F[p + 34] = F[p + 35] = oz + r;
    this.castHit.Reset(); this.N.CastShape(this.cast, this.castSet, this.zero, this.castHit, this.bpf[ask], this.olf[ask], this.#ignore(ignore), this.anyShape); if (!this.castHit.HadHit()) return null;
    const G = this.J.HEAPF32, c = this.chp, h = this.hit; h.fraction = this.ch.mFraction; h.x = G[c + 4]; h.y = G[c + 5]; h.z = G[c + 6]; const nx = -G[c + 8], ny = -G[c + 9], nz = -G[c + 10], l = Math.hypot(nx, ny, nz) || 1; h.nx = nx / l; h.ny = ny / l; h.nz = nz / l; this.#found(this.castBody, this.castSub); return h;
  }
  // Is there room for this shape? (shape: a Jolt shape, x y z: its middle)
  fits(shape, x, y, z, ask = ASK.SOLID, ignore = null) {
    this.r1.Set(x, y, z); const m = this.J.RMat44.prototype.sTranslation(this.r1); this.fitHit.Reset(); this.N.CollideShape(shape, this.one, m, this.fitSet, this.zero, this.fitHit, this.bpf[ask], this.olf[ask], this.#ignore(ignore), this.anyShape); return !this.fitHit.HadHit();
  }
  fitsBall(r, x, y, z, ask = ASK.SOLID, ignore = null) { return !(this.sweep(r, x, y, z, 0, 1e-4, 0, ask, ignore)); }

  // ---- shapes ----
  // { box: [sizeX, sizeY, sizeZ] } | { ball: r } | { capsule: [height, r] } | { barrel: [height, r] } | { hull: Float32Array of points } | { parts: [{ shape, at, turn }] }. Full sizes. `middle` moves the centre of mass.
  shape(o, surface = 'concrete') {
    const J = this.J, m = this.materials[surface]; let s; if (!m) throw new Error(`world: "${surface}" is not a known surface`); const v = (x, y, z) => new J.Vec3(x, y, z), junk = [];
    if (o.box) { const [x, y, z] = o.box, a = v(x / 2, y / 2, z / 2); junk.push(a); s = new J.BoxShapeSettings(a, Math.min(.05, x * .2, y * .2, z * .2), m); }
    else if (o.ball) { s = new J.SphereShapeSettings(o.ball, m); } else if (o.capsule) s = new J.CapsuleShapeSettings(o.capsule[0] / 2 - o.capsule[1], o.capsule[1], m); else if (o.barrel) s = new J.CylinderShapeSettings(o.barrel[0] / 2, o.barrel[1], Math.min(.05, o.barrel[0] * .2), m);
    else if (o.hull) { s = new J.ConvexHullShapeSettings(); s.mMaterial = m; for (let i = 0; i < o.hull.length; i += 3) { const a = v(o.hull[i], o.hull[i + 1], o.hull[i + 2]); s.mPoints.push_back(a); J.destroy(a); } }
    else if (o.parts) { s = new J.StaticCompoundShapeSettings(); for (const p of o.parts) { const a = v(...(p.at || [0, 0, 0])), q = new J.Quat(...(p.turn || [0, 0, 0, 1])), k = this.shape(p.shape, p.surface || surface); s.AddShapeShape(a, q, k, 0); k.Release(); junk.push(a, q); } }
    else throw new Error('world: unknown shape ' + JSON.stringify(o).slice(0, 80));
    if (o.middle) { const a = v(...o.middle); junk.push(a); s = new J.OffsetCenterOfMassShapeSettings(a, s); }
    const r = s.Create(); if (r.HasError()) throw new Error('world: ' + r.GetError().c_str()); const sh = r.Get(); sh.AddRef(); s.AddRef(); s.Release(); for (const j of junk) J.destroy(j); return sh;
  }
  // ---- movable bodies ----
  // addBody({ shape: { box: [.6, .6, .6] }, mass: 15, at: [x, y, z], turn: [x, y, z, w], surface: 'wood', layer: LAYER.THING, floats: 1.6, object: threeObject, kinematic: false, friction: .6, bounce: .05, onHit(hit) {}, cell: 'x3z1' })
  addBody(o) {
    const J = this.J, own = !o.jolt, sh = o.jolt || this.shape(o.shape, o.surface || 'concrete'), q = this.q1; this.r1.Set(...(o.at || [0, 0, 0])); q.Set(...(o.turn || [0, 0, 0, 1])); o.layer ??= LAYER.THING;
    const c = new J.BodyCreationSettings(sh, this.r1, q, o.kinematic ? J.EMotionType_Kinematic : J.EMotionType_Dynamic, o.layer); c.mFriction = o.friction ?? .6; c.mRestitution = o.bounce ?? .05; c.mLinearDamping = o.drag ?? .05; c.mAngularDamping = o.spinDrag ?? .1; c.mEnhancedInternalEdgeRemoval = true; if (o.fast) c.mMotionQuality = J.EMotionQuality_LinearCast; if (o.awake) c.mAllowSleeping = false;
    if (!o.kinematic) { c.mOverrideMassProperties = J.EOverrideMassProperties_CalculateInertia; c.mMassPropertiesOverride.mMass = o.mass ?? 20; }
    const body = this.B.CreateBody(c); J.destroy(c); if (own) sh.Release(); if (!body || !J.getPointer(body)) throw new Error('world: no room for another body');
    const t = new Thing(this, body, o); t.slot = this.#slot(t); body.SetUserData(t.slot); this.B.AddBody(t.id, o.asleep ? J.EActivation_DontActivate : J.EActivation_Activate); this.things.push(t); return t;
  }
  removeBody(t) { if (!t.live) return; t.live = false; this.B.RemoveBody(t.id); this.B.DestroyBody(t.id); this.J.destroy(t.id); this.#unslot(t.slot); this.things.splice(this.things.indexOf(t), 1); }
  #slot(x) { const i = this.free.pop() ?? this.slots.length; this.slots[i] = x; return i; }
  #unslot(i) { this.slots[i] = null; this.free.push(i); }

  // ---- the fixed world, by cell ----
  // pieces: [{ positions: Float32Array, index: Uint16Array | Uint32Array | null, surface: 'road' | [name per triangle], matrix: 16 numbers | null, thin: true }]
  // Built in slices of a few milliseconds, a block at a time. The promise resolves when the cell is solid. now: true builds at once (loading screen).
  loadCell(id, pieces, { now = false } = {}) {
    if (this.cells.has(id)) this.dropCell(id); const cell = { id, bodies: [], left: 0, gone: false, done: null }; this.cells.set(id, cell); const promise = new Promise(r => cell.done = r);
    // Small pieces travel together in one block, big ones are cut. Fewer bodies, fewer seams.
    for (const thin of [false, true, 'car']) { let parts = [], room = BLOCK; const flush = () => { if (parts.length) { cell.left++; this.jobs.push({ cell, thin, parts }); parts = []; room = BLOCK; } };
      for (const p of pieces) { if ((p.thin === 'car' ? 'car' : !!p.thin) !== thin) continue; const n = (p.index ? p.index.length : p.positions.length / 3) / 3; if (n > room && n <= BLOCK && room < BLOCK / 2) flush(); for (let s = 0; s < n;) { const e = Math.min(n, s + room); parts.push(p, s, e); room -= e - s; s = e; if (!room) flush(); } } flush(); }
    if (!cell.left) cell.done(true); if (now) this.#work(Infinity, cell); return promise;
  }
  dropCell(id) { const c = this.cells.get(id); if (!c) return; c.gone = true; this.cells.delete(id); if (c.left) { this.jobs = this.jobs.filter(j => j.cell !== c); c.done(false); } for (const b of c.bodies) { this.B.RemoveBody(b); this.B.DestroyBody(b); this.J.destroy(b); this.stats.blocks--; } this.stats.triangles -= c.triangles || 0; for (let i = this.things.length - 1; i >= 0; i--) if (this.things[i].cell === id) this.removeBody(this.things[i]); }
  // Every mesh below a three.js object as pieces. Surface: mesh.userData.surface, else material.userData.surface, else the name of the material if it is a known one.
  piecesFrom(object) {
    const out = []; object.updateWorldMatrix(true, true); object.traverse(m => { if (!m.isMesh || m.userData.noCollision) return; const g = m.geometry, n = m.material?.name?.toLowerCase() || ''; let a = g.attributes.position; if (a.isInterleavedBufferAttribute || a.normalized || !(a.array instanceof Float32Array) || a.itemSize !== 3) { const f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } a = { array: f }; }
      const surface = m.userData.surface || m.material?.userData?.surface || SURFACES.find(s => n.includes(s)) || 'concrete', add = matrix => out.push({ positions: a.array, index: g.index?.array || null, surface, thin: !!m.userData.thin, matrix });
      if (m.isInstancedMesh) for (let i = 0; i < m.count; i++) { const e = m.matrixWorld.clone(), k = e.clone(); m.getMatrixAt(i, k); add(e.multiply(k).elements); } else add(m.matrixWorld.elements.slice()); }); return out;
  }
  // Called once per picture. Builds waiting blocks until the time is used up.
  work(ms = 1.5) { if (this.jobs.length) this.#work(ms, null); }
  #work(ms, only) { const t0 = performance.now(); let i = 0; while (i < this.jobs.length) { if (only && this.jobs[i].cell !== only) { i++; continue; } const [j] = this.jobs.splice(i, 1); this.#block(j); if (!--j.cell.left) j.cell.done(true); if (performance.now() - t0 > ms) break; } this.stats.buildMs = performance.now() - t0; }
  #block({ cell, thin, parts }) {
    const J = this.J, W = this.weld ||= { key: new Int32Array(3 * BLOCK * 3), table: new Int32Array(16384), pos: new Float32Array(3 * BLOCK * 3), tri: new Uint32Array(BLOCK * 5) }; W.table.fill(-1); let nv = 0, nt = 0, m, src, idx, p; const mirrored = () => m && m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]) < 0;
    const list = new J.PhysicsMaterialList(), seen = new Map(), mat = name => { let i = seen.get(name); if (i === undefined) { if (!this.materials[name]) throw new Error(`world: "${name}" is not a known surface`); i = seen.size; seen.set(name, i); list.push_back(this.materials[name]); } return i; };
    // Corners that lie within 0.2 mm become one corner. Seams in the picture's points would otherwise catch wheels and boots.
    const corner = i => { let x = src[i * 3], y = src[i * 3 + 1], z = src[i * 3 + 2]; if (m) { const X = m[0] * x + m[4] * y + m[8] * z + m[12], Y = m[1] * x + m[5] * y + m[9] * z + m[13]; z = m[2] * x + m[6] * y + m[10] * z + m[14]; x = X; y = Y; } const kx = Math.round(x * 5000), ky = Math.round(y * 5000), kz = Math.round(z * 5000); let h = (Math.imul(kx, 73856093) ^ Math.imul(ky, 19349663) ^ Math.imul(kz, 83492791)) >>> 18; for (;;) { const v = W.table[h]; if (v < 0) { W.table[h] = nv; W.key[nv * 3] = kx; W.key[nv * 3 + 1] = ky; W.key[nv * 3 + 2] = kz; W.pos[nv * 3] = x; W.pos[nv * 3 + 1] = y; W.pos[nv * 3 + 2] = z; return nv++; } if (W.key[v * 3] === kx && W.key[v * 3 + 1] === ky && W.key[v * 3 + 2] === kz) return v; h = h + 1 & 16383; } };
    for (let k = 0; k < parts.length; k += 3) { p = parts[k]; m = p.matrix; src = p.positions; idx = p.index; const flip = mirrored(), many = Array.isArray(p.surface), end = parts[k + 2]; let one = many ? 0 : mat(p.surface || 'concrete'); for (let t = parts[k + 1]; t < end; t++) { const a = corner(idx ? idx[t * 3] : t * 3); let b = corner(idx ? idx[t * 3 + 1] : t * 3 + 1), c = corner(idx ? idx[t * 3 + 2] : t * 3 + 2); if (a === b || b === c || a === c) continue; if (flip) [b, c] = [c, b]; if (many) one = mat(p.surface[t]); const q = nt++ * 5; W.tri[q] = a; W.tri[q + 1] = b; W.tri[q + 2] = c; W.tri[q + 3] = one; W.tri[q + 4] = 0; } }
    if (!nt || cell.gone) { J.destroy(list); return; }
    const vl = new J.VertexList(), tl = new J.IndexedTriangleList(); vl.resize(nv); tl.resize(nt); J.HEAPF32.set(W.pos.subarray(0, nv * 3), J.getPointer(vl.at(0)) >> 2); J.HEAPU32.set(W.tri.subarray(0, nt * 5), J.getPointer(tl.at(0)) >> 2);
    const set = new J.MeshShapeSettings(vl, tl, list); set.mBuildQuality = J.MeshShapeSettings_EBuildQuality_FavorBuildSpeed; const r = set.Create(); J.destroy(vl); J.destroy(tl); J.destroy(list); if (r.HasError()) { const text = r.GetError().c_str(); J.destroy(set); throw new Error(`world: cell ${cell.id}: ${text}`); }
    this.r1.Set(0, 0, 0); this.q1.Set(0, 0, 0, 1); const c = new J.BodyCreationSettings(r.Get(), this.r1, this.q1, J.EMotionType_Static, thin === 'car' ? LEAD : thin ? THIN : WORLD); c.mFriction = thin === 'car' ? .1 : .8; const b = this.B.CreateBody(c); J.destroy(c); J.destroy(set); if (!J.getPointer(b)) throw new Error('world: no room for another body');
    b.SetUserData(0); const id = new J.BodyID(b.GetID().GetIndexAndSequenceNumber()); this.B.AddBody(id, J.EActivation_DontActivate); cell.bodies.push(id); cell.triangles = (cell.triangles || 0) + nt; this.stats.blocks++; this.stats.triangles += nt;
  }

  // ---- water ----
  // Until the water part is in: flat basins. addWater({ x0, x1, z0, z1, level, floor }). Later: setWater((x, y, z, flow) => height of the surface or -Infinity).
  addWater(b) { const w = { floor: -Infinity, fx: 0, fz: 0, ...b }; this.basins.push(w); return w; }
  setWater(fn) { this.waterFn = fn; }
  waterAt(x, y, z) { const f = this.flow; f.x = f.z = 0; if (this.waterFn) return this.waterFn(x, y, z, f); for (const b of this.basins) if (x >= b.x0 && x <= b.x1 && z >= b.z0 && z <= b.z1 && y >= b.floor - .5 && y <= b.level + 1) { f.x = b.fx; f.z = b.fz; return b.level; } return -Infinity; }

  // ---- hits between bodies ----
  #listen() {
    const J = this.J, L = new J.ContactListenerJS(), Q = this.hits = Array.from({ length: 64 }, () => ({ a: null, b: null, x: 0, y: 0, z: 0, nx: 0, ny: 0, nz: 0, speed: 0, surface: '' })); this.nHits = 0;
    const lin = (b, x, y, z, k) => { const v = b.GetLinearVelocity(), w = b.GetAngularVelocity(), p = J.getPointer(b) >> 2, F = J.HEAPF32, rx = x - F[p], ry = y - F[p + 1], rz = z - F[p + 2], a = w.GetX(), c = w.GetY(), d = w.GetZ(); k[0] = v.GetX() + c * rz - d * ry; k[1] = v.GetY() + d * rx - a * rz; k[2] = v.GetZ() + a * ry - c * rx; }, k1 = [0, 0, 0], k2 = [0, 0, 0];
    L.OnContactValidate = () => J.ValidateResult_AcceptAllContactsForThisBodyPair; L.OnContactPersisted = () => {}; L.OnContactRemoved = () => {};
    L.OnContactAdded = (p1, p2, pm) => { if (this.nHits >= 64) return; const b1 = J.wrapPointer(p1, J.Body), b2 = J.wrapPointer(p2, J.Body), t1 = this.slots[b1.GetUserData()], t2 = this.slots[b2.GetUserData()]; if (!t1 && !t2) return; const m = J.wrapPointer(pm, J.ContactManifold), n = m.mWorldSpaceNormal, nx = n.GetX(), ny = n.GetY(), nz = n.GetZ(), c = m.GetWorldSpaceContactPointOn1(0), x = c.GetX(), y = c.GetY(), z = c.GetZ();
      k1[0] = k1[1] = k1[2] = k2[0] = k2[1] = k2[2] = 0; if (!b1.IsStatic()) lin(b1, x, y, z, k1); if (!b2.IsStatic()) lin(b2, x, y, z, k2); const speed = (k1[0] - k2[0]) * nx + (k1[1] - k2[1]) * ny + (k1[2] - k2[2]) * nz; if (speed < .5) return;
      const h = Q[this.nHits++]; h.a = t1; h.b = t2; h.x = x; h.y = y; h.z = z; h.nx = nx; h.ny = ny; h.nz = nz; h.speed = speed; h.surface = t2 ? t2.surface : this.surfaceOf(b2.GetShape().GetMaterial(m.mSubShapeID2)); h.surfaceA = t1 ? t1.surface : this.surfaceOf(b1.GetShape().GetMaterial(m.mSubShapeID1)); };
    this.S.SetContactListener(L); this.listener = L;
  }
  #tell() {
    for (let i = 0; i < this.nHits; i++) { const h = this.hits[i]; for (let k = 0; k < 2; k++) { const t = k ? h.b : h.a, o = k ? h.a : h.b, s = k ? h.surfaceA : h.surface; if (!t || !t.live) continue; t.onHit?.(h, o, s); if (t.hitEvent && t.quiet <= 0 && h.speed > .7 && !(o && k && o.hitEvent === t.hitEvent)) { t.quiet = .09; this.events?.emit(t.hitEvent, h.x, h.y, h.z, h.speed / 9, s, t.name, '', h.speed, 0, h.nx, h.ny, h.nz); } } } this.nHits = 0;
  }

  // ---- one step of 1/120 s ----
  step() {
    const T = this.things; for (let i = 0; i < T.length; i++) { const t = T[i]; if (!t.floats) continue; if (!t.body.IsActive()) continue; const b = t.b, y = this.waterAt(b[0], b[1], b[2]); if (y === -Infinity) { t.wet = 0; continue; } this.r1.Set(b[0], y, b[2]); this.v2.Set(this.flow.x, 0, this.flow.z); const was = t.wet; t.wet = t.body.ApplyBuoyancyImpulse(this.r1, this.up, t.floats, .8, .3, this.v2, this.gravity, H) ? 1 : 0; if (t.wet && !was) { const v = t.body.GetLinearVelocity().GetY(); if (v < -1) this.events?.emit('splash', b[0], y, b[2], -v / 8, 'water', t.name, '', -v); } }
    this.I.Step(H, 1); this.stats.steps++;
    for (let i = 0; i < T.length; i++) { const t = T[i]; if (t.quiet > 0) t.quiet -= H; t.a.set(t.b); if (t.body.IsActive()) { t.read(); t.still = false; } else if (!t.still) { t.read(); t.still = true; } } if (this.nHits) this.#tell();
  }
  draw(alpha) { const T = this.things; for (let i = 0; i < T.length; i++) T[i].draw(alpha); }
  memory() { const M = this.J.JoltInterface.prototype; return { heapMB: this.J.HEAP8.length / 2 ** 20, freeMB: M.sGetFreeMemory() / 2 ** 20, bodies: this.S.GetNumBodies() }; }
  dispose() { this.jobs.length = 0; for (const t of [...this.things]) this.removeBody(t); for (const id of [...this.cells.keys()]) this.dropCell(id); for (const m of [...this.movers]) m.remove(); this.S.SetContactListener(null); this.J.destroy(this.I); }
}
