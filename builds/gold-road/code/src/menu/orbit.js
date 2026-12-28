// The camera of the start picture: slowly from behind the car round its left side and back, always inside the road. Then it glides into the camera of the game, which already drives along with the car.
import { Vector3, Quaternion } from 'three';
// metres right of the car, up, ahead of it: camera, then what it looks at, then the angle of view. Place 0 is the picture of the loading (src/menu/still.mjs), so the change to the living picture is not seen
const WAY = [[-.8, .5, -6, -1.6, 1.5, 6, 46], [-3.6, .75, -5.6, -1.2, 1.1, 1, 42], [-5.2, .8, -4, -.8, 1, 0, 42], [-5.4, 1, 3.2, .2, .85, .9, 42]], LAP = 130, HOME = 1.5;
const hermite = (a, b, c, d, t) => { const m = (c - a) / 2, n = (d - b) / 2, t2 = t * t, t3 = t2 * t; return (2 * t3 - 3 * t2 + 1) * b + (t3 - 2 * t2 + t) * m + (3 * t2 - 2 * t3) * c + (t3 - t2) * n; };
export class Orbit {
  constructor(camera, start) { this.c = camera; this.at = start.at; this.yaw = start.yaw; this.v = new Float64Array(7); this.off = new Vector3(); this.q = new Quaternion(); this.p = new Vector3(); this.q1 = new Quaternion(); this.fov = 50; this.t = 0; this.home = -1; }
  place(t) {
    const x = (.5 - .5 * Math.cos(t / LAP * 2 * Math.PI)) * (WAY.length - 1), i = Math.min(WAY.length - 2, Math.floor(x)), k = x - i, v = this.v; for (let j = 0; j < 7; j++) v[j] = hermite(WAY[Math.max(0, i - 1)][j], WAY[i][j], WAY[i + 1][j], WAY[Math.min(WAY.length - 1, i + 2)][j], k);
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), [X, Y, Z] = this.at, C = this.c; C.position.set(X - c * v[0] + s * v[2], Y + v[1], Z + s * v[0] + c * v[2]); this.p.set(X - c * v[3] + s * v[5], Y + v[4], Z + s * v[3] + c * v[5]); C.fov = v[6]; C.updateProjectionMatrix(); C.lookAt(this.p); C.updateMatrixWorld();
  }
  wait(dt) { this.t += dt; this.place(this.t); this.p.copy(this.c.position); this.q.copy(this.c.quaternion); this.fov = this.c.fov; this.last = true; }      // the start picture
  go() { if (this.last) { this.off.copy(this.c.position); this.home = 0; } }
  // on the way home: how far it stood from the game's camera at the click shrinks to nothing. The game's camera is already written for this picture
  glide(dt) {
    if (this.home < 0) return; const C = this.c; if (!this.home) this.off.sub(C.position); this.home += dt / HOME; if (this.home >= 1) { this.home = -1; return; } const x = this.home, k = 1 - x * x * x * (x * (6 * x - 15) + 10); this.home ||= 1e-6;
    C.position.addScaledVector(this.off, k); C.quaternion.slerp(this.q, k); C.fov += (this.fov - C.fov) * k; C.updateProjectionMatrix(); C.updateMatrixWorld();
  }
}
