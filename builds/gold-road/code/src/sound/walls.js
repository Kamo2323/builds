// First echo of the six nearest walls (left, right, front, back, up, down of the ear). A railing, a pillar or a low deck is heard while she passes it. Two delays each, so a jump of the distance fades instead of whistling.
const PAN = [-.9, .9, 0, 0, 0, 0], BACK = [.4, .36, .3, .2, .4, .16];
export class Walls {
  constructor(S) { const ac = S.ac; this.in = S.gain(1); this.in.channelCount = 1; this.in.channelCountMode = 'explicit'; const hp = S.filter('highpass', 170, .6); this.in.connect(hp); this.out = S.gain(1, S.shellG); this.w = PAN.map((p, i) => { const pan = ac.createStereoPanner(); pan.pan.value = p; pan.connect(this.out); const lp = S.filter('lowpass', 5200, .5, pan), g = S.gain(0, lp), a = [0, 1].map(k => { const d = ac.createDelay(.2), q = S.gain(k ? 0 : 1, g); hp.connect(d); d.connect(q); return { d, q }; }); return { g, a, k: 0, d: -1, busy: 0, amp: -1 }; }); this.next = 0; }
  update(T, dist, open) {
    if (!dist || T < this.next) return; this.next = T + .05;
    for (let i = 0; i < 6; i++) { const w = this.w[i], d = Math.min(dist[i], 30), amp = d >= 29 ? 0 : BACK[i] * open / (1 + d * .55); if (Math.abs(amp - w.amp) > .004) { w.g.gain.setTargetAtTime(amp, T, .04); w.amp = amp; } if (amp <= 0 || T < w.busy) continue; const t = Math.max(.0015, 2 * d / 343);
      if (w.d < 0 || Math.abs(d - w.d) > 1.6) { w.k ^= 1; const n = w.a[w.k], o = w.a[w.k ^ 1]; n.d.delayTime.cancelScheduledValues(T); n.d.delayTime.setValueAtTime(t, T); n.q.gain.setTargetAtTime(1, T, .02); o.q.gain.setTargetAtTime(0, T, .02); w.busy = T + .1; } else if (Math.abs(d - w.d) > .02) w.a[w.k].d.delayTime.setTargetAtTime(t, T, .06); else continue; w.d = d; }
  }
}
