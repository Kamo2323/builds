// The lens of the film setting. It stays sharp on what the picture is about: the car while she drives, else her. Close to them it is opened wide and the background goes soft, from 5 m on (car: 3 m) it is closed and all is sharp.
//   lens.step(core, camera, dt, wish)  once per picture, returns { stop, focus } for Film.picture, or null when nothing would be soft
//   wish: nothing = by itself   false = no lens   { on: 'her' | 'car' | [x, y, z], stop, time }   { focus, stop } in metres and f-number
import { Vector3 } from 'three/webgpu';
const STOP = { her: [2, 8, 2.6, 5], car: [2.8, 8, 1, 3] }, HEAD = 1.42, PULL = .14, _f = new Vector3(), _p = new Vector3();      // f-number close by and far off, metres where it begins and ends to close; her eyes over her feet; seconds the focus needs
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
export class Lens {
  constructor() { this.near = null; this.old = null; }
  // metres in front of the camera
  far(core, camera, on, again) {
    const p = core?.player, v = p?.vehicle, name = on || (v && p.state === 'drive' ? 'car' : 'her'); camera.updateMatrixWorld(); camera.getWorldDirection(_f); this.on = name;
    if (Array.isArray(name)) _p.set(...name);
    else if (name === 'car' && (v || core.vehicles.list?.[0])) { const c = v || core.vehicles.list[0], [x, z] = core.vehicles.local(c, camera.position.x, camera.position.z), s = c.size, in_ = .3, w = core.vehicles.world(c, [clamp(x, in_ - s.half, s.half - in_), .7, clamp(z, in_ - s.rear, s.front - in_)]); _p.set(w[0], w[1], w[2]); }      // the side of the car that looks at us, a little behind the skin
    else if (p) { const h = core.head?.(); if (h) _p.copy(h); else _p.set(p.position.x, p.position.y + HEAD, p.position.z); } else return 8;
    const far = _p.sub(camera.position).dot(_f); if (far < .3 && !again) return this.far(core, camera, name === 'her' ? 'car' : 'her', true);       // it is behind us: the other one
    return far < .3 ? 8 : Math.min(far, 500);
  }
  step(core, camera, dt, wish) {
    const c = camera.position, jump = this.old && this.old.distanceTo(c) > 3; (this.old ||= new Vector3()).copy(c); if (wish === false) { this.near = null; return null; }
    const goal = 1 / (wish?.focus || this.far(core, camera, wish?.on)); if (this.near === null || jump) this.near = goal; else this.near += (goal - this.near) * (1 - Math.exp(-dt / (wish?.time ?? PULL)));
    const focus = 1 / this.near, S = STOP[this.on === 'car' ? 'car' : 'her'], k = smooth(Math.log(focus / S[2]) / Math.log(S[3] / S[2])), stop = wish?.stop || S[0] * (S[1] / S[0]) ** k; this.stop = stop; this.focus = focus;
    return this.blur(camera, stop, focus) < 1 / 1600 ? null : { stop, focus };
  }
  // how wide a far point of light gets, share of the picture's height
  blur(camera, stop, focus) { const f = camera.getFocalLength() / 1000; return f * f / (stop * focus) / (camera.getFilmHeight() / 1000); }
}
