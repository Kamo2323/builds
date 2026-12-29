// What this computer can take. One place decides (decide() before anything is loaded, src/frame/pace.js during play), every part only reads it.
//   L.film   film setting: everything at its best, today's files and sizes. Nothing below may change a film picture.
//   L.mem    0 all of the playing setting, 1 about half, 2 the least (8 GB that the graphics chip shares with everything, his MacBook). Set once, before the first file: size of pictures, shadow rings, number of sprigs, lists.
//   L.step   0 best ... 6 cheapest: how much the graphics card does per picture. Changes during play, so a change must not build a shader, a texture or a big buffer, only numbers and what is switched on.
//   L.fine   points of the middle picture for each point of the page (src/frame/grow.js): smoothing over time, blur, glow and colours are made at this size, from there it goes to the canvas in one step. &fine=1
//   L.slow   1 while pictures come at an even 30 or 40.
//   L.once   1 on Apple GPUs and full-memory PCs: the sun is worked out once for every point before the main pass (src/light/once.js). &everytime turns it off
//   L.cpu    0 to 3: how much the processor is spared, whatever the step. From 1 on the columns that cost mainly processor (HANDS) are taken from a later row. A weak processor beside a good card keeps its sharp picture this way.
//   L.c      the row in use. Read it every picture (L.c.leaf), or L.on(f) to be called after a change.
//   L.wild   what grows wild beside the lap and the hills at the horizon (src/world/wild-web.js): share of the list, the largest first, 0 nothing. Fixed before loading. &wild=0 to 1
//   L.own    playing with our own enlarger (src/frame/grow.js). &lib: with the one from the library, as until noon of 25 December.
//   L.less   what may look a little simpler for more room, all off unless asked for: &less=ivy,towers,paint,water,blur (any of them, docs/speed.md has the gain of each on the M2).
//   L.dense  points of the canvas for each point of the page: all the screen has (2 on a Retina screen). Fixed before the first picture. Neither the inner picture (page size / L.c.ratio) nor the middle one grow with it.
//   L.most   points of the canvas at the most.
// In the address: &mem=2, &step=4, &cpu=1 and &dense=1.5 fix them, &as=mac is mem and step as on his MacBook (for tests on the PC).
const Q = new URLSearchParams(typeof location === 'undefined' ? '' : location.search), num = (k, most) => Q.has(k) ? Math.max(0, Math.min(most, +Q.get(k) || 0)) : null;
// ratio: inner picture that many times smaller per side · leaf: a sprig on walls and ground gets its next simpler shape that many times earlier (never tree crowns, redwood needles turn into plates) · wall: sprigs on flower walls do not get coarser with a smaller inner picture, up to so many times (1: they do) · ivy: leaves on towers are taken from a list that many times finer than their size asks (1: not), 1.5 costs .2 to .4 ms here · towers: the same for towers and what grows on them · rings: a sun ring is drawn again after so many pictures at the latest (sooner when the camera has left its middle, one ring a picture) · moving: the sun's picture of the car and of her every so many, in between it is carried along · shade: the same as rings for the three rings of leaf shade, 0 never · mirror: water mirror every so many pictures (from a road over it), 0 only sky and far things · nets: light nets under water every so many pictures · cube: one face of the car's mirror every so many pictures · rays: traced reflections on the paint
// Blur, glow, air, contact shade and local light stay on at every step: together under 1 ms here and they carry the look (measured 25 December, research/night/measure.md)
// What a column gives back to the card at step 4 of the Mac level (5.5 ms, mean of six places, 25 December): ratio 1.6 to 1.8 .5 ms, to 2.1 .9 ms · rays .35 · towers 1.6 to 2.3 .14 · shade off .10 · rings, two rows further .13 · cube .05 · mirror off .03 to .04 · nets, moving, leaf .01 each.
// At step 2 (6.9 ms, three places, 25 December noon, tools/speed/columns.js): ratio 1.3 to 1.5 .62 ms, to 1.2 costs .36 · rays .42 · ivy 2.2 to 1.5 .27 · shade off .24 · nets, mirror, cube about .1 · towers 1.1 to 1.8 .13, to .77 nothing (.02) · leaf nothing.
// towers is 1 / ratio on the good steps: the far towers keep the shape and the colour of step 0 however small the inner picture is. With 1.1 a tower lost its relief and another turned from sandstone to grey at step 2 (shots/macview/new-60-stand-n125s2.png beside -n125t.png)
// Below the floor (step 3 on) size is the LAST thing to go: first the traced reflections (from behind they show in the door mirrors only), the finest leaves on the towers and every second picture of the leaf shade and shadow rings, at the size of step 2. Then the size, at the end the towers. Mirror, leaf shade, light nets and shadows cost the card nearly nothing, carry the look and stay as they are from step 4 on. They cost the processor (a water mirror 2 ms in its picture), so only L.cpu takes them away
const HANDS = [
  { rings: [2, 3, 6, 20, 90],   moving: 1, shade: [1, 3, 40],  mirror: 7,  nets: 1, cube: 1 },
  { rings: [2, 4, 8, 24, 90],   moving: 1, shade: [1, 3, 60],  mirror: 9,  nets: 1, cube: 2 },
  { rings: [3, 5, 10, 30, 120], moving: 2, shade: [2, 4, 90],  mirror: 11, nets: 2, cube: 2 },
  { rings: [3, 6, 12, 40, 120], moving: 2, shade: [2, 6, 120], mirror: 13, nets: 2, cube: 3 },
  { rings: [4, 8, 16, 40, 160], moving: 2, shade: [3, 8, 160], mirror: 0,  nets: 3, cube: 4 },
  { rings: [6, 9, 20, 60, 200], moving: 3, shade: [0, 8, 200], mirror: 0,  nets: 4, cube: 6 }];
