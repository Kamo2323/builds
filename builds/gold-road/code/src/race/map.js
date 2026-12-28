// The round map in the corner. It turns with the car (on foot with the camera), so ahead is always up. The land is drawn once on a sheet, each picture only turns that sheet and draws the blue way and the arrow.
const SHEET = 1.6, BLUE = '#35a2ff', AHEAD = 760;                                   // points per metre on the sheet; metres of blue way
export class MiniMap {
  constructor(api, route, line) {
    this.route = route; this.line = line; const el = this.el = document.createElement('div'); el.id = 'gr-map'; this.canvas = el.appendChild(document.createElement('canvas')); this.c = this.canvas.getContext('2d'); document.body.append(el); this.zoom = 120; this.turn = null; this.size();
    addEventListener('resize', this.fit = () => this.size()); this.sheet = this.#draw(api);
  }
  size() { const d = Math.min(2, globalThis.devicePixelRatio || 1), w = this.el.clientWidth || 200; this.px = Math.round(w * d); this.d = d; this.canvas.width = this.canvas.height = this.px; }
  #draw(api) {
    const m = api.map, [x0, z0] = m.size.min, [x1, z1] = m.size.max, B = 60, S = document.createElement('canvas'); this.x0 = x0 - B; this.z0 = z0 - B; S.width = (x1 - x0 + 2 * B) * SHEET; S.height = (z1 - z0 + 2 * B) * SHEET; const c = S.getContext('2d'); c.scale(SHEET, SHEET); c.translate(-this.x0, -this.z0); c.lineJoin = c.lineCap = 'round';
    const shape = o => { c.beginPath(); o.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); }, way = r => { c.beginPath(); for (let s = 0; ; s += 4) { const p = r.line.at(Math.min(s, r.length)).p; s ? c.lineTo(p[0], p[2]) : c.moveTo(p[0], p[2]); if (s >= r.length) break; } };
    c.fillStyle = '#17406b'; for (const o of [m.river, ...m.basins.filter(b => b.flooded)]) if (o?.outline) { shape(o.outline); c.fill(); }
    c.fillStyle = '#ffffff14'; for (const t of m.towers) if (t.outline) { shape(t.outline); c.fill(); }
    const lap = new Set(api.loop.pieces.map(p => p.road.id)), roads = [...api.roads].sort((a, b) => lap.has(a.id) - lap.has(b.id) || a.line.at(a.length / 2).p[1] - b.line.at(b.length / 2).p[1]);
    for (const r of roads) { const on = lap.has(r.id); way(r); c.lineWidth = r.width + 5; c.strokeStyle = '#0a0f18cc'; c.stroke(); c.lineWidth = r.width; c.strokeStyle = on ? '#d5dae0' : '#7f8893'; c.stroke(); } return S;
  }
  // x z yaw: the middle and which way is up. s: her or the car's metre on the loop. arrow: turn of the arrow against up. car: [x, z, yaw] of the car when she is out of it
  draw(dt, { x, z, yaw, s, speed, arrow = 0, car = null }) {
    this.turn = this.turn === null ? yaw : this.turn + Math.atan2(Math.sin(yaw - this.turn), Math.cos(yaw - this.turn)) * (1 - Math.exp(-dt * 9)); const goal = car ? 75 : 115 + Math.min(1, speed / 55) * 85; this.zoom += (goal - this.zoom) * (1 - Math.exp(-dt * 1.6));      // metres from the middle to the rim
    const { c, px, route } = this, R = px / 2, k = R / this.zoom, S = Math.sin(this.turn), C = Math.cos(this.turn), u = px / 200; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, px, px); const on = (e = 0, f = 0) => c.setTransform(-k * C, -k * S, k * S, -k * C, R - k * (-C * x + S * z) + e, R + k * (S * x + C * z) + f);
    on(); c.drawImage(this.sheet, this.x0, this.z0, this.sheet.width / SHEET, this.sheet.height / SHEET);
    // the way ahead, brighter near by, gone at its end
    const { p, n, step } = route, first = Math.floor(s / step), many = Math.round(AHEAD / step), part = Math.ceil(many / 8), at = i => { const j = (i % n + n) % n * 3; return [p[j], p[j + 2]]; }; c.lineCap = 'butt'; c.lineJoin = 'round';
    for (const [w, col, a] of [[13 / k * u, '#041a35', .55], [8 / k * u, BLUE, 1]]) { c.strokeStyle = col; c.lineWidth = w; for (let q = 0; q < 8; q++) { c.globalAlpha = a * (q < 4 ? 1 : 1 - (q - 3) / 5); c.beginPath(); if (q) c.moveTo(...at(first + q * part)); else c.moveTo(car ? at(first)[0] : x, car ? at(first)[1] : z); for (let i = 1; i <= part; i++) c.lineTo(...at(first + q * part + i)); c.stroke(); } } c.globalAlpha = 1;
    { const i = Math.round(this.line / step), a = at(i), b = at(i + 1), l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, X = -(b[1] - a[1]) / l, Z = (b[0] - a[0]) / l, w = 9 / k * u; c.strokeStyle = '#fff'; c.lineWidth = 3.4 / k * u; c.beginPath(); c.moveTo(a[0] - X * w, a[1] - Z * w); c.lineTo(a[0] + X * w, a[1] + Z * w); c.stroke(); }      // the start line
    const spot = (X, Z) => { const e = X - x, f = Z - z; return [k * (-C * e + S * f), -k * (S * e + C * f)]; };
    if (car) { let [X, Y] = spot(car[0], car[1]); const l = Math.hypot(X, Y), m = R - 15 * u; if (l > m) { X *= m / l; Y *= m / l; } c.setTransform(1, 0, 0, 1, R + X, R + Y); c.rotate(this.turn - car[2]); c.fillStyle = BLUE; c.strokeStyle = '#fff'; c.lineWidth = 2.2 * u; c.beginPath(); c.roundRect(-5.5 * u, -9.5 * u, 11 * u, 19 * u, 4.5 * u); c.fill(); c.stroke(); }
    c.setTransform(1, 0, 0, 1, R, R); c.rotate(-arrow); c.beginPath(); c.moveTo(0, -12 * u); c.lineTo(9 * u, 10 * u); c.lineTo(0, 5 * u); c.lineTo(-9 * u, 10 * u); c.closePath(); c.lineJoin = 'round'; c.lineWidth = 5 * u; c.strokeStyle = '#0a1322'; c.stroke(); c.fillStyle = '#fff'; c.fill();
  }
}
