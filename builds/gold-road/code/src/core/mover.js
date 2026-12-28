// A person as the physics sees her: an upright capsule that walks, steps up, slides along walls, rides on moving floors and pushes loose things.
// She and every man use this one class. Set the wish (wx, wz, jump), the world does the rest 120 times a second.
import { Vector3 } from 'three'; import { H, GRAVITY, LAYER, ASK } from './world.js'; import { clamp, wrap } from './springs.js';
const UPRIGHT = [0, 0, 0, 1];
export class Mover {
  // { name, height: 1.58, radius: .24, mass: 52, layer: LAYER.HER, at: [x, y, z], yaw, step: .36 }     at = the point between her feet
  constructor(world, o = {}) {
    const J = world.J; this.world = world; this.name = o.name || 'her'; this.height = o.height ?? 1.58; this.radius = o.radius ?? .24; this.layer = o.layer ?? LAYER.HER; this.mass = o.mass ?? 52; this.stepUp = o.step ?? .36;
    const cap = (from, to, r) => { const q = new J.Quat(...UPRIGHT), v = new J.Vec3(0, (from + to) / 2, 0), s = new J.RotatedTranslatedShapeSettings(v, q, new J.CapsuleShapeSettings(Math.max(.01, (to - from) / 2 - r), r)), sh = s.Create().Get(); sh.AddRef(); J.destroy(q); J.destroy(v); return sh; }, h = this.height, r = this.radius;
    this.shapes = { stand: cap(0, h, r), low: cap(0, h * .5, r), slim: cap(0, h, r * .6), swim: cap(h * .48, h + .02, r * 1.1) }; this.mid = { stand: h / 2, low: h * .25, slim: h / 2, swim: h * .74 }; this.shape = 'stand';
    const s = new J.CharacterVirtualSettings(); s.mShape = this.shapes.stand; s.mMass = this.mass; s.mMaxStrength = o.strength ?? 220; s.mMaxSlopeAngle = 48 * Math.PI / 180; s.mCharacterPadding = .02; s.mPredictiveContactDistance = .08; s.mPenetrationRecoverySpeed = .8; s.mEnhancedInternalEdgeRemoval = true; const n = new J.Vec3(0, 1, 0), pl = new J.Plane(n, -r * .8); s.mSupportingVolume = pl; J.destroy(n);
    const at = o.at || [0, 0, 0], p = new J.RVec3(...at), q = new J.Quat(...UPRIGHT); this.ch = new J.CharacterVirtual(s, p, q, world.S); this.ch.AddRef(); J.destroy(s); J.destroy(p); J.destroy(q); J.destroy(pl); this.ch.SetCharacterVsCharacterCollision(world.crowd); world.crowd.Add(this.ch); this.solid = true;
    this.set = new J.ExtendedUpdateSettings(); this.set.mStickToFloorStepDown.Set(0, -this.stepUp, 0); this.set.mWalkStairsStepUp.Set(0, this.stepUp, 0); this.set.mWalkStairsMinStepForward = .03; this.set.mWalkStairsStepForwardTest = .15;
    this.wx = this.wz = 0; this.yaw = o.yaw || 0;                                       // the wish: speed over the ground, and where the body faces
    this.x = at[0]; this.y = at[1]; this.z = at[2]; this.vx = this.vy = this.vz = 0;    // what came out
    this.gx = this.gy = this.gz = 0; this.spin = 0;                                     // speed of the floor under her
    this.grounded = false; this.air = 0; this.steep = false; this.nx = 0; this.ny = 1; this.nz = 0; this.surface = 'concrete'; this.floor = null; this.landed = 0; this.leap = 0; this.blocked = 0; this.wedged = this.thin = 0;
    this.edge = { on: false, x: 0, y: 1, z: 0, r: 0, top: 0 }; this.climb = 0; /* the edge of a step under her round foot, and how steeply the last half metre went up or down */ this.wall = { on: false, nx: 0, nz: 0, thing: null }; this.struck = { speed: 0, thing: null, nx: 0, nz: 0 }; this.held = false; this.swim = false; this.gravity = 1; this.ease = 0; this.easeV = 0;
    this.a = new Float64Array(4); this.b = new Float64Array(4); this.position = new Vector3(...at); this.velocity = new Vector3(); this.drawYaw = this.yaw; this.#keep(); this.a.set(this.b); world.movers.push(this);
  }
  #keep() { const b = this.b; b[0] = this.x; b[1] = this.y + this.ease; b[2] = this.z; b[3] = this.yaw; }
  // Puts her somewhere at once (start, rescue). For being led along a path use hold() and put().
  place(x, y, z, yaw = this.yaw) { this.put(x, y, z, yaw); this.vx = this.vy = this.vz = this.wx = this.wz = 0; this.ease = this.easeV = 0; this.air = 0; this.#refresh(); this.#keep(); this.a.set(this.b); this.draw(1); }
  put(x, y, z, yaw = this.yaw) { const w = this.world; this.x = x; this.y = y; this.z = z; this.yaw = yaw; w.r1.Set(x, y, z); this.ch.SetPosition(w.r1); }
  // Led by someone else (climb, scene, car seat): no gravity, no walls. solid: false also lets the others walk through.
  hold(on, solid = true) { if (this.held && !on) this.#refresh(); this.held = on; if (solid !== this.solid) { this.solid = solid; solid ? this.world.crowd.Add(this.ch) : this.world.crowd.Remove(this.ch); } }
  #refresh() { const w = this.world, l = this.layer; this.ch.RefreshContacts(w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp); this.#feel(); }
  // stand, low (slide, crawl), slim (sideways through a gap), swim. false: there is no room for it here.
  setShape(name, deep = .02) { if (name === this.shape) return true; const w = this.world, l = this.layer; if (!this.ch.SetShape(this.shapes[name], deep, w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp)) return false; this.shape = name; return true; }
  fits(name, x = this.x, y = this.y, z = this.z, ask = ASK.SOLID) { return this.world.fits(this.shapes[name], x, y + this.mid[name] + .03, z, ask); }
  jump(speed) { this.leap = speed; }
  kick(vx, vy, vz) { this.vx += vx; this.vz += vz; this.wx += vx; this.wz += vz; if (vy > 0) this.leap = vy; }

  step() {
    this.a.set(this.b); if (this.held) { this.landed = 0; this.#keep(); return; }
    const w = this.world, c = this.ch, l = this.layer, x0 = this.x, y0 = this.y, z0 = this.z; let vy = this.vy, cx = this.gx, cz = this.gz; this.landed = 0;
    c.UpdateGroundVelocity(); if (this.grounded) { const g = c.GetGroundVelocity(); cx = g.GetX(); cz = g.GetZ(); this.gy = g.GetY(); vy = this.gy; const f = this.floor; if (f) { const s = f.body.GetAngularVelocity().GetY(); this.spin = s; if (Math.abs(s) > 1e-4) this.yaw += s * H; } else this.spin = 0; if (this.wedged > .3) vy = this.gy - .6; }
    else if (this.swim) { cx = cz = 0; } else vy -= GRAVITY * this.gravity * H;
    if (this.swim) vy = this.vy; if (this.leap) { vy = (this.grounded ? Math.max(0, this.gy) : 0) + this.leap; this.leap = 0; this.grounded = false; }
    this.gx = cx; this.gz = cz; // Along the slope, so a hill does not eat speed twice.
    let rise = this.grounded && this.ny > .67 && this.ny < .999 ? clamp(-(this.nx * this.wx + this.nz * this.wz) / this.ny, -6, 6) : 0, rolls = false; const e = this.edge;
    // Over the edge of a step just as fast: rolling up its corner used to take her from 3 to .4 m/s at every single step. The picture is lifted softly (ease).
    if (this.grounded && e.on) { const x = e.x * e.r + this.wx * H, z = e.z * e.r + this.wz * H, R = this.radius + .02, q = R * R - x * x - z * z; const up = q > .0004 && e.y > .68 /* lower on it the physics lets nothing roll, it takes the step in one go */ ? (Math.sqrt(q) - e.y * e.r) / H : 0; if (up > 0) { rolls = true; rise = Math.max(rise, Math.min(14, Math.max(up + .3, -(e.x * this.wx + e.z * this.wz) / e.y))); } } w.v1.Set(this.wx + cx, vy + rise, this.wz + cz); const falling = -vy;
    let v = w.v1; if (this.steep) { v = c.CancelVelocityTowardsSteepSlopes(w.v1); w.v2.Set(v.GetX(), vy, v.GetZ()); v = w.v2; } c.SetLinearVelocity(v);
    c.ExtendedUpdate(H, w.gravity, this.set, w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp);
    if (rolls && c.GetGroundState() !== w.J.EGroundState_OnGround) { w.v2.Set(0, -.12, 0); c.StickToFloor(w.v2, w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp); }
    const was = this.grounded; this.#where(); this.#feel();
    // Her round foot can be set on an edge far higher than a step (a bollard of 60 cm): she hung there, fell off and was lifted again. That is a wall: the same move once more without steps.
    if (was && e.on && e.top - y0 > this.stepUp + .03 && this.y > y0 + .02) { w.r1.Set(x0, y0, z0); c.SetPosition(w.r1); c.RefreshContacts(w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp); w.v1.Set(this.wx + cx, vy, this.wz + cz); c.SetLinearVelocity(w.v1); this.set.mWalkStairsStepUp.Set(0, 0, 0); c.ExtendedUpdate(H, w.gravity, this.set, w.bpf[l], w.olf[l], w.anyBody, w.anyShape, w.temp); this.set.mWalkStairsStepUp.Set(0, this.stepUp, 0); this.#where(); this.#feel(); }
    // Hanging between two things that lean: nothing carries her, nothing lets her down, and pressed from both sides she cannot walk along the gap. After .3 s she turns sideways and slips down, broad again on the ground where there is room. Too narrow even for that: it counts as standing, so she can jump.
    if (this.grounded || this.swim || Math.abs(this.y - y0) > .001) this.wedged = 0; else if ((this.wedged += H) > .3) { if (this.shape === 'stand' && this.setShape('slim', .1)) { this.thin = .3; this.wedged = 0; } else { this.grounded = true; this.steep = false; } }
    if (this.thin && (this.thin -= H) <= 0) this.thin = this.shape !== 'slim' || this.grounded && !this.wedged && this.setShape('stand', .005) ? 0 : .1;
    this.vx = (this.x - x0) / H - cx; this.vz = (this.z - z0) / H - cz; const up = (this.y - y0) / H; this.vy = this.grounded ? 0 : this.swim ? vy : vy > 0 ? Math.min(vy, Math.max(up, 0)) : this.steep ? Math.max(vy, Math.min(up, 0)) : vy;
    const ww = this.wx * this.wx + this.wz * this.wz; this.blocked = ww > .01 ? clamp(1 - (this.vx * this.wx + this.vz * this.wz) / ww, 0, 1) : 0;
    if (this.grounded) { if (!was) this.landed = Math.max(0, falling); this.air = 0; } else this.air += H;
    if (this.grounded && was) { const s = Math.hypot(this.vx, this.vz) * H; if (s > 1e-4) this.climb += (clamp((this.y - y0 - this.gy * H) / s, -4, 4) - this.climb) * (1 - Math.exp(-s / .45)); } else this.climb = 0;
    // Steps and kerbs lift the capsule in one go. The picture gets there within a tenth of a second.
    if (this.grounded && (was || this.y > y0 + .03 /* came down against an edge and was lifted onto it */)) { const d = this.y - y0 - this.gy * H, room = Math.hypot(this.vx, this.vz) * H * (rolls ? .45 : 1.15) + .003; if (Math.abs(d) > room) this.ease -= d - Math.sign(d) * room; }
    if (this.ease || this.easeV) { const k = 4.744 / .16, e = Math.exp(-k * H), j = this.easeV + this.ease * k; this.ease = e * (this.ease + j * H); this.easeV = e * (this.easeV - j * k * H); if (Math.abs(this.ease) < 1e-5 && Math.abs(this.easeV) < 1e-4) this.ease = this.easeV = 0; if (this.ease < -.5) this.ease = -.5; else if (this.ease > .5) this.ease = .5; }
    this.#keep();
  }
  #where() { const p = this.ch.GetPosition(); this.x = p.GetX(); this.y = p.GetY(); this.z = p.GetZ(); }
  #feel() {
    const J = this.world.J, w = this.world, c = this.ch, s = c.GetGroundState(); this.grounded = s === J.EGroundState_OnGround && !(this.swim); this.steep = s === J.EGroundState_OnSteepGround;
    if (this.grounded || this.steep) { const n = c.GetGroundNormal(); this.nx = n.GetX(); this.ny = n.GetY(); this.nz = n.GetZ(); this.surface = w.surfaceOf(c.GetGroundMaterial()); const b = w.K.TryGetBody(c.GetGroundBodyID()), t = J.getPointer(b) ? w.slots[b.GetUserData()] : null; this.floor = t || null; if (t) this.surface = t.surface; } else { this.floor = null; this.nx = this.nz = 0; this.ny = 1; }
    // Walls she leans against, and cars that ran into her.
    const wall = this.wall, hit = this.struck; wall.on = false; wall.thing = null; hit.speed = 0; hit.thing = null; const A = c.GetActiveContacts(), n = A.size(); let best = .25; const e = this.edge; e.on = false; e.y = .98;
    for (let i = 0; i < n; i++) { const k = A.at(i), q = k.mContactNormal, ny = q.GetY(); if (ny > .1 && ny < e.y && (k.mSurfaceNormal.GetY() > .7 || k.mSurfaceNormal.Dot(q) < .97 /* the corner, not a steep face */)) { e.on = true; e.top = k.mPosition.GetY(); e.x = q.GetX(); e.y = ny; e.z = q.GetZ(); e.r = this.radius + .02 + k.mDistance; }
      if (!k.mHadCollision) continue; const nx = q.GetX(), nz = q.GetZ(); if (Math.abs(ny) > .6) continue; const id = k.mBodyB, b = id.IsInvalid?.() ? null : w.K.TryGetBody(id), t = b && J.getPointer(b) ? w.slots[b.GetUserData()] : null, into = -(this.wx * nx + this.wz * nz); if (into > best || !wall.on) { wall.on = true; wall.nx = nx; wall.nz = nz; wall.thing = t || null; best = Math.max(best, into); }
      if (t) { const v = k.mLinearVelocity, speed = v.GetX() * nx + v.GetZ() * nz; if (speed > hit.speed) { hit.speed = speed; hit.thing = t; hit.nx = nx; hit.nz = nz; } } }
  }
  draw(t) { const a = this.a, b = this.b, u = 1 - t; this.position.set(a[0] * u + b[0] * t, a[1] * u + b[1] * t, a[2] * u + b[2] * t); this.velocity.set(this.vx + this.gx, this.grounded ? this.gy : this.vy, this.vz + this.gz); this.drawYaw = a[3] + wrap(b[3] - a[3]) * t; }
  // Where a line meets the capsule (0..1 along d), or -1.
  ray(ox, oy, oz, dx, dy, dz, grow = 0) {
    const r = this.radius + grow, y0 = this.y + this.radius, y1 = this.y + this.height * (this.shape === 'low' ? .5 : 1) - this.radius, px = ox - this.x, pz = oz - this.z, a = dx * dx + dz * dz, b = px * dx + pz * dz, c = px * px + pz * pz - r * r; let best = 2;
    if (a > 1e-9) { const q = b * b - a * c; if (q >= 0) { const t = (-b - Math.sqrt(q)) / a, y = oy + dy * t; if (t >= 0 && y >= y0 && y <= y1) best = t; } }
    for (const y of [y0, y1]) { const qy = oy - y, A = a + dy * dy, B = b + qy * dy, C = px * px + pz * pz + qy * qy - r * r, q = B * B - A * C; if (q >= 0) { const t = (-B - Math.sqrt(q)) / A; if (t >= 0 && t < best) best = t; } } return best <= 1 ? best : -1;
  }
  remove() { const w = this.world, i = w.movers.indexOf(this); if (i < 0) return; w.movers.splice(i, 1); if (this.solid) w.crowd.Remove(this.ch); this.ch.Release(); for (const k in this.shapes) this.shapes[k].Release(); w.J.destroy(this.set); }
}
