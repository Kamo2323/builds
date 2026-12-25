// The midnight banquet's clock: when each thing in the dining car happens, the camera and the ember. Dining coordinates, floor at y=0.
import { lerp, clamp, ss, V } from '../core/geo.js';
import { flight, emberFlight, emberOut, windowIn, doorOut, T } from '../path.js';
import { windowCamInside } from '../windowpath.js';

// 6.95 to 8.5  the ember dashes down the car and the lamps bloom behind it
// 7.6 to 9.6   tableware wakes: cloches open, napkins fly, petals rise
// 8.9 to 11.4  wine and champagne wind down the aisle and the camera flies through the loops
// 10.9 to 13.4 the champagne pours up into the painted sky and a golden stag gallops out of it
// 12.8 to 14.2 everything settles, the glass doors part
export const DASH = 6.95, DASHV = 7; // when the ember passes z=-11, metres per second
export const arrive = z => DASH + Math.abs(z + 11) / DASHV;
export const hush = t => ss(10.7, 11.5, t) * (1 - ss(12.9, 13.9, t));
export const lampK = (z, t) => { const a = t - arrive(z), pre = lerp(.14, 1.1, ss(-13.2, -12, z)); return (lerp(pre, 1, ss(0, .3, a)) + (a > 0 ? 1.9 * Math.exp(-a * 3.2) * ss(0, .13, a) : 0)) * (1 - .62 * hush(t)); };
const f = x => x.toFixed(3);
/** GLSL: float lampK(float z), the same curve. Needs uT. */
export const LAMPK = `float arriveT(float z){ return ${f(DASH)}+abs(z+11.)/${f(DASHV)}; }
 float hushK(){ return smoothstep(10.7,11.5,uT)*(1.-smoothstep(12.9,13.9,uT)); }
 float lampK(float z){ float a=uT-(${f(DASH)}+abs(z+11.)/${f(DASHV)}); float pre=mix(.14,1.1,smoothstep(-13.2,-12.,z)); return (mix(pre,1.,smoothstep(0.,.3,a))+(a>0.?1.9*exp(-a*3.2)*smoothstep(0.,.13,a):0.))*(1.-.62*hushK()); }
`;
export const doorOpen = t => { const u = clamp((t - 13.0) / 1.0); return u * u * (3 - 2 * u); };

const inside = flight([
  { ...windowIn },
  { t: 8.4, pos: [-.12, 1.36, -13.55], look: [.10, 1.42, -19], roll: -.03, focus: 2.2, aperture: .006 },
  { t: 9.3, pos: [.10, 1.44, -14.55], look: [-.06, 1.56, -20], roll: .03, focus: 1.9, aperture: .007 },
  { t: 10.3, pos: [0, 1.56, -15.65], look: [.03, 1.68, -21], roll: .09, focus: 2.1, aperture: .007 },
  { t: 11.2, pos: [-.06, 1.52, -16.6], look: [0, 2.50, -21], roll: -.02, focus: 2.9, aperture: .006 },
  { t: 12.3, pos: [.04, 1.44, -17.75], look: [.05, 2.56, -23], roll: -.03, focus: 2.8, aperture: .005 },
  { t: 13.4, pos: [0, 1.44, -19.1], look: [0, 1.56, -25], roll: 0, focus: 3, aperture: .0045 },
  doorOut(T.green)]);
export const camera = t => t < T.window ? windowCamInside(t) : inside(t);
/** Middle of the aisle flight at a given z, so things can keep clear of the lens. */
export const axis = (() => { const S = []; for (let t = 7.5; t <= 15.01; t += .05) S.push(inside(t).pos); return z => { if (z >= S[0].z) return S[0]; for (let i = 1; i < S.length; i++) if (z >= S[i].z) return S[i - 1].clone().lerp(S[i], (z - S[i - 1].z) / (S[i].z - S[i - 1].z)); return S[S.length - 1]; }; })();

export const EMBER_IN = 6.35; // from here the ember belongs to this car; before it the opening shot carries it
export const ember = emberFlight([
  { t: 6.35, pos: [3.15, 1.86, -8.6] }, { t: 6.72, pos: [1.78, 1.70, -10.55] }, { t: 7.0, pos: [.72, 1.60, -11.5] }, { t: 7.3, pos: [.10, 1.54, -13.45] }, { t: 7.72, pos: [-.12, 1.60, -16.4] }, { t: 8.15, pos: [.12, 1.52, -19.4] }, { t: 8.45, pos: [.30, 1.78, -20.75] },
  { t: 8.85, pos: [-.28, 2.05, -20.3] }, { t: 9.3, pos: [-.12, 1.62, -19.0] }, { t: 9.8, pos: [.10, 1.62, -18.5] }, { t: 10.4, pos: [-.06, 1.72, -18.9] }, { t: 10.85, pos: [0, 2.5, -19.35] }, { t: 11.12, pos: [.20, 3.0, -19.6] }, { t: 11.55, pos: [.72, 2.75, -19.6] }, { t: 11.95, pos: [1.18, 2.40, -20.15] },
  { t: 12.4, pos: [.55, 2.15, -21.15] }, { t: 12.8, pos: [-.72, 1.95, -21.25] }, { t: 13.15, pos: [-.78, 1.70, -21.55] }, { t: 13.55, pos: [-.02, 1.50, -21.75] }, emberOut(T.green)]);
export const emberOn = t => (t > EMBER_IN && t < T.green - .87 ? 1 : 0);
