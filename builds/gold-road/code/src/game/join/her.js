// Her body and how it moves (bodies, her, movement). Two builders share this file: keep your half small and read it again before you change it.
import * as THREE from 'three/webgpu'; import { person } from '../her.js'; import { doll } from '../../pages/core-doll.js';
import { loadPerson, greyBody } from '../../bodies/rig.js'; import { create as looks } from '../../her/index.js'; // half of "her": the person { group, bone, rig, solve(), face, gaze() } and what she wears
import { create as movement } from '../../movement/index.js';                     // half of "movement": writes her bones, never her looks
export default { name: 'her', order: 120,
  async create(g) {
    if (g.q.has('oldmove')) { const h = await person(g.warn); g.scene.add(h.group); return h; }
    const her = await loadPerson('her'); her.group.name = 'her bones'; g.scene.add(her.group);
    const move = await g.add(movement, { her }), h = { group: her.group, name: 'her', person: her, move, get body() { return h.look?.group || her.group; } };      // group: her bones, to hide or place her. body: what is drawn, for whoever draws or lists her meshes. The shadows asked the bones for them until 25 December: her own sun picture was empty and an older one of her stood in the rings and shaded her back while she ran
    if (!g.q.has('greysuit')) { try { h.look = await g.add(looks, { person: her }); for (const k in her.mesh) if (her.mesh[k]) her.mesh[k].userData.cold = true; /* the grey body is never seen again: no shaders for it */ } catch (e) { g.warn('her looks', e); for (const k in her.mesh) if (her.mesh[k]) her.mesh[k].visible = true; if (!Object.keys(her.mesh).length) await greyBody(her).catch(e => g.warn('her grey body', e)); } }   // after the movement: her points follow the bones of this picture
    return h;
  },
  plain(g) { const d = doll(), u = d.update; g.scene.add(d.group); return { group: d.group, name: 'grey doll', update: (core, dt) => u(core.player, dt) }; },
  update(dt, g) { const h = g.part.her, c = g.core.camera; h.update?.(g.core, dt); const P = g.core.player; h.look?.water(P.state === 'swim' ? 1.5 : P.state === 'drive' ? 0 : P.mode === 'slide' && P.depth > .08 ? 1.25 : P.depth, dt); const seat = h.move?.seat, R = seat?.right || 0; h.look?.seat(P.state === 'drive' || !!seat && (seat.mode === 'in' && seat.t < 2.8 || seat.mode === 'out' && seat.t < 1.7), dt); const car = g.part.car; if (car?.door && car.open.r !== R) car.door('r', R); h.group.visible = !c.enabled || (c.close || 0) < .8; },
};
