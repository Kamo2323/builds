// Is anything in the square of the rings (ripple.wgsl)? The square goes along with the eye. A drop that falls outside of it leaves nothing there.
// It is over 30 s after the last drop (rings are then under a tenth of a millimetre high, bubbles gone), or when the square has moved so far that not even the longest wave (5 m/s) can have come along:
// what the square leaves behind is gone (edge in ripple.wgsl).
export class Stir {
  constructor(half) { this.half = half; this.on = false; this.wipe = false; this.t = this.x = this.z = 0; }
  // list: 8 numbers a drop, x z radius first. x z: middle of the square now. Sets on, and wipe once when the last rest has to be cleared
  look(list, n, x, z, time) {
    const h = this.half; for (let i = 0; i < n; i++) { const a = i * 8, r = h + 3 * list[a + 2]; if (Math.abs(list[a] - x) < r && Math.abs(list[a + 1] - z) < r) { this.on = true; this.t = time; this.x = x; this.z = z; break; } }
    const t = time - this.t; if (this.on && (t > 30 || Math.max(Math.abs(x - this.x), Math.abs(z - this.z)) > 2 * h + 5 * t)) { this.on = false; this.wipe = true; } return this.on;
  }
}
