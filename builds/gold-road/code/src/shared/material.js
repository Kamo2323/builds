// How much the edge smoothing should trust the new picture for this surface: 0 stone, 0.4 water, 0.6 moving paint, 0.9 wheels.
import { mrt, float } from 'three/tsl';
export function setReactive(material, value) { material.mrtNode = mrt({ reactive: typeof value === 'number' ? float(value) : value }); return material; }
// Wind and waves: moves(material, (p, t) => p.add(...)) bends the points and keeps the motion data right. Time in shaders: clock.now. After a jump of an object: still(object). Wheels: rides(wheel, car).
export { moves, still, rides, clock } from '../frame/motion.js';
