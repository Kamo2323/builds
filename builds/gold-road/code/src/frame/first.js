// Is the pass that draws only depth and normals worth its triangles on this card? On the PC it is: 7.1 ms with it, 10.3 without (M, 25 December), because the main pass then colours no point twice.
// Apple's chips (and the ones in phones) cut the picture into tiles and find out what is hidden before they colour a point, so there it should only be a third more triangles. Nobody has measured that yet, so the game does it itself:
// behind the loading picture a few pictures with the pass and a few without, the quicker way stays (view.off.first). About .4 s, only on such chips or with &firsttest. The numbers stand in G.game.pace.found.first and in every ride's notes
// &nofirst: always without
import { L } from '../shared/level.js';
const Q = new URLSearchParams(globalThis.location?.search || ''), mid = l => [...l].sort((a, b) => a - b)[l.length >> 1] || 0;
// m.card: times of the card, pace.js fills it while it measures. Gives what they were, null when nothing was tried
export async function bothWays(view, m, nap) {
  if (Q.has('nofirst') || !(/apple|qualcomm|arm|img/i.test(L.who?.vendor || '') || Q.has('firsttest')) || m.card.length < 8) return null;
  const take = async without => { view.off.first = without; const from = m.card.length + 4, end = performance.now() + 700; /* the first ones are still on their way or had both */ while (m.card.length < from + 8 && performance.now() < end) await nap(16); return m.card.slice(from); };
  const a = m.card.slice(-8), b = await take(true); if (b.length < 4) { view.off.first = false; return { with: +mid(a).toFixed(2), without: 0 }; } const c = await take(false), one = Math.min(mid(a), mid(c) || 1e9), two = mid(b), out = { with: +one.toFixed(2), without: +two.toFixed(2) };
  if (two < one * .97) { view.off.first = true; m.card = b; } return out;
}
