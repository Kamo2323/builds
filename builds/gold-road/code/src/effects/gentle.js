// The car and the loose things. In a contact between them the car counts as endlessly heavy: they fly, it never tilts, jumps or rolls over because of a crate. What it loses in speed is taken off its middle afterwards, level with the road.
// Its wheels do not feel loose things at all, otherwise every crate is a ramp. Both hook in from outside: no other part has to know (docs/effects.md, wishes)
import { LAYER } from '../core/index.js';
export function gentle(core) {
  const w = core.world, J = w.J, L = w.listener, added = L.OnContactAdded, kept = L.OnContactPersisted, S = w.S, add = S.AddConstraint, loss = new Map(), state = { hits: 0 };
  const soft = (p1, p2, ps, first) => {
    const b1 = J.wrapPointer(p1, J.Body), b2 = J.wrapPointer(p2, J.Body), t1 = w.slots[b1.GetUserData()], t2 = w.slots[b2.GetUserData()]; if (!t1 || !t2) return; const one = t1.layer === LAYER.CAR && t2.data?.loose, two = !one && t2.layer === LAYER.CAR && t1.data?.loose; if (!one && !two) return;
    const s = J.wrapPointer(ps, J.ContactSettings); if (one) { s.mInvMassScale1 = 0; s.mInvInertiaScale1 = 0; } else { s.mInvMassScale2 = 0; s.mInvInertiaScale2 = 0; }
    if (!first) return; const car = one ? t1 : t2, d = (one ? t2 : t1).data, now = core.time; if (now - (d.paid ?? -9) < .4) return; d.paid = now; state.hits++; const a = (one ? b1 : b2).GetLinearVelocity(), ax = a.GetX(), az = a.GetZ(), b = (one ? b2 : b1).GetLinearVelocity(), v = Math.hypot(ax - b.GetX(), az - b.GetZ()), m = d.k.m; loss.set(car, (loss.get(car) || 0) + m * 1380 / (m + 1380) * v * .55);
  };
  L.OnContactAdded = (p1, p2, pm, ps) => { added(p1, p2, pm, ps); soft(p1, p2, ps, true); }; L.OnContactPersisted = (p1, p2, pm, ps) => { kept(p1, p2, pm, ps); soft(p1, p2, ps, false); };
  S.AddConstraint = c => { try { const v = J.castObject(c, J.VehicleConstraint); v.SetVehicleCollisionTester?.(new J.VehicleCollisionTesterCastCylinder(LAYER.SCRAP, .1)); } catch (e) { console.log('things: wheels feel loose things, ' + e); } return add.call(S, c); };
  core.on('step', () => { if (loss.size) for (const [t, j] of loss) { if (j > 1 && t.live) { const v = t.velocity, x = v.x, z = v.z, h = Math.hypot(x, z); if (h > 2) { const k = Math.min(j, h * 1380 * .035); t.push(-x / h * k, 0, -z / h * k); loss.set(t, j - k); continue; } } loss.delete(t); } });
  return state;
}
