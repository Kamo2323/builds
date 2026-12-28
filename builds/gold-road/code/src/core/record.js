// Keeps what the hands did, 60 small records a second. The same recording always gives the same walk and the same drive, at any frame rate:
// for tests, for measuring one picture with and without a budget row, and for filming a played scene picture by picture at full quality.
const KEYS = ['mx', 'my', 'yaw', 'pitch', 'held', 'down', 'up', 'throttle', 'brake', 'steer'], N = KEYS.length;
export class Recorder {
  constructor(core) { this.core = core; this.data = null; this.n = 0; this.on = false; this.film = null; this.i = 0; this.view = { yaw: 0, pitch: 0 }; }
  // Starts from a known place: every recording begins with core.reset(). keep: no reset, the caller has put everything in its place (tools/film/page.js).
  start(keep) { if (!keep) this.core.reset(); this.data = []; this.on = true; }
  stop() { this.on = false; return { version: 1, ticks: this.data.length / N, seconds: this.data.length / N / 60, data: Float32Array.from(this.data) }; }
  play(rec, keep) { if (!keep) this.core.reset(); this.film = rec; this.i = 0; this.core.camera.replay = this.view; const d = rec.data; this.view.yaw = d[2]; this.view.pitch = d[3]; return new Promise(r => this.done = r); }
  end() { if (!this.film) return; this.film = null; this.core.camera.replay = null; this.core.camera.turn(this.view.yaw, this.view.pitch); this.done?.(); }
  put(c) { for (const k of KEYS) this.data.push(c[k]); }
  next(c) { const d = this.film.data, o = this.i++ * N; for (let k = 0; k < N; k++) c[KEYS[k]] = d[o + k]; if (this.i >= d.length / N) this.last = true; return c; }
  // Camera angles between two records, t = 0..1 of a sixtieth.
  angles(t) { const d = this.film.data, m = d.length / N - 1, a = Math.min(m, Math.max(0, this.i - 1)) * N, b = Math.min(m, this.i) * N; const y = d[b + 2] - d[a + 2]; this.view.yaw = d[a + 2] + Math.atan2(Math.sin(y), Math.cos(y)) * t; this.view.pitch = d[a + 3] + (d[b + 3] - d[a + 3]) * t; }
  static toText(r) { const b = new Uint8Array(r.data.buffer, r.data.byteOffset, r.data.byteLength); let t = ''; for (let i = 0; i < b.length; i += 8192) t += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(t); }
  static fromText(s) { const b = Uint8Array.from(atob(s), c => c.charCodeAt(0)); const data = new Float32Array(b.buffer); return { version: 1, ticks: data.length / N, seconds: data.length / N / 60, data }; }
}
