// THE GAMEPAD VIBRATES with the work of the bike: one firm push when a landing fits, two and a rattle when it does not, a fine buzz while the rear tyre slides, hardly anything from the engine, nothing in the air.
// Only for a player who holds the pad. Never in the film. Browsers differ: playEffect (Chrome, Edge, Safari), pulse (Firefox), nothing at all: then it stays quiet and throws nothing.
// me.on = false switches it off. Calls are limited to 12 in any second: all sources are summed into one strength for each motor, and an edge (a blow, slide on, slide off) may go first.
const clamp = (x,a,b) => x < a ? a : x > b ? b : x, HOLD = .1, LAST = .14
export async function build(ctx) {
  if (ctx.film) return {}
  let now = 0, used = -99, hits = [], calls = [], was = [0, 0], slid = false, edge = false
  const me = {on:true, out:was, calls:0}, pads = () => { try { return [...(globalThis.navigator?.getGamepads?.() || [])].filter(g => g && g.connected !== false) } catch { return [] } }
  const held = g => (g.buttons || []).some(b => (b?.value || 0) > .1) || (g.axes || []).some(a => Math.abs(a) > .25)
  const hit = (at,len,strong,weak) => hits.push({a:now+at, b:now+at+len, strong, weak, begun:false})
  const play = (g,s,w) => { try {
    const A = g.vibrationActuator, p = A?.playEffect ? A.playEffect('dual-rumble', {startDelay:0, duration:s+w > 0 ? LAST*1000 : 1, strongMagnitude:s, weakMagnitude:w}) : (A?.pulse ? A : g.hapticActuators?.[0])?.pulse?.(clamp(Math.max(s, w*.7), 0, 1), s+w > 0 ? LAST*1000 : 1); p?.catch?.(() => {}) } catch {} }
  const what = {
    land: e => { const h = clamp((e.v || 3)/8, .15, 1), q = clamp(e.q ?? .85, 0, 1), bad = clamp((.7-q)/.45, 0, 1), two = .05+clamp(Math.abs(e.p || .2)*.3, .03, .1); hit(0, .12-.05*bad, (.45+.55*h)*(1-.35*bad), .15+.2*h); if (bad > .1) { hit(two, .12, bad*(.6+.4*h), .7*bad); hit(two+.12, .28*bad, .18*bad, .75*bad) } },
    takeoff: e => { if (e.hop > .15) hit(0, .07, .40*e.hop, .45*e.hop) },
    grip: e => hit(0, .05, .22, .12), crash: () => { hit(0, .22, 1, 1); hit(.22, .35, .55, .5) }
  }
  me.update = (_,dt,r,real) => { try {
    now += real ?? dt; const g = pads().find(held) || (now-used < 8 ? pads()[0] : null); if (g && held(g)) used = now
    if (!g || !me.on || ctx.ride?.auto || now-used > 8) { hits.length = 0; slid = false; if (g && was[0]+was[1] > 0) { play(g, 0, 0); was = me.out = [0, 0] } return }
    for (const e of r.ev || []) what[e.type]?.(e)
    let s = 0, w = 0; for (const h of hits) if (now >= h.a) { const k = 1-.55*clamp((now-h.a)/(h.b-h.a), 0, 1); if (!h.begun) { h.begun = true; edge = true } s = Math.max(s, h.strong*k); w = Math.max(w, h.weak*k) } hits = hits.filter(h => now < h.b)
    if (r.mode === 'play' && !r.air) { const on = (r.slide || 0) > (slid ? .8 : 1.2), lock = r.lock || 0, load = clamp(r.load ?? r.throttle ?? 0, 0, 1); if (on !== slid) { slid = on; edge = true } w = Math.max(w, .07*load+(on ? .16+.5*clamp((r.slide-1.2)/7, 0, 1) : 0), .45*(r.wob || 0), .10*(r.pre || 0)); s = Math.max(s, .20*lock*clamp(r.v/8, 0, 1), .22*(r.wob || 0)) } else slid = false
    s = clamp(s, 0, 1); w = clamp(w, 0, 1); if (s < .02) s = 0; if (w < .025) w = 0
    while (calls.length && now-calls[0] >= 1) calls.shift()
    const quiet = s+w === 0, stop = quiet && was[0]+was[1] > 0; if (calls.length >= 12 || quiet && !stop || !(edge || stop) && now-(calls.at(-1) ?? -9) < HOLD) return
    play(g, s, w); edge = false; was = me.out = [s, w]; calls.push(now); me.calls++ } catch {} }
  return me
}
