// The shapes of this package are packed (see unpack.js). This puts itself before fetch: who asks for one of these files gets it unpacked, everything else goes its usual way.
(() => {
  const L = new Set(["bigtree/bloom.bin","bigtree/twigs.bin","bigtree/wood.bin","bike/bike.bin","bike/light.bin","far/cone.bin","far/hills.raw","petals/carpet.bin","plants/places.bin","rider/cloth2.bin","rider/folds2.bin","rider/hard2.bin","rock/bank.bin","rock/cliff.bin","rock/cliffn.bin","rock/falls.bin","rock/hill.bin","rock/main.bin","rock/p0.bin","rock/p1.bin","rock/p2.bin","rock/p4.bin","rock/p5.bin","rock/p6.bin","rock/p7.bin","rock/ridge.bin","skyroad/i0.bin","skyroad/i1.bin","trees/a.bin","trees/b.bin","trees/c.bin","trees/c1.bin","trees/d.bin","trees/e.bin","trees/h3.bin","trees/j1.bin","trees/j2.bin","trees/k.bin","trees/l.bin","trees/r1.bin","trees/r2.bin","trees/r3.bin","trees/s1.bin","trees/s2.bin"]), get = window.fetch.bind(window), base = new URL('assets/', document.baseURI).href, wait = new Map, W = []; let id = 0
  const answer = ({data:[i,b,bad]}) => { const [ok,no] = wait.get(i); wait.delete(i); bad ? no(new Error(bad)) : ok(new Response(b)) }
  const worker = k => W[k] ||= Object.assign(new Worker(new URL('js/unpack.js', document.baseURI), {type:'module'}), {onmessage:answer, onerror:e => { for (const [,no] of wait.values()) no(new Error('unpack.js: '+(e.message || 'did not start'))); wait.clear() }})
  window.fetch = (u,o) => {
    const url = new URL(u instanceof Request ? u.url : u, document.baseURI).href, n = url.startsWith(base) ? url.slice(base.length) : ''
    if (!L.has(n)) return get(u, o)
    return get(url+'.z', o).then(async r => { if (!r.ok) return r; const b = await r.arrayBuffer(); return new Promise((ok,no) => { const i = id++; wait.set(i, [ok, no]); worker(i%3).postMessage([i, b], [b]) }) })
  }
})()