const CARD = [
  { ratio: 1,    leaf: 1,   wall: 1,   ivy: 2.2, towers: 1,   rays: 1 },
  { ratio: 1.2,  leaf: 1,   wall: 9,   ivy: 2.2, towers: .83, rays: 1 },
  { ratio: 1.3,  leaf: 1,   wall: 9,   ivy: 2.2, towers: .77, rays: 1 }, // FLOOR in autoscale.js: down to here it is a good picture. Below it only when an even 30 does not hold either, or with "Quicker" in the pause menu
  { ratio: 1.3,  leaf: 1.1, wall: 9,   ivy: 1.5, towers: .77, rays: 0 },
  { ratio: 1.45, leaf: 1.2, wall: 9,   ivy: 1.4, towers: .8,  rays: 0 },
  { ratio: 1.65, leaf: 1.4, wall: 9,   ivy: 1.2, towers: 1.1, rays: 0 },
  { ratio: 2.1,  leaf: 1.8, wall: 1,   ivy: 1,   towers: 2.3, rays: 0 }];
// OF: which row of HANDS a step has, BY: from which one on with the processor spared by 0 to 3
const OF = [0, 0, 1, 3, 3, 3, 3], BY = [0, 2, 4, 5]; export const STEPS = CARD.map((c, i) => ({ ...c, ...HANDS[OF[i]] }));
// at an even 30 (L.slow) there are half as many pictures in a second, so what comes every so many pictures comes twice as often: mirror, shadows and nets stay as fresh as at 60
const half = x => Array.isArray(x) ? x.map(half) : x && Math.max(1, Math.ceil(x / 2)), SLOW = HANDS.map(h => Object.fromEntries(Object.entries(h).map(([k, v]) => [k, half(v)])));
const ONE = HANDS.map((h, i) => ({ ...SLOW[i], rings: h.rings, shade: [SLOW[i].shade[0], ...h.shade.slice(1)] }));
// &less: visible, so never on by itself. ivy: leaves on towers half as fine · towers: far towers a form simpler · paint: no traced reflections on the car · water: only sky and far things in the water · blur: view.js
const LESS = (Q.get('less') || '').split(',').filter(Boolean), simpler = c => ({ ...c, ...(LESS.includes('ivy') && { ivy: Math.max(1, c.ivy / 2) }), ...(LESS.includes('towers') && { towers: c.towers * 1.5 }), ...(LESS.includes('paint') && { rays: 0 }), ...(LESS.includes('water') && { mirror: 0 }) });
// every row there can be, made once: L.c changes while somebody plays
// (below the floor the shadow rings and the leaf shade do not: they hold what stands still, nobody sees when they are drawn)
const ROWS = [HANDS, SLOW, ONE].map(H => BY.map(b => CARD.map((c, i) => { const h = Math.max(OF[i], b); return simpler({ ...c, ...H[h], ...(i > 2 ? { rings: HANDS[h].rings, shade: HANDS[h].shade } : {}) }); })));
const FILM = { ...STEPS[0], film: true }, heard = new Set();
export const L = { film: Q.has('film'), laptop: false, light: false, quick: false, mem: 0, step: 0, cpu: 0, slow: 0, one: 0, once: 0, dense: 1, fine: 1.25, own: !Q.has('film') && !Q.has('lib') && (Q.get('up') === 'own' || Q.get('as') === 'mac' || (globalThis.devicePixelRatio || 1) > 1), most: 2560 * 1440, fixed: false, wild: 1, less: LESS, who: {}, get c() { return L.film ? FILM : ROWS[L.slow && L.one ? 2 : L.slow][L.cpu][L.step]; }, on(f) { heard.add(f); f(L.c); return () => heard.delete(f); } };
export const FORCED = { mem: num('mem', 2) ?? (Q.get('as') === 'mac' ? 2 : null), step: num('step', STEPS.length - 1) ?? (Q.get('as') === 'mac' ? 1 : null), cpu: num('cpu', BY.length - 1), dense: num('dense', 2), fine: num('fine', 2) };
export const setStep = n => { n = Math.max(0, Math.min(STEPS.length - 1, n)); if (L.film || n === L.step) return; L.step = n; for (const f of heard) f(L.c); };
export const setSlow = on => { on = on ? 1 : 0; if (L.film || on === L.slow) return; L.slow = on; for (const f of heard) f(L.c); };
export const setCpu = n => { n = Math.max(0, Math.min(BY.length - 1, n)); if (L.film || n === L.cpu) return; L.cpu = n; for (const f of heard) f(L.c); };
// gb: what Chrome says (since 146: 2, 4, 8, 16 or 32, before that 8 for everything larger, Safari and Firefox nothing). Apple and Intel chips share the computer's memory with the graphics. fell: how often the graphics chip gave up in this tab (sessionStorage gr-fell, src/game/main.js)
export const memFor = ({ gb = 0, chrome = 0, vendor = '', fell = 0 } = {}) => { if (gb === 8 && chrome && chrome < 146) gb = 0; const own = /nvidia/i.test(vendor), apple = /apple/i.test(vendor), n = gb ? gb <= 4 ? 2 : gb <= 8 ? own ? 1 : 2 : gb <= 16 && !own ? 1 : 0 : own ? 0 : apple ? 2 : 1; return Math.min(2, Math.max(n, fell)); };
// Retina: more points on the canvas, the inner picture stays. Edges and lines get cleaner, 1.25 costs .5 ms and 1.5 costs 1 ms on this PC (M, shots/lightb-dense-60.jpg)
const DENSE = [1.5, 1.25, 1.25], OWN = 2; // the first three: with &lib
// A full, plugged-in battery looks just like a desktop in some browsers.
// Use the screen, never the game window, so resizing a desktop tab cannot opt it in.
export function laptopScreen(info, screen, dpr) {
  const name = [info?.vendor, info?.architecture, info?.description].join(' ');
  if (/\b(laptop|notebook|mobile|macbook)\b/i.test(name)) return true;
  if (!screen?.width || !screen?.height || dpr <= 1) return false;
  const w = Math.max(screen.width, screen.height), h = Math.min(screen.width, screen.height);
  return w <= 1800 && h <= 1200 && (/apple|intel|iris|radeon.*graphics/i.test(name) || w <= 1600);
}
export async function batteryPresent(nav) {
  if (!nav?.getBattery) return false;
  try {
    const b = await Promise.race([nav.getBattery(), new Promise(ok => setTimeout(ok, 120))]);
    return !!b && (!b.charging || b.level < 1);
  } catch { return false; }
}
export const LAPTOP_STEP = 4;
export function decide(info, battery = false) {
  let fell = 0; try { fell = +sessionStorage.getItem('gr-fell') || 0; } catch {}
  L.who = { gb: globalThis.navigator?.deviceMemory, chrome: +(/Chrom(?:e|ium)\/(\d+)/.exec(globalThis.navigator?.userAgent || '')?.[1] || 0), vendor: info?.vendor || '', chip: info?.architecture || '', fell };
  L.one = !L.film && (Q.get('as') === 'mac' || (/apple/i.test(L.who.vendor) && /^Mac/.test(globalThis.navigator?.platform || ''))) ? 1 : 0;
  if (L.film) return L;
  if (Q.has('slow')) L.slow = 1;
  let choice;
  try { choice = localStorage.getItem('gr-quick'); } catch {}
  const auto = !Q.has('as') && !Q.has('hold') && FORCED.mem === null && FORCED.step === null;
  L.laptop = Q.has('laptop') ? Q.get('laptop') !== '0' : auto && (battery || laptopScreen(info, globalThis.screen, globalThis.devicePixelRatio || 1));
  L.quick = choice == null ? L.laptop : choice === '1';
  L.light = L.laptop && L.quick;
  L.mem = FORCED.mem ?? (L.light ? 2 : memFor(L.who));
  // The extra normal channels and sunlight texture cost 12 bytes per inner pixel.
  L.once = (L.one || L.mem === 0) && !Q.has('everytime') ? 1 : 0;
  L.fixed = FORCED.step !== null && !(Q.has('pace') && !Q.has('step')); /* &as=mac&pace: his level with the chooser on */ L.step = FORCED.step ?? [0, 1, 1][L.mem]; /* a good picture from the first moment, the chooser measures at this step and goes on from there */ L.cpu = FORCED.cpu ?? 0; L.wild = num('wild', 1) ?? [1, .8, .6][L.mem]; L.dense = FORCED.dense !== null ? Math.max(1, FORCED.dense) : Math.min(L.own ? OWN : DENSE[L.mem], Math.max(1, globalThis.devicePixelRatio || 1)); if (L.own) L.most = 3840 * 2160;
  L.fine = FORCED.fine ?? (L.light ? 1 : 1.25);
  if (L.light) {
    L.step = FORCED.step ?? LAPTOP_STEP;
    L.cpu = FORCED.cpu ?? 1;
    if (FORCED.dense === null) L.dense = Math.min(L.dense, 1.25);
    L.most = 1920 * 1080;
  }
  return L;
}
