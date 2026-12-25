// The few things drawn over the picture. Ammunition is on the gun, so there is no counter here.
const el = (c, p, t = '') => { const e = document.createElement('div'); e.className = c; e.textContent = t; p.append(e); return e; };
export class Hud {
  constructor(root) {
    this.r = root; root.innerHTML = ''; this.v = el('vig', root); this.x = el('cross', root); for (let i = 0; i < 4; i++) el('a', this.x); this.dot = el('dot', this.x); this.hm = el('hm', root); for (let i = 0; i < 4; i++) el('h', this.hm);
    this.pl = el('place', root); this.pn = el('pn', this.pl); this.ps = el('ps', this.pl); this.sb = el('sub', root); this.key = el('key', root); this.h = 0; this.ht = 0; this.pt = -1; this.st = -1; this.kt = -1; this.q = []; this.sp = 0;
  }
  hit(head, kill) { this.ht = kill ? 1.5 : 1; this.hm.dataset.k = kill ? 'kill' : head ? 'head' : ''; }
  hurt(d) { this.h = Math.min(1, this.h + d / 34); }
  place(n, s) { this.pn.textContent = n; this.ps.textContent = s; this.pt = 0; this.pl.style.setProperty('--n', n.length); }
  blink() { const e = el('blink', this.r); e.animate([{ opacity: 1 }, { opacity: 1, offset: .25 }, { opacity: 0 }], { duration: 650, easing: 'ease-out' }).onfinish = () => e.remove(); } // covers the moment somebody is put back on the path
  say(t, d = 0) { this.q.push([t, d || 1.6 + t.length * .055]); } // the voice of the city
  hint(t, d = 6) { this.key.textContent = t; this.kt = d; }
  clear() { this.q.length = 0; this.st = this.kt = -1; this.pt = -1; this.sb.style.opacity = this.key.style.opacity = this.pl.style.opacity = 0; }
  step(dt, G) {
    const P = G.player, g = G.gun, s = this.r.style; this.h *= Math.exp(-dt * 1.4); this.v.style.opacity = Math.min(1, this.h + Math.max(0, .5 - P.hp / 100) * 1.1).toFixed(3); this.ht = Math.max(0, this.ht - dt * 5); this.hm.style.opacity = Math.min(1, this.ht).toFixed(3); this.hm.style.transform = `translate(-50%,-50%) scale(${(1.25 - Math.min(1, this.ht) * .25).toFixed(3)})`;
    const a = g ? g.aimK : 0, w = 7 + Math.min(16, P.speed * 1.5 + (g ? g.fire.value * 9 : 0)); this.sp += (w - this.sp) * Math.min(1, dt * 18); this.x.style.setProperty('--g', this.sp.toFixed(1) + 'px'); this.x.style.opacity = G.play ? ((1 - a) * (g?.rl >= 0 ? .25 : .9)).toFixed(3) : 0;
    if (this.pt >= 0) { this.pt += dt; const o = Math.min(1, this.pt / .9) * Math.min(1, Math.max(0, 5 - this.pt)); this.pl.style.opacity = o.toFixed(3); this.pn.style.letterSpacing = (.30 + Math.min(1, this.pt / 5) * .07).toFixed(3) + 'em'; if (this.pt > 5) this.pt = -1; }
    if (this.st < 0 && this.q.length) { const [t, d] = this.q.shift(); this.sb.textContent = t; this.st = 0; this.sd = d; G.sound?.voice(t); } if (this.st >= 0) { this.st += dt; this.sb.style.opacity = (Math.min(1, this.st / .25) * Math.min(1, Math.max(0, (this.sd - this.st) / .3))).toFixed(3); if (this.st > this.sd) this.st = -1; }
    if (this.kt > 0) { this.kt -= dt; this.key.style.opacity = Math.min(1, this.kt * 2).toFixed(3); }
  }
}
