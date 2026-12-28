// Settings per state (research/HANDOVER.md 5). view.state('fight') fades everything over 0.22 s. Parts read view.now, never this table.
//   cube  pictures of the car's surroundings drawn per picture   rays  share of the paint pixels that trace a ray   mirror  size of the water mirror   mist  steps through the air
//   shutter  share of the picture time the shutter is open       focus 1 = the lens blurs what is out of focus
const S = (cube, rays, mirror, mist, shutter, focus = 0) => ({ cube, rays, mirror, mist, shutter, focus });
export const STATES = {
  driving: S(2, 1, .5, 24, .5), foot: S(1, .5, .5, 16, 0), fight: S(0, 0, .5, 16, .5), aiming: S(0, 0, 1 / 3, 12, 0), entering: S(0, .5, 1 / 3, 12, 0, 1), flood: S(1, .5, 1 / 3, 16, .5), film: S(6, 1, 1, 48, .5),
};
export const FADE = .22, KEYS = Object.keys(STATES.driving);
export class States {
  constructor(name = 'driving') { this.name = name; this.goal = STATES[name]; this.now = { ...this.goal }; this.from = { ...this.goal }; this.t = FADE; }
  set(name, atOnce) { if (!STATES[name]) throw new Error('No such state: ' + name); if (name === this.name && !atOnce) return; this.name = name; this.goal = STATES[name]; for (const k of KEYS) this.from[k] = this.now[k]; this.t = atOnce ? FADE : 0; this.step(0); }
  step(dt) { this.t = Math.min(FADE, this.t + dt); const x = this.t / FADE, k = x * x * (3 - 2 * x); for (const n of KEYS) this.now[n] = this.from[n] + (this.goal[n] - this.from[n]) * k; }
}
