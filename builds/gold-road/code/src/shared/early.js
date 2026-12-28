// The shaders of a start are known before the game knows them: tools/pack/shaders.mjs writes down every shader this level asks for (public/shaders/mem<0..2>.json), and the driver gets that list as soon as the graphics card answers, while the files are still arriving. A first start on a MacBook spends more time in the driver than on the line, so both run side by side.
// When the game later asks for the same shader (same text, same formats, letter by letter) it gets the finished one, or waits for the one on its way. What is not in the list, or differs, is made as always, so an old list costs time and never a wrong picture. docs/start.md
// It is also the one gate to the driver during a start: never more than `most` at a time, whoever asks, and what the game waits for goes first. A shader being made needs up to 100 MB in Chrome's graphics process.
//   const E = early(device, { url, most })    straight after the device is there, before any part makes a shader. most: how many the driver gets at once
//   E.count   { list, made, hits, late: asked for while on its way, misses, peak: at once, ms: when the last one was finished }, E.missed: names
//   E.end()   after the start: lets go of everything and opens the gate
//   E.log     with record: every shader that was asked for, in order, for the tool. E.texts: their texts
const J = JSON.stringify;
export function early(d, { url = null, most = 6, record = false } = {}) {
  const real = {}; for (const k of ['createShaderModule', 'createBindGroupLayout', 'createPipelineLayout', 'createRenderPipeline', 'createRenderPipelineAsync', 'createComputePipeline', 'createComputePipelineAsync']) real[k] = d[k].bind(d);
  const ids = new Map(), mods = new Map(), need = new Map(), code = new WeakMap(), sets = new WeakMap(), lay = new WeakMap(), have = new Map(), queue = [], first = [], t0 = performance.now(), n = { list: 0, made: 0, hits: 0, late: 0, misses: 0, peak: 0, ms: 0 }, E = { count: n, log: record ? [] : null, texts: record ? [] : null, missed: [] }; let running = 0, over = false;
  const id = text => { let i = ids.get(text); if (i === undefined) { ids.set(text, i = ids.size); if (record) E.texts.push(text); } return i; };
  // Whoever makes a shader text gets a stand-in. The real one is read by Chrome when a pipeline needs it and thrown away when no pipeline of the list needs it any more: read, 300 texts take a lot of memory
  class Text { constructor(text, label) { this.label = label || ''; code.set(this, [id(text), text]); } getCompilationInfo() { const [i, text] = code.get(this); return need.has(i) ? Promise.resolve({ messages: [] }) : real.createShaderModule({ code: text, label: this.label }).getCompilationInfo(); } }
  const take = (i, text, label) => { let m = mods.get(i); if (!m) mods.set(i, m = { n: 0, module: real.createShaderModule({ code: text, label }) }); m.n++; return m.module; }, drop = i => { const m = mods.get(i); if (m && --m.n < 1 && !(need.get(i) > 0)) mods.delete(i); };
  const stages = q => q.compute ? [q.compute] : [q.vertex, q.fragment].filter(Boolean);
  // the same order with real modules in it, and what to let go of afterwards.
  const whole = q => { const o = { ...q }, used = []; for (const k of ['compute', 'vertex', 'fragment']) if (q[k]) { const c = code.get(q[k].module); if (c) { o[k] = { ...q[k], module: over ? real.createShaderModule({ code: c[1], label: q[k].module.label }) : take(c[0], c[1], q[k].module.label) }; if (!over) used.push(c[0]); } } return [o, () => { for (const i of used) drop(i); }]; };
  // what makes two pipelines the same: texts, how the inputs lie, everything else but the name
  const rest = q => J(q.compute ? { compute: { entryPoint: q.compute.entryPoint, constants: q.compute.constants } } : { vertex: { entryPoint: q.vertex.entryPoint, constants: q.vertex.constants, buffers: q.vertex.buffers }, fragment: q.fragment ? { entryPoint: q.fragment.entryPoint, constants: q.fragment.constants, targets: q.fragment.targets } : undefined, primitive: q.primitive, depthStencil: q.depthStencil, multisample: q.multisample });
  const parts = q => q.compute ? [code.get(q.compute.module)?.[0]] : [code.get(q.vertex.module)?.[0], q.fragment ? code.get(q.fragment.module)?.[0] : -1], key = (t, l, r) => t.join() + '\n' + l + '\n' + r;
  // the gate: first what somebody waits for, then the list
  const next = () => { while (running < most) { const f = first.shift() || (over ? null : queue.shift()); if (!f) return; const go = f.go || (() => build(f)); running++; n.peak = Math.max(n.peak, running); go().catch(() => {}).finally(() => { running--; next(); }); } };
  const line = f => new Promise((ok, no) => { first.push({ go: () => { const p = f(); p.then(ok, no); return p; } }); next(); });
  function build(e) {                                                          // one of the list goes to the driver
    const make = () => { const q = JSON.parse(e.rest); q.label = e.label; q.layout = e.layout[0] !== '[' ? e.layout : real.createPipelineLayout({ bindGroupLayouts: JSON.parse(e.layout).map(x => real.createBindGroupLayout({ entries: x })) }); const l = stages(q), used = e.texts.map((t, k) => { if (!t) return -1; const i = id(t); need.set(i, need.get(i) - 1); l[k].module = take(i, t, e.label); return i; }); e.texts = null;
      return real[q.compute ? 'createComputePipelineAsync' : 'createRenderPipelineAsync'](q).then(p => { e.done = p; n.made++; n.ms = Math.round(performance.now() - t0); return p; }).finally(() => { for (const i of used) if (i >= 0) drop(i); }); };
    const p = new Promise((ok, no) => { try { make().then(ok, no); } catch (x) { no(x); } }); e.p ||= p; return p;
  }
  const ask = (q, now) => {
    const t = parts(q), l = typeof q.layout === 'string' ? q.layout : lay.get(q.layout), r = rest(q); if (!l || t.includes(undefined)) return null; E.log?.push([q.label || '', t, l, r]);
    const e = have.get(key(t, l, r)); if (!e) { if (n.list) { n.misses++; if (E.missed.length < 60) E.missed.push(q.label || 'no name'); if (n.misses > 24 && n.misses > n.hits * 2) queue.length = 0; } return null; }      // a list of another version: the rest of it would only be in the way
    n.hits++; if (e.done) return now ? e.done : e.p; n.late++; if (now) return null; const i = queue.indexOf(e); if (i >= 0) { queue.splice(i, 1); e.p = line(() => build(e)); } return e.p;
  };
  d.createShaderModule = q => new Text(q.code, q.label); d.createBindGroupLayout = q => { const b = real.createBindGroupLayout(q); sets.set(b, J([...q.entries])); return b; };
  d.createPipelineLayout = q => { const l = real.createPipelineLayout(q), s = [...q.bindGroupLayouts].map(b => sets.get(b)); if (!s.includes(undefined)) lay.set(l, '[' + s.join() + ']'); return l; };
  // slow: everything is copied at once, three.js uses one object for all its orders and empties it as soon as the call is back
  const plain = (c, q) => { const [o, done] = whole(q); try { return real[c](o); } finally { done(); } }, slow = (a, q) => { const c = { ...JSON.parse(rest(q)), label: q.label, layout: q.layout }; for (const k of ['compute', 'vertex', 'fragment']) if (q[k]) c[k].module = q[k].module; return () => { const [o, done] = whole(c); return real[a](o).finally(done); }; };
  for (const k of ['Render', 'Compute']) { const c = `create${k}Pipeline`, a = c + 'Async'; d[c] = q => ask(q, true) || plain(c, q); d[a] = q => ask(q, false) || line(slow(a, q)); }
  if (url) E.ready = fetch(url).then(r => r.ok ? r.json() : null).then(L => { if (!L || over) return; for (const [label, t, l, r] of L.pipes) { const texts = t.map(i => i < 0 ? '' : L.texts[i]), is = texts.map(x => x ? id(x) : -1), e = { label, texts, layout: L.layouts[l], rest: L.rests[r], p: null, done: null }; for (const i of is) if (i >= 0) need.set(i, (need.get(i) || 0) + 1); have.set(key(is, e.layout, e.rest), e); queue.push(e); } n.list = queue.length; next(); }).catch(e => console.warn('shaders ahead: ' + (e?.message || e)));
  // Stand-ins that somebody kept go on working, so the pipeline calls stay ours, but nothing waits in line any more
  E.end = () => { over = true; queue.length = 0; mods.clear(); need.clear(); have.clear(); ids.clear(); for (const k of ['createShaderModule', 'createBindGroupLayout', 'createPipelineLayout']) delete d[k]; for (const k of ['Render', 'Compute']) { const c = `create${k}Pipeline`, a = c + 'Async'; d[c] = q => real[c](whole(q)[0]); d[a] = q => real[a](whole(q)[0]); } return n; };
  return E;
}
