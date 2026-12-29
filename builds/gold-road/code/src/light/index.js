// Light, sky and air for the whole game. docs/light.md says how other parts use it.
import * as THREE from 'three/webgpu'; import { uniform } from 'three/tsl';
import { makeSky } from './sky.js'; import { makePoints } from './points.js'; import { Shadows } from './shadows.js'; import { Leaves } from './leaves.js'; import { loadCell } from './cell.js'; import { Contact } from './contact.js'; import { Air } from './air.js'; import { Once } from './once.js'; import { crownAlong } from './nodes.js'; import { sized } from './wgsl.js'; import { L as LEVEL } from '../shared/level.js'; import { SkyShade } from './skyshade.js'; import { ShadeTrees } from './shade.js';
export async function create(ctx, { base = '/light/', points = 'corner', parts = {} } = {}) {
  sized(LEVEL.mem); const info = await (await fetch(base + points + '.json')).json(), sky = await makeSky(ctx, base), P = await makePoints(base + points, info, sky), group = new THREE.Group(); group.name = 'light';
  ctx.sun.color.setRGB(...info.suncolor); ctx.sun.intensity = info.sun; ctx.scene.remove(ctx.hemi); ctx.scene.background = null; ctx.scene.backgroundNode = sky.node; group.add(P.light);
  const shadows = new Shadows(ctx, parts.shadows), leaves = new Leaves(ctx); shadows.tints.push(leaves.tint); const view = ctx.view; if (view && LEVEL.once) shadows.pass = view.sunPass = new Once(ctx, shadows, leaves);
  const L = { name: 'light', group, info, sky, points: P, shadows, leaves, loadCell: (url, o) => loadCell(ctx, url, o), at: P.read, sunColour: uniform(new THREE.Vector3(...info.suncolor).multiplyScalar(info.sun)), sunAt: m => shadows.shade(m) };
  L.trees = new ShadeTrees(ctx, L);
  if (ctx.film && view) P.shade = L.skyShade = new SkyShade(ctx, L);
  if (!ctx.film) sky.cover = (p, d) => crownAlong(leaves.B, p, d, leaves.rings[1], leaves.rings[2]).mul(sky.free);
  // playing: a picture with a water mirror or a far ring of leaf shade in it is long enough already, the sun's rings wait for the next one
  const draw = () => { const busy = !ctx.film && (ctx.mirrored === ctx.frame || leaves.heavy()); shadows.draw(undefined, busy); leaves.draw(); L.skyShade?.draw(); }, dev = ctx.renderer.backend.device;
  if (view) {
    L.contact = await new Contact(ctx).init(); L.air = await new Air(ctx, L).init(); view.need.pre = true; view.ao = L.contact.node; const lone = f => { const e = dev.createCommandEncoder(); f.run(e); dev.queue.submit([e.finish()]); };
    await view.sunPass?.init();
    view.pre.push(v => { v._timed('sun shadows', draw); if (view.sunPass) lone(view.sunPass); if (L.contact.on.value) lone(L.contact); }); view.air.push(() => { if (L.air.on) lone(L.air); });
  }
  if (view) {   // the look: hot warm sun, little sky in the shade, clear air near, haze only far away
    const s = ctx.sun, k = L.skyShade, v = view.look; s.color.setRGB(1.08, .97, .84); s.intensity = 16; L.sunColour.value.set(1.08, .97, .84).multiplyScalar(16); sky.veil.value = .15; sky.bright.value = 1; L.air.clear = .0001; L.air.far = .0010; v.trim = -.08; v.adapt = .45; v.low = 1.25; v.high = .9;
    if (k) { k.sky.value = .36; k.cool.value.set(1, 1.22, 2); k.bounce.value = 1.4; k.leaf.value = .4; k.pale.value = .65; k.ground.value = 3; } else { P.open.value.multiply(new THREE.Vector3(.63, .63, .68)); P.below.value.multiplyScalar(.63); P.leaf.value = .48; P.seen.value = .3; }                 // playable: nothing tells it what stands before the sky, so the whole sky is dimmer. Until 25 December .30 and .35: shade on road and walls came out half as bright as in the film (docs/light.md)
  }
  ctx.again?.push(() => { shadows.count = leaves.count = 0; });
  L.update = () => { if (!view) draw(); };
  L.switches = { shadows(on) { shadows.on.value = on ? 1 : 0; }, leaves(on) { leaves.on.value = on ? 1 : 0; }, points(on) { P.gain.value = on ? 1 : 0; }, trees(on) { L.trees.group.visible = on; }, contact(on) { if (L.contact) L.contact.on.value = on ? 1 : 0; }, air(on) { if (L.air) L.air.on = on; } };
  L.dispose = () => { sky.dispose(); P.dispose(); shadows.dispose(); leaves.dispose(); }; return L;
}
