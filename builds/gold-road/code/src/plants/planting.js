// What grows where on the game's roads. Used by the game (src/game/join/plants.js) and by tools/grow.mjs, which saves the result to public/plants/grown/<name>.bin.
// A plan: (p, path, [from, to]) => void. p.tree, p.wall, p.ivy, p.petals as in docs/plants.md
// green trees behind the wall: [s, metres from the middle, height, crown, lean over the road, form (tree.js), bough: how far it reaches over the road from the stem, 0 none, its height as a share]
const GREEN = [[-15, 9.8, 14, 5.2, 2, 0, 0], [10, 10.2, 16, 4.6, 1.5, 1, 0], [37, 9.4, 14, 5.0, 2, 0, 10.6, .66], [63, 10.6, 16.5, 4.8, 1.5, 1, 0], [88, 9.6, 14.5, 5.4, 2, 2, 11.5, .62], [118, 10.4, 16, 4.8, 1.5, 1, 0], [134, 9.6, 14, 5.2, 2, 0, 10.8, .64], [163, 10.4, 15, 5.4, 2, 2, 0], [180, 10.0, 15, 5.0, 2, 1, 0]];
// four gold ginkgos on the terrace below the right rail, small and far from the start: [s, metres from the middle, height, crown]
export const GOLD = [[151, 9.0, 7.4, 1.9], [156.5, 11.0, 8.6, 2.2], [163, 9.2, 7.0, 1.8], [169.5, 10.6, 8.2, 2.1]];
export const PLANS = {
  road(p, path, [a, b]) {
    // in groups, with stretches of open sky between them, so the road runs through shade and light
    GREEN.forEach(([s, d, H, R, l, form, bough, low], i) => { const f = path.side(-1, d).at(s); p.tree({ kind: 'green', at: [f.p[0], f.p[2]], foot: -1, height: H, crown: R, trunk: .15 + H * .013, lean: [f.n[0] * l, f.n[2] * l], over: 5.3, form, bough, low, seed: 40 + i * 8 }); });
    GOLD.forEach(([s, d, H, R], i) => { const f = path.side(1, d).at(s); p.tree({ kind: 'ginkgo', at: [f.p[0], f.p[2]], foot: -1.2, height: H, crown: R, trunk: .11, over: -1, seed: 11 + i }); });
    const flat = y => ({ at: s => { const f = path.at(s); return { p: [f.p[0], f.p[1] + y, f.p[2]], t: f.t, n: f.r, u: [0, 1, 0] }; } }), wide = [-5.28, 5.03], tracks = [-2.6, -1.0, 1.0, 2.6];
    const P = p.petals; if (P) {
      P.drifts(flat(0), a, b, { edge: -5.28, inward: 1, most: .42, tries: 1500, seed: 1, bare: .46 }); P.drifts(flat(0), a, b, { edge: 5.03, inward: -1, most: .36, tries: 1200, seed: 4, bare: .52 });   // against both barriers, 0 to 40 cm wide, bare kerb between
      P.groups(flat(0), a, b, { wide, tracks, seed: 6 }); P.lie(flat(0), a, b, { per: 11, wide, edges: [-5.28, 5.03], tracks, drift: 1.1, open: .55, seed: 5 });                       // loose groups and a few single ones in the lane
      P.lie(flat(.82), a, b, { per: 45, wide: [-5.54, -5.31], edges: [-5.54], drift: .12, open: .5, heap: .012, seed: 9 });   // on the barrier's top
      P.lie(flat(0), 144, 178, { what: 'fan', per: 70, wide, edges: [5.03], tracks, drift: .5, open: .15, heap: .02, seed: 12 });   // gold leaves under the ginkgos
    }
    p.wall(path.side(-1, 6.55), a, b, { seed: 3 });
    p.wall(path.side(1, 5.35), a, b, { seed: 8, low: true, mantle: false });
  },
};
// tells whether a saved planting belongs to this road: the road's own course in centimetres
export const course = (path, [a, b]) => { let h = 7; for (let s = a; s <= b + .01; s += 5) for (const x of path.at(s).p) h = Math.imul(h ^ Math.round(x * 100), 16777619) >>> 0; return h; };
