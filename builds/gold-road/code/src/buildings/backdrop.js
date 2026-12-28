// The towers behind the test road (src/plants/stage.js), in place of its grey boxes. Seen from metre 60 of the road: angle right of +x in degrees, distance, width along the sunny face, depth, height, front.
const LAND = -14;
//         angle  dist  wide deep  high  front     green turn setbacks (share of the height, metres in), colour (PLASTER in material.js)
const NEAR = [
  [ 24,   262,  30, 26,   96, 'bronze',  .75,  0, [[.30, 3.2]], 3],
  [ 30.5, 246,  46, 30,   34, 'crate',   .95,  0, null, 0],
  [ 15.5, 300,  24, 22,   74, 'estate',  .60,  4, null, 4],
  [  9,   352,  26, 24,   88, 'ribbon',  .55, -3, null, 8],
  [ 39,   286,  24, 24,   82, 'balcony', .70, -5, null, 9],
  [ 47,   268,  34, 24,   52, 'gallery', .80,  3, null, 2],
  [ 56,   300,  26, 26,  104, 'bronze',  .60,  8, [[.62, 3]], 6],
  [ 66,   270,  28, 22,   66, 'cage',    .75,  0, null, 7],
  [ 76,   310,  30, 24,   86, 'pods',    .60, -6, null, 10],
  [ 88,   290,  28, 26,   72, 'crate',   .75,  5, null, 1],
  [  2,   330,  28, 22,   58, 'gallery', .70,  6, null, 6],
  [ -7,   380,  26, 26,   98, 'balcony', .50,  0, null, 0],
  [-16,   350,  30, 24,   70, 'estate',  .60, -4, null, 5] ];
const FRONT = ['bronze', 'ribbon', 'estate', 'crate', 'balcony', 'pods', 'cage', 'gallery', 'bones'];
const dice = s => () => (s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296);
export function backdrop(path, { far = 46 } = {}) {
  const C = path.at(60).p, out = [], r = dice(77), box = (id, a, D, w, d, h, front, green, turn, sets, tint) => {
    const g = a * Math.PI / 180, x = C[0] + Math.cos(g) * D, z = C[2] + Math.sin(g) * D, t = (142 + a / 2 - 90 + turn) * Math.PI / 180, u = [Math.cos(t), Math.sin(t)], v = [-u[1], u[0]];       // the sunny face looks half towards the sun (105 degrees round), half towards the road
    out.push({ id, front, foot: LAND, top: LAND + h, green, street: false, outline: [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => [x + u[0] * i * w / 2 + v[0] * j * d / 2, z + u[1] * i * w / 2 + v[1] * j * d / 2]), tint, setbacks: sets?.map(([s, inset]) => ({ y: LAND + h * s, inset })) }); };
  NEAR.forEach((n, i) => box('n' + i, ...n)); let last = '';
  for (let i = 0; i < far; i++) { const a = -26 + (i + r() * .8) * 128 / far, D = 460 + r() * r() * 900 + (i % 3) * 60; let f = FRONT[r() * 9 | 0]; if (f === last) f = FRONT[(FRONT.indexOf(f) + 4) % 9]; last = f; box('f' + i, a, D, 20 + r() * 18, 20 + r() * 10, 46 + r() * r() * 120 + D * .02, f, .35 + r() * .5, (r() - .5) * 22, r() < .3 ? [[.5 + r() * .3, 3]] : null); }
  return out;
}
// the wooded bank at the feet of the towers, as in the approved picture. Goes away with the test road
export function bank(path) { const C = path.at(60).p, r = dice(5), out = []; for (let i = 0; i < 520; i++) { const row = i % 4, a = (-14 + r() * 122) * Math.PI / 180, D = 206 + row * 9 + r() * 10 + 8 * Math.sin(a * 9), k = .75 + r() * .5 + row * .08; out.push({ piece: ['g_wood0', 'g_wood1', 'g_wood2', 'g_wood0'][r() * 4 | 0], at: [C[0] + Math.cos(a) * D, LAND + row * .7 - (row ? 3 : 4.6) * k, C[2] + Math.sin(a) * D], k, high: .75 + r() * .4 }); } return out; }      // the feet stand below the water line, so no bare trunks show
