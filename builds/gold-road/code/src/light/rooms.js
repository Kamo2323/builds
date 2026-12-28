// More fill light in places with a roof and open sides. While playing nothing tells the fill light what stands before the sky (points.js), so it is dim everywhere, and dark asphalt under a deck went black at phone size (judge, 24 December: gallery .20, wish over .30).
//   const R = rooms([{ box: [x0, x1, y0, y1, z0, z1], soft: [x, y, z], floor: 1.8, roof: 2.2 }]); L.points.room = R.node      floor: gain on what looks up or sideways, roof: on what looks down (it gets the light of the road). R.list[i].floor.value to try others
import { Fn, float, mix, smoothstep, uniform } from 'three/tsl';
export function rooms(list) {
  const R = list.map(q => ({ ...q, floor: uniform(q.floor), roof: uniform(q.roof) }));
  const edge = (v, a, b, s) => smoothstep(a - s, a + s, v).mul(smoothstep(b + s, b - s, v));
  return { list: R, node: (p, n) => Fn(() => { const g = float(1).toVar(), down = smoothstep(.1, -.6, n.y); for (const { box: b, soft: s, floor, roof } of R) g.mulAssign(mix(1, mix(floor, roof, down), edge(p.x, b[0], b[1], s[0]).mul(edge(p.y, b[2], b[3], s[1])).mul(edge(p.z, b[4], b[5], s[2])))); return g; })() };
}
