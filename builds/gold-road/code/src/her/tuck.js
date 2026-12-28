// Skin under the suit: the part of her arms' skin that lies under the cloth is thrown away, the strip along the arm hole goes a little inwards. Before this, a patch of skin came through the back of the suit while she ran.
// skin: { position, normal, index } in the standing pose, suit: the suit's net { net, ring }. Changes both lists in place, gives the number of triangles that are left out.
export function tuck(skin, suit, { deep = .05, push = .009 } = {}) {
  const N = suit.net, R = suit.ring, n = N.length / 3, P = skin.position, m = P.length / 3, c = .02, K = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512, cell = (A, i) => [0, 1, 2].map(k => Math.floor(A[i * 3 + k] / c)), grid = new Map();
  const out = new Float32Array(n * 3); for (let i = 0; i < n; i++) { let x = 0, y = 0, z = 0; for (let k = 0; k < 7; k++) { const a = R[i * 8 + k] * 3, b = R[i * 8 + k + 1] * 3, o = i * 3, ax = N[a] - N[o], ay = N[a + 1] - N[o + 1], az = N[a + 2] - N[o + 2], bx = N[b] - N[o], by = N[b + 1] - N[o + 1], bz = N[b + 2] - N[o + 2]; x += ay * bz - az * by; y += az * bx - ax * bz; z += ax * by - ay * bx; } const l = Math.hypot(x, y, z) || 1; out.set([x / l, y / l, z / l], i * 3); const k = K(...cell(N, i)); grid.has(k) ? grid.get(k).push(i) : grid.set(k, [i]); }
  // under[i]: 1 = right under the cloth
  const under = new Uint8Array(m); for (let i = 0; i < m; i++) {
    if (Math.abs(P[i * 3]) > .3) continue; const [ix, iy, iz] = cell(P, i); let b = -1, near = 4e-4; for (let x = -1; x < 2; x++) for (let y = -1; y < 2; y++) for (let z = -1; z < 2; z++) for (const j of grid.get(K(ix + x, iy + y, iz + z)) || []) { const d = (N[j * 3] - P[i * 3]) ** 2 + (N[j * 3 + 1] - P[i * 3 + 1]) ** 2 + (N[j * 3 + 2] - P[i * 3 + 2]) ** 2; if (d < near) { near = d; b = j; } }
    if (b < 0) continue; const h = [0, 1, 2].reduce((s, k) => s + (P[i * 3 + k] - N[b * 3 + k]) * out[b * 3 + k], 0); under[i] = h < 0 && near - h * h < 4e-5 ? 1 : 0;
  }
  // how far each covered point is from the next one in the open, along the skin
  const bare = [], depth = new Float32Array(m), torso = i => Math.abs(P[i * 3]) < .3; for (let i = 0; i < m; i++) if (!under[i] && torso(i)) bare.push(i); const open = new Map(); for (const i of bare) { const k = K(...cell(P, i)); open.has(k) ? open.get(k).push(i) : open.set(k, [i]); }
  for (let i = 0; i < m; i++) { if (!under[i]) continue; const [ix, iy, iz] = cell(P, i), r = Math.ceil(deep / c); let near = deep * deep; for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) for (let z = -r; z <= r; z++) for (const j of open.get(K(ix + x, iy + y, iz + z)) || []) near = Math.min(near, (P[j * 3] - P[i * 3]) ** 2 + (P[j * 3 + 1] - P[i * 3 + 1]) ** 2 + (P[j * 3 + 2] - P[i * 3 + 2]) ** 2); depth[i] = Math.sqrt(near); }
  let gone = 0; const I = skin.index; for (let i = 0; i < I.length; i += 3) if (depth[I[i]] >= deep * .999 && depth[I[i + 1]] >= deep * .999 && depth[I[i + 2]] >= deep * .999) { I[i + 1] = I[i + 2] = I[i]; gone++; }
  for (let i = 0; i < m; i++) if (depth[i]) for (let k = 0; k < 3; k++) P[i * 3 + k] -= skin.normal[i * 3 + k] * push * Math.min(1, depth[i] / .02);
  return gone;
}
