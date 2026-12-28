// Moves her new face as src/bodies/rig.js says (her.face.blink, mood, set): reads the strengths there and shifts the points of skin, brows and lashes. Data from blender/her/moods.py
import { Loop, If, uniformArray, uint, int } from 'three/tsl'; import { store } from './bones.js';
export function makeMoods(D, face) {
  const REST = { eyeBlinkLeft: .15, eyeBlinkRight: .15, eyeSquintLeft: .10 }, rest = D.units.map(n => REST[n[0]] || 0), U = D.units.length, now = new Array(U).fill(0), strength = uniformArray(now, 'float'), table = store(D.table, 'vec4', 4).toReadOnly(), from = D.units.map(n => n.map(k => face?.at?.[k]).filter(Boolean));
  const bend = slots => { const S = store(slots, 'uint', 1).toReadOnly(); return (p, n, i) => { const s = S.element(i).toVar(); If(s.greaterThan(0), () => { Loop({ start: int(0), end: int(U), type: 'int' }, ({ i: k }) => { p.addAssign(table.element(s.mul(U).add(uint(k))).xyz.mul(strength.element(k))); }); }); }; };
  return { skin: bend(D.slot), brows: bend(D.brows), update() { for (let i = 0; i < U; i++) { let v = rest[i]; for (const L of from[i]) v = Math.max(v, L[0][L[1]]); strength.array[i] = v > 1 ? 1 : v; } } };
}
