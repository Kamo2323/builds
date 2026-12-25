// three does a lot of thinking per object and picture: about 25 microseconds of comparing keys, looking things up and sending the same numbers again.
// lean() keeps three's own way for the first pictures of every object and then remembers what is left to do. Pictures are the same, checked by ?check.
import { renderGroup } from 'three/tsl';
import { NodeUpdateType } from 'three/webgpu';
import { T, U } from './env.js';
// numbers that are the same for everything in a picture (time, light, fog) go into the one buffer per pass that also holds the camera, instead of into every object's own buffer
export const share = l => { for (const u of l) u.setGroup(renderGroup); }; share([T, ...Object.values(U)]);
// marks everything below o as still, except what lies below one of no
export const rest = (o, no = []) => { if (no.includes(o)) return; if (o.isMesh) o.still = []; for (const c of o.children) rest(c, no); };
// Bones that nobody moved since the picture before are not worked out and sent again. o.posed must go up whenever somebody moves them. three has already asked for the old bones to be sent when it calls update, that is taken back from the second still picture on
export const calm = (sk, o) => { const up = sk.update; let was = -1, sent = null, old = 0; sk.update = function () { if (was !== o.posed) { was = o.posed; sent = null; return up.call(this); } const p = this.previousBoneTexture; if (p && sent === p) p.version = old; else if (p) { sent = p; old = p.version; } }; }; // sent: that picture itself, three makes it later than the first bones
let age = 0; export const fresh = () => { age++; }; // something behind the renderer's back has changed: every object goes the long way once
// An object with o.still never changes for the card: same place, same numbers, same pictures. o.still is the list of its buffers that do change (lists of visible plants)
export function lean(r) {
  const B = r._bindings, N = r._nodes, G = r._geometries, A = r._attributes, X = r._textures, P = r._pipelines, be = r.backend; if (!B?.getForRender) return;
  // three notes for every number it sends to the graphics card which bytes changed, in a Set per object that it empties and refills
  // every picture. That made 6 MB of garbage a second, and cleaning it up showed as a stutter every ten seconds. The buffers
  // are a few hundred bytes each, so they are sent whole instead: fewer calls and nothing to clean.
  const f = B.getForRender; B.getForRender = function (o) { const l = f.call(this, o); for (const g of l) for (const u of g.bindings) if (u.isUniformsGroup) { let p = u; while (p && !Object.hasOwn(p, 'addUniformUpdateRange')) p = Object.getPrototypeOf(p); if (p) p.addUniformUpdateRange = () => {}; delete B.getForRender; return l; } return l; };
  // plants of one family share a shadow shader, see join() in flora.js
  const sn = r._getShadowNodes; if (sn) r._getShadowNodes = function (m) { return sn.call(this, m._twin || m); };
  const long = r._renderObjectDirect; if (!long || !N || !G || !A || !X || !P || new URLSearchParams(location.search).has('long')) return; const check = new URLSearchParams(location.search).has('check');
  for (const k of ['createTexture', 'createDefaultTexture', 'destroyTexture', 'destroyAttribute', 'destroyUniformBuffer']) { const was = be[k]; be[k] = function (...a) { age++; return was.apply(this, a); }; } // a new picture or buffer: the groups that point to the old one are made again
  const learn = (o, m, src, scene, cam, lights, ctx, clip) => {
    const ro = r._objects.get(o, m, scene, cam, lights, ctx, clip, null); if (!P.isReady(ro)) return; const st = ro.getNodeBuilderState(), e = { ro, age, m, v: m.version, src, sv: src ? src.version : 0, lights, geo: o.geometry, rs: o.receiveShadow, cn: r.contextNode, before: st.updateBeforeNodes.length > 0, after: st.updateAfterNodes.length > 0, obj: [], pass: [], both: [], own: [], shared: [], pics: [], bufs: null, next: null };
    for (const n of st.updateNodes) (n.getUpdateType() === NodeUpdateType.OBJECT ? e.obj : e.pass).push(n);
    e.both = e.obj.filter(n => Object.values(n).some(u => u?.isUniformNode && u.groupNode?.shared)); // asked per object, but it also sets shared numbers: velocity keeps the camera of the picture before. Must run before the shared buffer is sent
    for (const g of ro.getBindings()) for (const b of g.bindings) if (b.isUniformBuffer) { if (!b.isUniformsGroup) return; (b.groupNode.shared ? e.shared : e.own).push(b); } else if (b.isSampledTexture || b.isSampler) { if (X.get(b.texture).isDefaultTexture || b.isSampledTexture && b.texture.isStorageTexture) return; e.pics.push(b); } else if (!b.isStorageBuffer) return;
    e.bufs = [...new Set([...ro.getAttributes().map(a => be.getBufferAttribute(a)), ...ro.getBindings().flatMap(g => g.bindings.filter(b => b.isStorageBuffer).map(b => b.attribute)), ro.getIndex(), ro.getIndirect()])].filter(a => a).map(a => [a, A.get(a)]); e.still = o.still?.map(a => [a, A.get(a)]); const l = o._lean ||= new Map(); let a = l.get(ctx), n = 0; if (a && a.m !== m) { while (a.next && a.next.m !== m && n++ < 12) a = a.next; e.next = a.next && a.next.m === m ? a.next.next : null; a.next = e; } else { e.next = a ? a.next : null; l.set(ctx, e); } // both nearer shadow rings and all bloom steps count as one context, with a material each
  };
  const bufs = l => { for (let i = 0; i < l.length; i++) { const a = l[i][0], d = l[i][1]; if (d.version < a.version) { be.updateAttribute(a); d.version = a.version; } } }; // only lists that changed are sent
  const pics = l => { for (let i = 0; i < l.length; i++) { const b = l[i], t = b.texture; if (b.textureNode && b.textureNode.value !== t) return false; if (b.version !== t.version) { if (b.isSampledTexture ? X.updateTexture(t) !== b.generation : X.updateSampler(b) !== b.samplerKey) return false; b.version = t.version; } } return true; };
  r._renderObjectDirect = function (o, m, scene, cam, lights, group, clip, pass) {
    const ctx = this._currentRenderContext, src = this._currentSourceMaterial, plain = !pass && !group && this._currentRenderBundle === null; let e = plain ? o._lean?.get(ctx) : undefined; while (e && e.m !== m) e = e.next;
    if (e && e.age === age && e.v === m.version && e.src === src && (src === null || e.sv === src.version) && e.lights === lights && e.geo === o.geometry && e.rs === o.receiveShadow && e.cn === this.contextNode) {
      const ro = e.ro; ro.camera = cam; ro.drawRange = o.geometry.drawRange; ro.group = null; if (e.before) { N.updateBefore(ro); if (e.age !== age) return long.call(this, o, m, scene, cam, lights, group, clip, pass); }
      const nf = N.getNodeFrameForRender(ro), id = nf.renderId; let k = 0; for (const b of e.shared) if (b._pass !== id) { if (!k++) { for (const n of e.pass) nf.updateNode(n); for (const n of e.both) nf.updateNode(n); } b._pass = id; /* the pass it was filled for */ if (b.update()) be.updateBinding(b); }
      if (e.still) { bufs(e.still); if (check) prove(e, nf, o); } else { for (let i = 0; i < e.obj.length; i++) nf.updateNode(e.obj[i]); for (let i = 0; i < e.own.length; i++) { const b = e.own[i]; if (b.update()) be.updateBinding(b); } if (check) shared(e, o); bufs(e.bufs); if (!pics(e.pics)) return long.call(this, o, m, scene, cam, lights, group, clip, pass); }
      be.draw(ro, this.info); if (e.after) N.updateAfter(ro); return;
    }
    long.call(this, o, m, scene, cam, lights, group, clip, pass); if (plain) { const n = o._long = (o._long || 0) + 1; if (n > 3) learn(o, m, src, scene, cam, lights, ctx, clip); }
  };
  // ?check: does everything for the still ones as well and says when a number or a picture had changed after all
  const told = new Set(), tell = (o, what) => { const k = (o.name || o.parent?.name || o.type) + ' ' + what; if (!told.has(k)) { told.add(k); (globalThis.LEAN ||= []).push(k); console.error('NOT STILL', k); } };
  const shared = (e, o) => { for (const b of e.shared) if (b.update()) tell(o, e.m.name + ' shared numbers sent too early'); };
  const prove = (e, nf, o) => { for (const n of e.obj) nf.updateNode(n); shared(e, o); for (const b of e.own) { const was = b.uniforms.map(u => String(u.getValue()?.toArray?.() ?? u.getValue())); if (b.update()) { be.updateBinding(b); tell(o, e.m.name + ' ' + b.uniforms.map((u, i) => (b._was?.[i] !== was[i] ? u.name + ' ' + (u.nodeUniform?.node?.updateType || 'plain') + ' ' + was[i]?.slice(0, 60) : '')).filter(q => q).join('; ')); } b._was = was; } for (const [a, d] of e.bufs) if (d.version < a.version) tell(o, 'buffer ' + (a.name || a.array.length)); for (const b of e.pics) if (!pics([b])) tell(o, e.m.name + ' ' + o.material.name + ' picture ' + b.name + ' ' + (b.isSampledTexture ? 'texture' : 'sampler') + ' has ' + (b.texture?.name || b.texture?.id) + ' ' + b.version + '/' + b.texture?.version + ' wants ' + (b.textureNode?.value?.name || b.textureNode?.value?.id)); };
}
