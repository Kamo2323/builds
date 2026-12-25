// What this computer can take. One place decides (autoscale.js for card and cpu, the loading code for mem), everything else only reads it.
// 0 is always the full picture. Higher numbers are cheaper. ?cpu=2 or ?mem=1 forces a level for tests.
// card 0 to 7: the step of autoscale.js, how many pixels are drawn. Changes during play.
// cpu  0 to 3: how much the processor does per picture, things like draws, shadow updates and far animals. Changes during play, so a change must not build a shader or a texture.
// mem  0 to 2: how much memory the game may take. Set once, before the first texture or shape is made. 0 as on a card with 8 GB, 1 about half of it, 2 the least that still looks good.
const Q = new URLSearchParams(typeof location === 'undefined' ? '' : location.search), n = (k, most) => Q.has(k) ? Math.max(0, Math.min(most, +Q.get(k) || 0)) : null;
export const FORCED = { cpu: n('cpu', 3), mem: n('mem', 2) };
export const L = { card: 0, cpu: FORCED.cpu ?? 0, mem: FORCED.mem ?? 0 };
