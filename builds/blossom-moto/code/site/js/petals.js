// PETALS: the carpet on the road, the tail behind the rear wheel, loose petals in the air. Owner: petals. How to tune: docs/parts/petals.md
// Everything is worked out on the graphics card from (number of the petal, time, where and when the bike passed). Nothing is simulated step by step, so film and live game show the same.
import * as T from 'three'
import {mat,U,hook,fmat} from './core.js'
import * as K from './track.js'
const {clamp,mix,sm} = K, Z = K.zone, val = v => ({value:v})
// ---- numbers to play with
export const SET = {
  size:[.027,.041],                 // length of a petal, m
  perM:430,                         // petals thrown up per metre of tyre travel at full density
  back:62,                          // metres of tyre travel that stay alive behind the wheel
  close:540,                        // the same in a small box around lens and rider
  air:2600,                         // loose petals around the camera at density 1
  rear:.74,                         // rear wheel this far behind the middle of the bike
}
// how thick petals lie: [s, petals per m2 at the sides, share of that in the middle of the road]
const LIE = [[-6,120,.01],[16,120,.01],[30,80,.02],[80,100,.02],[184,80,.02],[184.1,0,0],[242.9,0,0],[243,130,.04],[283,90,.04],[283.1,0,0],[366,0,0],[367,3,1],[418,3,1],[419,0,0],[468,0,0],[469,3,1],[502,3,1],[503,0,0],[739,0,0],[741,110,.6],[827,90,.6],[827.1,0,0]]
// how many the rear wheel throws up, 0..1
const TAIL = [[0,.04],[11.6,.04],[13.5,.07],[26,.06],[33,.15],[54,.15],[64,.045],[80,.035],[160,.03],[184,.02],[243,.03],[283,.01],[284,0],[740,0],[746,.03],[827,.02]]
// loose petals in the air, 0..1
const AIR = [[0,.010],[13,.010],[24,.03],[80,.03],[184,.012],[243,.02],[290,0],[740,0],[760,.05],[827,.08],[900,.10]]
const NEAR = [[0,.0],[14,0],[30,.02],[60,.015],[184,0],[700,0],[760,.03],[820,.05],[832,.10],[900,.10]]
const tab = (L,s,k=1) => { if (s <= L[0][0]) return L[0][k]; for (let i = 1;i < L.length;i++) if (s <= L[i][0]) return mix(L[i-1][k], L[i][k], (s-L[i-1][0])/(L[i][0]-L[i-1][0]||1)); return L[L.length-1][k] }
const rng = a => () => { a |= 0; a = a+0x6D2B79F5|0; let t = Math.imul(a^a>>>15, 1|a); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 }

// soft noise 0..1 from a table of 256 x 256 random numbers: asked some ten million times at load
const NT = new Float32Array(65536), noise = (x,y) => { const i = Math.floor(x), j = Math.floor(y), f = x-i, g = y-j, u = f*f*(3-2*f), v = g*g*(3-2*g), a = (i&255)<<8, b = ((i+1)&255)<<8, c = j&255, d = (j+1)&255, p = NT[a|c], q = NT[a|d]; return (p+(NT[b|c]-p)*u)*(1-v)+(q+(NT[b|d]-q)*u)*v }
{ const q = rng(41); for (let i = 0;i < 65536;i++) NT[i] = q() }

// ---- the ground under the petals. The real road, rock and branch are drawn once from above (straight down) and read back as heights, so petals lie on every slab and fall into every joint.
const TW = 10, PX = .025                                       // half width that is looked at, size of a point
function ground(ctx) {
  const {P,mods,R} = ctx, want = ['road', 'gates', 'rock', 'land', 'temple', 'bigtree', '_pground'].map(n => mods[n]?.group).filter(Boolean), at = s => { const o = K.at(Math.max(0, s)); if (s < 0) { o.x += o.f[0]*s; o.y += o.f[1]*s; o.z += o.f[2]*s } return o }
  const hide = [], mats = [], vis = [], W = Math.round(2*TW/PX), HM = Math.round(8*1.25/PX)
  for (const q of P.scene.children) if (!want.includes(q)) { hide.push([q, q.visible]); q.visible = false }
  for (const g of want) { g.updateMatrixWorld(true); g.traverse(o => { vis.push([o, o.visible]); o.visible = !/ lo$/.test(o.name); if (o.isMesh) { if (o.material.userData?.depth) { mats.push([o, o.material]); if (o.onBeforeRender !== hook) o.onBeforeRender = hook; o.material = o.material.userData.depth } else o.visible = false } }) }
  const real = mats.length > 0, rt = new T.WebGLRenderTarget(W, HM, {type:T.UnsignedByteType, format:T.RedFormat}), out = new T.WebGLRenderTarget(W, HM, {type:T.FloatType, format:T.RedFormat, depthBuffer:false, minFilter:T.NearestFilter, magFilter:T.NearestFilter}); rt.depthTexture = new T.DepthTexture(W, HM, T.FloatType)
  const cp = fmat('uniform sampler2D tC;void main(){o0=vec4(texelFetch(tC,ivec2(gl_FragCoord.xy),0).r);}', {tC:val(rt.depthTexture)}), buf = new Float32Array(W*HM), h = new Float32Array(W*HM), tm = new Float32Array(W*HM), bn = new Float32Array(W*HM), bw = new Float32Array(W*HM)
  // how deep a point lies compared with its surroundings, r = radius in m
  const blur = (r,b,H) => { const n = Math.round(r/PX), a = tm; for (let y = 0;y < H;y++) { let u = 0, k = 0; for (let x = -n;x < W;x++) { const p = x+n < W ? h[y*W+x+n] : -1e4, q = x-n-1 >= 0 ? h[y*W+x-n-1] : -1e4; if (p > -1e3) { u += p; k++ } if (q > -1e3) { u -= q; k-- } if (x >= 0) a[y*W+x] = k > 0 ? u/k : -1e4 } }
    for (let x = 0;x < W;x++) { let u = 0, k = 0; for (let y = -n;y < H;y++) { const p = y+n < H ? a[(y+n)*W+x] : -1e4, q = y-n-1 >= 0 ? a[(y-n-1)*W+x] : -1e4; if (p > -1e3) { u += p; k++ } if (q > -1e3) { u -= q; k-- } if (y >= 0) b[y*W+x] = k > 0 ? u/k : -1e4 } } }
  const tile = (a,L) => {
    const t0 = performance.now()
    const o = at(a+L/2), H = Math.round(L*1.25/PX), up = 1.3+L*.5*Math.abs(o.f[1]), far = 2*up+4.5, c = new T.OrthographicCamera(-TW, TW, L*.625, -L*.625, 0, far), f = Math.hypot(o.f[0], o.f[2]), fx = o.f[0]/f, fz = o.f[2]/f
    c.position.set(o.x, o.y+up, o.z); c.up.set(fx, 0, fz); c.lookAt(o.x, o.y, o.z); c.updateMatrixWorld(); c.updateProjectionMatrix(); const vp = new T.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); for (const [,m] of mats) m.userData.depth.uniforms.uVPS.value.copy(vp)
    rt.viewport.set(0, 0, W, H); rt.scissor.set(0, 0, W, H); R.setRenderTarget(rt); R.clear(); R.render(P.scene, c); out.viewport.set(0, 0, W, H); P.pass(cp, out)
    R.readRenderTargetPixels(out, 0, 0, W, H, buf); const t1 = performance.now(); for (let i = 0;i < W*H;i++) h[i] = buf[i] > .9995 ? -1e4 : o.y+up-buf[i]*far
    blur(.10, bn, H); blur(.45, bw, H); ms.tiles++; ms.draw += t1-t0; ms.blur += performance.now()-t1; return {a, b:a+L, x:o.x, z:o.z, fx, fz, H}
  }
  const G = {y:0, nx:0, ny:1, nz:0, cn:0, cw:0}, ms = {tiles:0, draw:0, blur:0}; let k = null
  return {at, real, G, ms,
    end() { rt.dispose(); out.dispose(); rt.depthTexture.dispose(); for (const [o,m] of mats) o.material = m; for (const [o,v] of vis) o.visible = v; for (const [q,v] of hide) q.visible = v; R.setRenderTarget(null); P.fresh = true },
    ask(o,s,t) {                                                    // height, normal and hollows of the ground at road place s, t. Ask with s going up, only one tile is kept
      const x = o.x+o.r[0]*t, z = o.z+o.r[2]*t; if (!real) { G.y = o.y+o.r[1]*t; G.nx = o.n[0]; G.ny = o.n[1]; G.nz = o.n[2]; G.cn = G.cw = 0; return G }
      const L = s > 700 ? 4 : 8; if (!k || s < k.a || s >= k.b) k = tile(Math.floor(s/L)*L, L)
      const dx = x-k.x, dz = z-k.z, f = dx*k.fx+dz*k.fz, r = -dx*k.fz+dz*k.fx, u = r/PX+W/2-.5, v = f/PX+k.H/2-.5, i = Math.floor(u), j = Math.floor(v); if (i < 2 || j < 2 || i > W-4 || j > k.H-4) return null
      const a = u-i, b = v-j, H = h, e = j*W+i, h0 = H[e], h1 = H[e+1], h2 = H[e+W], h3 = H[e+W+1]; if (Math.min(h0, h1, h2, h3) < -1e3) return null
      G.y = (h0*(1-a)+h1*a)*(1-b)+(h2*(1-a)+h3*a)*b; const hr = (H[e+2]-H[e-1])/(3*PX), hf = (H[e+2*W]-H[e-W])/(3*PX); if (Math.abs(hr) > 3 || Math.abs(hf) > 3) return null
      const X = -k.fz, Z = k.fx, q = 1/Math.sqrt(1+hr*hr+hf*hf); G.nx = -(hr*X+hf*k.fx)*q; G.ny = q; G.nz = -(hr*Z+hf*k.fz)*q; G.cn = bn[e]-G.y; G.cw = bw[e]-G.y; return G }}
}
// ---- the carpet: one picture with two numbers sets per petal: (x y z, normal packed) (s, t, size, age)
function carpet(gr) {
  const R = rng(7), first = [], S0 = -6, S1 = Math.ceil(K.LEN); let out = new Float32Array(1<<20), nO = 0
  // the frame of the road at s, mixed from two frames 25 cm apart (many times faster than K.at)
  const c0 = {i:1e9}, c1 = {i:1e9}, fo = {x:0, y:0, z:0, r:[0,0,0]}, fr = s => { const q = s/K.DS, i = Math.floor(q), f = q-i; if (c0.i !== i) { for (const [c,k] of [[c0,i],[c1,i+1]]) { const p = gr.at(k*K.DS); c.i = k; c.x = p.x; c.y = p.y; c.z = p.z; c.r = p.r; c.n = p.n } } fo.x = mix(c0.x, c1.x, f); fo.y = mix(c0.y, c1.y, f); fo.z = mix(c0.z, c1.z, f); for (let k = 0;k < 3;k++) fo.r[k] = mix(c0.r[k], c1.r[k], f); fo.n = c0.n; return fo }
  for (let m = S0;m < S1;m++) {
    first.push(nO/8); const D = tab(LIE, m+.5, 1), c = tab(LIE, m+.5, 2); if (D <= 0) continue
    const w0 = K.at(Math.max(0, m)).w, wood = m > 700, roof = m > 300 && m < 600, W = roof ? w0-.3 : Math.min(TW-.4, w0+(wood ? 3.2 : 2.6)), W2 = TW-.4, n = Math.round(D*2*W), n2_ = wood || roof ? 0 : Math.round((m < 84 ? 230 : 120)*2*(W2-w0))
    const put = (o,g,s,t,d,rise) => { const lay = rise*rise*.014*Math.min(1, d); if (nO+8 > out.length) { const a = new Float32Array(out.length*2); a.set(out); out = a } out[nO++] = o.x+o.r[0]*t; out[nO++] = g.y+lay; out[nO++] = o.z+o.r[2]*t; out[nO++] = Math.floor((g.nx*.5+.5)*4095)*4096+Math.floor((g.nz*.5+.5)*4095); out[nO++] = s; out[nO++] = t; out[nO++] = mix(SET.size[0], SET.size[1], R()); out[nO++] = R() }
    for (let i = 0;i < n;i++) {
      const s = m+R(), t = (R()*2-1)*W, a = Math.abs(t), dice = R(), rise = R(); if (roof) { const o = fr(s), g = gr.ask(o, s, t); if (!g || g.ny < .5) continue; const d = .05+.75*sm(.008, .035, g.cn)*sm(.42, .62, noise(s*.45, t*.45+9))*mix(.35, 1, sm(1.5, 6, a)); if (dice < d) put(o, g, s, t, d, rise); continue }
      const wob = (noise(s*.5+3, t*.3)-.5)*.9, side = sm(w0*.30, w0*.92, a+wob), out_ = 1-sm(w0+.3, W, a), top = wood ? out_*(mix(.12, 1, sm(.25, 1.15, a+wob*.5))+.0631) : mix(c, 1, side)*out_*2.6+.12; if (dice > top) continue
      const n1 = noise(s*.33+t*.1, t*.55+40), n2 = noise(s*1.9+9, t*1.9), n3 = noise(s*6.1, t*6.1+5)
      let d = mix(c, 1, side)*out_*sm(.40, .62, n1*.44+n2*.36+n3*.20+side*.10*(s < 26 ? 2 : 1)); if (!wood && dice > d*2.6+.12) continue
      const o = fr(s), g = gr.ask(o, s, t); if (!g || g.ny < .5) continue
      if (wood) { // drifts along the grain: long streaks, thickest where the bark is hollow, a bare lane where the wheels run
        const st = noise(s*.16+7, t*1.5+noise(s*.3, 5)*1.6), st2 = noise(s*.7, t*4.3+20), k = st*.50+st2*.37+n3*.13+clamp((g.cw+.6*g.cn)*4.5, -.16, .26), lane = sm(.25, 1.15, a+wob*.5)
        d = out_*(sm(.565, .68, k)*mix(.12, 1, lane)+.045*(.4+n2)) }
      else d = d*mix(1, .72, sm(0, .012, -g.cn))+(.30*side+.12)*sm(.006, .022, g.cn)*sm(.25, .5, n1)+.25*out_*side*sm(.02, .10, g.cw)
      if (dice < d) put(o, g, s, t, d, rise)
    }
    for (let i = 0;i < n2_;i++) { // thinner and in patches further out under the trees
      const s = m+R(), t0 = w0+.4+R()*(W2-w0-.4), t = R() < .5 ? -t0 : t0, d = sm(.36, .66, noise(s*.24+50, t*.24)*.6+noise(s*1.3, t*1.3+70)*.4), dice = R(), rise = R(); if (dice > d) continue
      const o = fr(s), g = gr.ask(o, s, t); if (g && g.ny > .55) put(o, g, s, t, d, rise)
    }
  }
  gr.end()
  first.push(nO/8)
  return lay(out.subarray(0, nO), first)
}
// the finished carpet as a picture for the card
function lay(a,first) {
  const S0 = -6, n = a.length/8, h = Math.max(1, Math.ceil(n/1024)), d = new Float32Array(2048*h*4); d.set(a)
  const tx = new T.DataTexture(d, 2048, h, T.RGBAFormat, T.FloatType); tx.needsUpdate = true; tx.onUpdate = () => { tx.image.data = null; tx.onUpdate = null }
  return {tx, n, first, raw:/[?&]petalbake/.test(location.search) ? a : null, zones:[-6, 26, 84, 184, 243, 367, 469, 741, 830].map(s => first[clamp(s-S0, 0, first.length-1)]), from:s => first[clamp(Math.floor(s)-S0, 0, first.length-1)]}
}
// ---- Laying them out takes 1.5 s (the ground is drawn and read back 66 times), so for the played game the finished carpet lies in assets/petals/carpet.bin, number for number the same. Made by  node tools/ui/petals.mjs  (one picture job).
// The key holds this code and sums over all stones and wood underneath: when anything there has changed the file does not fit and the petals are laid anew. The film never uses the file.
const stamp = ctx => { let h = 2166136261; for (const f of [ground, carpet, lay, tab, rng, noise, petal]) { const t = f.toString().replace(/\r/g, ''); for (let i = 0;i < t.length;i++) h = Math.imul(h^t.charCodeAt(i), 16777619) } const key = {code:[h>>>0], lie:LIE.flat().concat(SET.size)}
  for (const n of ['road', 'gates', 'rock', 'land', 'temple', 'bigtree']) { const q = key[n] = [0, 0, 0, 0, 0]; ctx.mods[n]?.group?.traverse(o => { if (!o.isMesh || n === 'bigtree' && (o.isInstancedMesh || o.geometry.isInstancedBufferGeometry)) return; const g = o.geometry, p = g.attributes.position, k = 1+.37*((g.index ? g.index.count : 0)%7); q[0]++; q[1] += g.index ? g.index.count : 0; q[2] += p ? p.count : 0; let a = 0; if (p) for (let i = 0;i < p.array.length;i += 1+(p.array.length>>6)) a += p.array[i]*(1+i%3); q[3] += a*k; q[4] += (o.position.x+2*o.position.y+3*o.position.z)*k; if (o.isInstancedMesh) { q[2] += o.count; const m = o.instanceMatrix.array; q[4] += (m[12]+2*m[13]+3*m[14])*k } }) }
  let t = 0; for (let i = 0;i < K.N;i += 8) t += K.arrays.y[i]+K.arrays.x[i]*.07; key.track = [K.N, t]; return key }
const fits = (a,b) => !!a && Object.keys(b).every(k => a[k]?.length === b[k].length && b[k].every((v,i) => Math.abs(v-a[k][i]) < .05+2e-6*Math.abs(v)))
async function laid(ctx) {
  try { const f = await fetch('./assets/petals/carpet.bin'); if (!f.ok) return null; const b = await f.arrayBuffer(), n = new DataView(b).getUint32(0, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); if (!fits(H.key, stamp(ctx))) { console.info('petals: carpet.bin is older than the ground, laying them anew'); return null } return lay(new Float32Array(b, 4+n+(4-n%4)%4, H.n*8), H.first) } catch (e) { console.warn('carpet', e.message); return null }
}
function pack(key,car) { const a = car.raw, H = new TextEncoder().encode(JSON.stringify({key, n:a.length/8, first:car.first})), o = 4+H.length+(4-H.length%4)%4, u = new Uint8Array(o+a.byteLength); new DataView(u.buffer).setUint32(0, H.length, true); u.set(H, 4); u.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength), o); let t = ''; for (let i = 0;i < u.length;i += 32768) t += String.fromCharCode(...u.subarray(i, i+32768)); return btoa(t) }
// ---- one petal: a grid from base (y = 0) to the notched tip (y = 1), the shader bends it
const petal = (nx,ny,b0=0,b1=1) => {
  const row = {3:[0,.17,.62,1], 4:[0,.14,.42,.78,1], 5:[0,.11,.32,.60,.86,1], 2:[0,.46,1]}[ny]
  const g = new T.InstancedBufferGeometry, p = [], ix = []
  for (let j = 0;j <= ny;j++) for (let i = 0;i <= nx;i++) p.push(i/nx*2-1, row ? row[j] : mix(b0, b1, j/ny), 0)
  for (let j = 0;j < ny;j++) for (let i = 0;i < nx;i++) { const a = j*(nx+1)+i, b = a+1, c = a+nx+1, d = c+1; if ((i < nx/2) === (j < ny/2)) ix.push(a, b, d, a, d, c); else ix.push(a, b, c, b, d, c) }
  g.setAttribute('position', new T.BufferAttribute(new Float32Array(p), 3)); g.setIndex(ix); g.instanceCount = 0; return g
}
const DECL = `
uniform highp sampler2D tPath,tEm,tCar;uniform int uBase,uStep;uniform vec4 uGo,uJet;uniform vec3 uBox,uCen,uCar;uniform float uDt,uDen,uStr;
vec3 ctr=vec3(0.,-1e4,0.);   // middle of the petal, for STRETCH
vec3 vel=vec3(0.);   // speed of the petal, m/s, for the smoothing of the live picture
uint pcg(uint v){uint s=v*747796405u+2891336453u;uint w=((s>>((s>>28u)+4u))^s)*277803737u;return (w>>22u)^w;}
vec4 rnd(uint i){uint a=pcg(i),b=pcg(a+17u),c=pcg(b+5u),d=pcg(c+91u);return vec4(a,b,c,d)/4294967296.;}
float vn(float x){float i=floor(x),f=x-i;f=f*f*(3.-2.*f);return mix(h11(i+3.1),h11(i+4.1),f);}
mat3 rotA(vec3 a,float t){float c=cos(t),s=sin(t);vec3 q=(1.-c)*a;return mat3(q.x*a.x+c,q.x*a.y+s*a.z,q.x*a.z-s*a.y,q.y*a.x-s*a.z,q.y*a.y+c,q.y*a.z+s*a.x,q.z*a.x+s*a.y,q.z*a.y-s*a.x,q.z*a.z+c);}
// the line of the ride at s: place, right, up. gap 1 = nothing underneath. tp = when the rear wheel was there, v = how fast
void road(float s,out vec3 P,out vec3 R,out vec3 N,out float gap){float q=clamp(s*4.,0.,4094.);int i=int(q);float f=q-float(i);vec4 a=texelFetch(tPath,ivec2(i,0),0),b=texelFetch(tPath,ivec2(i+1,0),0);P=mix(a.xyz,b.xyz,f);gap=max(a.w,b.w);R=normalize(mix(texelFetch(tPath,ivec2(i,1),0).xyz,texelFetch(tPath,ivec2(i+1,1),0).xyz,f));N=normalize(mix(texelFetch(tPath,ivec2(i,2),0).xyz,texelFetch(tPath,ivec2(i+1,2),0).xyz,f));}
// bends the flat grid into a petal. q = grid, c = cup, roll, twist. gives place (length 1, lying in xz, middle at 0) and normal
// thins petals out right in front of the lens and between the lens and the rider, so that he is never hidden
float lens(vec3 q,float r){vec3 b=uBike.xyz+vec3(0.,1.2,0.)-uCam,e=q-uCam;float D=length(b),l=dot(e,b)/D,d=length(e),x=length(e-b*(l/D)),w=.52*l/D+.10;return smoothstep(r<.5?1.2:1.5,r<.5?1.6:2.2,d)*(l>0.&&l<D+.3&&r<.985?smoothstep(w*.55,w*1.15,x):1.);}
void shape(vec2 q,vec3 c,out vec3 p,out vec3 n){float a=q.x,b=q.y,k=max(0.,(b-.6)/.4),w=b<.6?mix(.05,.42,pow(max(0.,1.-(1.-b/.6)*(1.-b/.6)),.62)):.42*sqrt(1.-k*k*.80);float x=a*w,m=1.-abs(a),z=b-.10*pow(b,6.)*m*m*m-.10*pow(b,7.)*a*a*a*a-.5;
 float r=.012*sin(z*21.+a*3.)*abs(a);p=vec3(x,c.x*x*x*4.+c.y*z*z*2.+c.z*x*z*2.+r,z);n=normalize(vec3(-(8.*c.x*x+2.*c.z*z),1.,-(4.*c.y*z+2.*c.z*x)));}
`
const FRAG = `float a=vU.x,b=vU.y,e=vI.x,old=vI.y;
float vein=abs(fract(a*(3.6+1.6*b)+.16*sin(b*8.+e*20.))-.5);vein=smoothstep(.20,.0,vein)*smoothstep(.10,.4,b)*smoothstep(1.,.75,b);
vec3 c=mix(vec3(.91,.65,.71),vec3(.88,.45,.54),smoothstep(.15,.95,e));c=mix(c,vec3(.93,.74,.77),smoothstep(.16,.0,e)*.8);                    // pale to deep
c=mix(vec3(.62,.085,.18),c,smoothstep(-.10,.34+.12*e,b+.07*cos(a*3.1)));c=mix(c,c*vec3(1.05,1.22,1.18),.6*smoothstep(.55,1.,max(b,abs(a)*.9)));c*=1.-.10*vein;
float br=smoothstep(.80,1.,old)*smoothstep(.45,1.15,max(abs(a),b)+.35*sin(a*5.+e*40.)*sin(b*7.+e*9.));c=mix(c,vec3(.36,.17,.09),br*.75);
alb=min(c,vec3(.95));tr=mix(c,vec3(.90,.62,.70),.42)*vec3(.62,.50,.60)*(1.-.6*br)*(1.+.42*vI.w);ro=.66;ao=vI.z;`
// film: every small step draws a near petal as long as its way on the screen since the step before, so the steps join to one soft smear and never stand side by side like a bar code. uStr = share of that way that belongs to this step
const STRETCH = `wp-=vel*uDt;
#ifndef DEPTH
if(uStr>0.){vec4 a=uVP*vec4(ctr,1.),b=uPVP*vec4(ctr-vel*uDt,1.);if(a.w>.3&&b.w>.3&&a.w<12.){vec2 d=(a.xy/a.w-b.xy/b.w)*uStr;vec3 X=vec3(uVP[0][0],uVP[1][0],uVP[2][0]),Y=vec3(uVP[0][1],uVP[1][1],uVP[2][1]);vec3 m=(X*(d.x/dot(X,X))+Y*(d.y/dot(Y,Y)))*a.w;float l=length(m),px=l/(a.w*uPx);
 if(px>.6){m*=min(1.,70./px);vec3 o=w-ctr;w+=m*clamp(dot(o,m/l)/.008,-1.,1.)*.55;}}}
#endif
`
// a petal lying on the ground until the bike comes; those beside the wheel are swept up and fly
const CARPET = `
int id=uBase+gl_InstanceID*uStep;ivec2 tc=ivec2((id&1023)*2,id>>10);vec4 A=texelFetch(tCar,tc,0),B=texelFetch(tCar,tc+ivec2(1,0),0);vec4 h=rnd(uint(id)),g=rnd(uint(id)+77777777u);
float nx=floor(A.w/4096.),nz=A.w-nx*4096.;vec3 gn=vec3(nx/2047.5-1.,0.,nz/2047.5-1.);gn.y=sqrt(max(.05,1.-gn.x*gn.x-gn.z*gn.z));
float s0=B.x,t0=B.y,L=B.z,yaw=h.x*6.2832,dcam=distance(A.xyz,uCam);
#ifdef THIN
{bool keep=(id&3)==0;float f=smoothstep(uDen,uDen*1.5,dcam);L*=keep?mix(1.,1.9,f):1.-f;}
#endif
vec3 c=vec3(mix(.05,.30,g.x),mix(-.03,.26,g.y),mix(-.3,.3,g.z))*(fract(g.w*9.)<.12?2.3:1.);float flip_=h.y<.35?-1.:1.;c.xy*=flip_;
vec3 sp,sn;shape(position.xy,c,sp,sn);if(flip_<0.)sp.y+=max(0.,-c.x*.42-c.y*.3)*.55;
// small tilts: petals lean on each other
vec3 up=normalize(gn+vec3(g.w-.5,0.,h.z-.5)*mix(.25,.9,h.w*h.w));
vec3 fd=normalize(vec3(cos(yaw),0.,sin(yaw))-up*dot(vec3(cos(yaw),0.,sin(yaw)),up)),rt=cross(up,fd);
p=A.xyz+(rt*sp.x+up*(sp.y+.06+.5*(1.-up.y))+fd*sp.z)*L;n=rt*sn.x+up*sn.y+fd*sn.z;ctr=A.xyz;vU=position.xy;vI=vec4(h.w*.9,g.w,1.,0.);
#ifdef STIR
{float q=clamp(s0*4.,0.,4094.);int i=int(q);float tp=mix(texelFetch(tPath,ivec2(i,1),0).w,texelFetch(tPath,ivec2(i+1,1),0).w,fract(q)),v=texelFetch(tPath,ivec2(i,2),0).w,dt=t0-uGo.y,ad=abs(dt),dj=uJet.x-s0,jt=t0-uJet.y+.16*max(dj,0.),jw=.13+.30*max(dj,0.);
 bool jet=uJet.w>0.&&dj>-.12&&dj<6.;float pr,age,tau,vu,vl,vf,ls=floor(v*.01)*.1;v=mod(v,100.);
 if(jet){pr=.96*exp(-jt*jt/(jw*jw))*exp(-max(0.,dj-.6)*.42);age=uT-uJet.z-max(dj,0.)*.13-h.w*h.w*.7;tau=mix(.12,.30,h.y);vu=mix(1.,6.,g.y*g.y);vl=(jt>0.?1.:-1.)*mix(.3,3.,g.z)-1.6;vf=-mix(1.,8.,h.x)*.35;}   // the spinning wheel blows the ground behind it clean
 else{pr=exp(-ad*ad*mix(34.,12.,h.z)/(1.+14.*ls))*mix(.72,.96,sat(ls));age=uT-tp-ad*.045-h.w*.02;tau=mix(.10,.22,h.y);vu=mix(.8,3.6,g.y*g.y)*sat(v/18.)*(1.2-.5*sat(ad))*(1.+1.7*ls);vl=(dt>0.?1.:-1.)*mix(.6,3.6,g.z)*(1.+1.6*ls)-1.4*(1.-ls);vf=v*mix(.1,.5,h.x)*.35;}
 if(age>0.&&g.x<pr){float al=tau+vu*tau/1.1,a2=min(age,al),e1=1.-exp(-a2/tau);
  vec3 P,R,N;float gap,along=vf*(1.-exp(-a2/.35));road(s0+along,P,R,N,gap);float hh=vu*tau*e1-1.1*(a2-tau*e1);
  float lat=t0+vl*tau*e1*1.6+.10*sin(a2*7.+h.x*6.)*sat(hh*3.);vec3 pos=P+R*lat+N*max(hh,.006);mat3 M=rotA(normalize(vec3(h.x,h.y,g.z)-.5+vec3(.001)),(6.*a2+24.*.2*(1.-exp(-a2/.2)))*mix(.6,1.4,h.w)*step(.02,hh));
  p=pos+M*vec3(rt*sp.x+up*sp.y+fd*sp.z)*L;n=M*n;ctr=pos;if(age<al){float qa=exp(-a2/tau);vec3 P2,R2,N2;float g2;road(s0+along+.25,P2,R2,N2,g2);vel=(P2-P)*4.*vf/.35*exp(-a2/.35)+R*(vl*1.6*qa)+N*(vu*qa-1.1*(1.-qa));}}}
#endif
`
// the tail: petal number id left the wheel when the tyre had turned E metres
const TAILV = `

#ifdef LOW
int id=uBase+gl_InstanceID/3*5+gl_InstanceID%3;
#else
int id=uBase+gl_InstanceID/2*5+3+gl_InstanceID%2;
#endif
vec4 h=rnd(uint(id)),g=rnd(uint(id)+50000017u),k=rnd(uint(id)+90000049u);
float E=(float(id)+h.w)/PERM,x=E*10.;int j=int(x);float f=x-float(j);vec4 e0=texelFetch(tEm,ivec2(j&1023,0),0),e1=texelFetch(tEm,ivec2((j+1)&1023,0),0),m0=texelFetch(tEm,ivec2(j&1023,1),0);
vec4 em=mix(e0,e1,f);float v=m0.x,slip=m0.y,uo=m0.w,age=uT-em.z,L=0.;vec3 pos=vec3(0.),N=vec3(0.,1.,0.),R=vec3(1.,0.,0.);vU=position.xy;vI=vec4(h.y*.85,k.w*.86,1.,1.);
if(E<uGo.x&&age>0.&&k.x<em.w*mix(.35,1.25,smoothstep(.15,.8,vn(E*1.1+7.)))){
 // three kinds: 0 the dense foot of the jet, 1 the jet, 2 single big ones at its end that drift past the lens
 float ag=texelFetch(tPath,ivec2(int(em.x*4.),0),0).w,cl=ag>.5?(h.x<.35?1.:2.):LOWK>.5?0.:h.x<.74?1.:2.,wave=vn(E*.30),wav2=vn(E*.75+31.),fast=.35*sat((v+slip)*.12)+.65*sat(v/12.),fall=mix(.75,1.35,k.z),ph=k.w*6.28,om=mix(4.,9.,k.y),am=(cl<.5?.02:cl<1.5?.05:.10)*mix(.5,1.5,k.z),u0=uo+.02+.06*h.y*h.z,grow=1.,along,up,lat,sw,a,al,va,vu1,vl1;
 vec3 g3=vec3(k.y+k.z+g.w-1.5,h.y+g.x+k.w-1.5,h.z+h.x+g.z-1.5);
 if(ag>.5){       // in a jump: a thin ribbon that curls behind him
  float th=mix(.26,1.,h.y),vt=min(v+slip,28.)*mix(.5,1.,h.z)*mix(.7,1.3,wav2),tau=mix(.06,.13,g.x),vu=sin(th)*vt*.22-1.5*h.z,vb=clamp(v-cos(th)*vt,-3.,3.),c=mix(.86,1.,g.y),tw=mix(1.,2.4,g.z),lag=(cl<1.5?.0:mix(.5,3.3,k.x/max(em.w,.01))*fast)*k.z*1.2,hx=E*.62+k.y*1.1,hr=.55*mix(.6,1.3,k.z),la=.35*mix(.35,1.5,wave)*mix(.5,1.25,g.w),lift=mix(.05,.75,k.y)*fast;
  a=age;al=99.;u0+=.33+.30*sin(k.x*40.);m0.z+=.30*cos(k.x*40.);float q=1.-exp(-a/tau),e5=exp(-a*5.);
  along=vb*tau*q+c*v*tw*(1.-exp(-a/tw))-lag*(1.-exp(-a/.16))-.10*h.z+m0.z;up=u0+vu*tau*q+lift*(1.-e5)-fall*(a-tau*q);lat=em.y-la*(1.-exp(-a*4.))+g3.x*.35*(1.-e5);
  hr*=1.-exp(-a/.5);lat+=cos(hx+a*2.6)*hr;up+=sin(hx+a*2.6)*hr;sw=1.-e5;lat+=-.55*(a-.5*(1.-exp(-a/.5)));
  va=vb*(1.-q)+c*v*exp(-a/tw)-lag*6.25*exp(-a*6.25);vu1=vu*(1.-q)+lift*5.*e5-fall*q;vl1=-la*4.*exp(-a*4.)-.4;
 }else{          // on the ground: all petals follow the same curve, back, to the left and up. x = how far along it, 0 wheel .. 1 beside the lens
  float T=mix(.26,.42,g.x),w=cl<.5?mix(.04,.60,g.y*g.y):cl<1.5?mix(.18,.98,g.y):mix(.55,1.45,g.y),A=mix(.55,1.,fast),B=JB*A*(cl>1.5?mix(1.6,3.4,k.y):1.),big_=cl>1.5?1.:0.,c=cl<.5?mix(.92,1.,h.z):mix(.97,1.01,h.z),tw=cl<.5?mix(1.,2.2,g.z):mix(2.4,5.,g.z),H=JH*mix(.75,1.25,wav2)*A,W=JW*mix(.70,1.20,wave)*A;
  al=T+(u0+H*w*sqrt(sqrt(w)))/fall;vec3 P9,R9,N9;float gap;road(em.x+c*v*tw*(1.-exp(-al/tw))-B*w,P9,R9,N9,gap);if(gap>.5)al=99.;
  a=min(age,al);float ex=exp(-a/T),x=w*(1.-ex),xd=w/T*ex,sp=.030+(cl<.5?.30:cl<1.5?.23:.52)*x;
  along=c*v*tw*(1.-exp(-a/tw))-B*x+m0.z+g3.y*sp;lat=em.y+g3.z*.05-W*x*(1.25-.25*x)+g3.x*sp;up=u0+H*x*sqrt(sqrt(x))+(cl>1.5?g3.z+.25:g3.z*.8)*sp-fall*(a-T*(1.-ex));sw=sat(x*3.)*sat(up*3.);
  grow=1.+big_*1.1*smoothstep(.25,1.1,x)*mix(.4,1.,k.x/max(em.w,.01));va=c*v*exp(-a/tw)-B*xd;vu1=H*1.25*sqrt(sqrt(x))*xd-fall*(1.-ex);vl1=-W*xd*(1.25-.5*x);
 }
 lat+=am*sin(om*a+ph)*sw;up+=am*.7*(cos(om*a+ph)-cos(ph))*sw;along+=am*.8*sin(om*.7*a+ph*2.)*sw;
 along=min(along,uGo.z-em.x-.06-(ag>.5?.10+.3*h.y:.2*h.y*sat(a*8.)));vec3 P;float gap;road(em.x+along,P,R,N,gap);float hg=max(up,.007);if(al>90.)hg=up;pos=P+R*lat+N*hg;
 {vec3 P2,R2,N2;float g2;road(em.x+along+.25,P2,R2,N2,g2);vel=step(age,al)*((P2-P)*4.*va+N*vu1+R*vl1);}
 L=mix(SZ0,SZ1,g.z)*(ag>.5?1.3:1.)*(cl>1.5?1.2*grow:cl<.5?mix(.28,1.05,fract(g.w*7.3)):mix(.65,1.15,fract(g.w*7.3)))*smoothstep(0.,.02,age)*smoothstep(uGo.x-uGo.w,uGo.x-uGo.w*.85,E)*lens(pos,h.y)*mix(.55,1.,smoothstep(11.5,16.,em.x));
 vec3 cc=vec3(mix(.15,.95,k.x*1.0),mix(.0,.5,g.w),mix(-.7,.7,k.z)),sp,sn;shape(position.xy,cc,sp,sn);
 float spin=(mix(4.,10.,h.z)*a+mix(16.,42.,k.y)*.16*(1.-exp(-a/.16)))*(cl>1.5?.6:1.)+ph;mat3 M=rotA(normalize(vec3(h.x,k.w,g.z)-.5+vec3(.003)),spin)*rotA(normalize(vec3(g.x,h.w,k.z)-.5+vec3(.003)),spin*.37+ph);
 float flat_=al>90.?0.:1.-smoothstep(.0,.05,up);vec3 up1=normalize(mix(M[1],N*(M[1].y<0.?-1.:1.),flat_)),fd=normalize(M[2]-up1*dot(M[2],up1)),rt=cross(up1,fd);
 p=pos+(rt*sp.x+up1*sp.y+fd*sp.z)*L;n=rt*sn.x+up1*sn.y+fd*sn.z;ctr=pos;
}else{p=uCam-vec3(0.,50.,0.);n=vec3(0.,1.,0.);}
`
// loose petals falling around the camera, standing still in the world while we fly through them
const AIRV = `
int id=gl_InstanceID;
#ifdef CLOSE
id+=9000;
#endif
vec4 h=rnd(uint(id)+3u),g=rnd(uint(id)+4000037u),k=rnd(uint(id)+8000009u);
float fall=mix(.55,1.25,h.w),ph=k.x*6.2832,om=mix(1.6,3.4,k.y),am=mix(.10,.34,k.z);
vec3 w0=h.xyz*uBox+uCar*mix(.75,1.15,k.x)+vec3(-.75,-fall,.35)*uT*vec3(mix(.6,1.5,g.x),1.,mix(.4,1.6,g.y));w0+=am*vec3(sin(om*uT+ph),.35*cos(2.*om*uT+2.*ph),cos(om*uT*.83+ph));
vec3 ce=uCen-.5*uBox,r=mod(w0-ce,uBox),e=min(r,uBox-r)/uBox;vec3 pos=ce+r;
float on=smoothstep(h.y*0.+g.z,g.z+.06,uDen)*smoothstep(0.,.05,min(e.x,min(e.y,e.z))),dc=distance(pos,uCam);on*=lens(pos,h.x);

#ifdef CLOSE
on*=1.55;
#endif
float L=mix(SZ0,SZ1,g.w)*1.32*on;vec3 cc=vec3(mix(.2,1.,g.x),mix(.0,.6,g.y),mix(-.7,.7,k.w)),sp,sn;shape(position.xy,cc,sp,sn);
float spin=mix(.8,3.8,k.w*k.w)*uT*(k.z<.5?-1.:1.)+ph;mat3 M=rotA(normalize(vec3(h.x,g.w,g.z)-.5+vec3(.003)),spin)*rotA(vec3(1.,0.,0.),.7*cos(om*uT+ph)+ph);
p=pos+M*(sp*L);n=M*sn;ctr=pos;vel=vec3(-.75*mix(.6,1.5,g.x),-fall,.35);vU=position.xy;vI=vec4(g.x*.8,k.w*.8,1.,1.);
`
// the jet: how far back, up and to the left it reaches, in m
const JET = {JB:'0.75', JH:'1.75', JW:'2.6'}
export async function build(ctx) {
  const t0 = performance.now(), group = new T.Group, key = ctx.Q.has('petalbake') ? stamp(ctx) : null, car0 = ctx.film || ctx.Q.has('petalbake') ? null : await laid(ctx), gr = car0 ? null : ground(ctx), car = car0 || carpet(gr), took = performance.now()-t0
  // where the ride went: row 0 place + gap, row 1 right + when the rear wheel passed, row 2 up + speed then
  const NP = 4096, pd = new Float32Array(NP*3*4), tPath = new T.DataTexture(pd, NP, 3, T.RGBAFormat, T.FloatType), o = {}
  const base = i => { K.at(i*K.DS, 0, 0, o); const g = i*K.DS < K.LEN-1 && K.isGap(i*K.DS) ? 1 : 0; pd.set([o.x, o.y, o.z, g], i*4); pd.set([...o.r, 1e9], (NP+i)*4); pd.set([...o.n, 0], (2*NP+i)*4) }
  for (let i = 0;i < NP;i++) base(i)
  // what the rear wheel threw: one entry every 10 cm of tyre travel. row 0: s, t, time, amount. row 1: speed, slip
  const NE = 1024, ed = new Float32Array(NE*2*4), tEm = new T.DataTexture(ed, NE, 2, T.RGBAFormat, T.FloatType)
  let gap = 0   // film: time since the last step that was drawn
  const S = {tPath:val(tPath), tEm:val(tEm), tCar:val(car.tx), uGo:val(new T.Vector4), uJet:val(new T.Vector4), uDt:val(0), uStr:val(0), uBox:val(new T.Vector3(26, 13, 26)), uCen:val(new T.Vector3), uCar:val(new T.Vector3)}
  const mk = (name,geo,vert,defs,casc,extra={}) => { const u = {...S, uBase:val(0), uStep:val(1), uDen:val(1), ...extra}, m = mat({name:'petals_'+name, vdecl:DECL, vert, wvert:STRETCH, frag:FRAG, uni:u, side:T.DoubleSide, defs:{PERM:SET.perM.toFixed(1), SZ0:SET.size[0], SZ1:SET.size[1], ...defs}}), o = new T.Mesh(geo, m); o.frustumCulled = false; if (casc) o.userData.casc = casc; else o.userData.noShadow = true; o.u = u; group.add(o); return o }
  const near = mk('near', petal(4, 3), CARPET, {STIR:''}, 1), mid = mk('mid', petal(2, 2), CARPET, {STIR:''}, 1), far = mk('far', petal(1, 1, .24, .97), CARPET, {THIN:''}, 0), xfar = mk('xfar', petal(1, 1, .24, .97), CARPET, {THIN:''}, 0), back = mk('back', petal(2, 2), CARPET, {}, 0)
  const tail = mk('tail', petal(4, 5), TAILV, {LOWK:'0.', ...JET}, 3), low = mk('low', petal(2, 3), TAILV, {LOW:'', LOWK:'1.', ...JET}, 1), air = mk('air', petal(3, 4), AIRV, {}, 1), close = mk('close', petal(4, 5), AIRV, {CLOSE:''}, 1, {uBox:val(new T.Vector3(9, 6, 9)), uCen:val(new T.Vector3)})
  far.u.uDen.value = xfar.u.uDen.value = 26; xfar.u.uStep.value = 4
  const put = (m,a,b,st=1) => { a = Math.max(0, a); m.u.uBase.value = a; m.geometry.instanceCount = Math.max(0, Math.ceil((b-a)/st)); m.visible = b > a }
  let E = 0, last = null, iS = 0, side = 0
  const emit = (j,s,t,tm,v,slip,d,oa=0,ou=0) => { const i = (j%NE)*4; ed[i] = s; ed[i+1] = t; ed[i+2] = tm; ed[i+3] = d; ed[NE*4+i] = v; ed[NE*4+i+1] = slip; ed[NE*4+i+2] = oa; ed[NE*4+i+3] = ou }
  const pass = (s,tm,v) => { const i = Math.round(s/K.DS); if (i < 0 || i >= NP) return; pd[(NP+i)*4+3] = tm; pd[(2*NP+i)*4+3] = v }
  // the bike is not always where the plan says (jumps): the line follows the real bike as soon as it has been there
  const real = (s,D) => { const i = Math.round(s/K.DS); if (i < 0 || i >= NP) return; K.at(i*K.DS, 0, 0, o); pd[i*4] = o.x+D[0]; pd[i*4+1] = o.y+D[1]; pd[i*4+2] = o.z+D[2] }
  const off = [0, 0, 0], rear = [0, 0], where = r => {
    K.at(r.s, r.side, 0, o); off[0] = r.x-o.x; off[1] = r.y-o.y; off[2] = r.z-o.z; if (Math.hypot(...off) > 40 || !r.air) off.fill(0); const [x,y,z,w] = r.q, h = SET.rear, bx = r.x+2*(x*z+w*y)*h, by = r.y+2*(y*z-w*x)*h, bz = r.z+(1-2*(x*x+y*y))*h
    if (!r.air) { rear.fill(0); return } K.at(r.s-h, r.side, 0, o); const a = bx-o.x-off[0], b = by-o.y-off[1], c = bz-o.z-off[2]; rear[0] = a*o.f[0]+b*o.f[1]+c*o.f[2]; rear[1] = a*o.n[0]+b*o.n[1]+c*o.n[2] }
  const less = () => ctx.film ? 1 : [.35, .55, .8, 1][ctx.P.Q ?? 3] ?? 1
  const amount = (s,r) => less()*(r.air ? .85*Math.exp(-r.airT/.9)*tab(TAIL, s-r.airT*26) : tab(TAIL, s)*(.78+.5*Math.exp(-r.landT/.12)))
  // E counts the petals: 13 per second and half a one per metre, times perM. It depends only on time and place, so every run throws the same petals, whatever the step
  const Eat = (r,s) => 200+13*r.t+.5*s
  function restart(t,r) {                                                       // the bike was put somewhere: pretend it came from behind at this speed
    const s = r.s-SET.rear; S.uJet.value.w = 0; for (let i = 0;i < NP;i++) base(i)
    if (r.v > 2) { for (let q = Math.floor(s/K.DS)*K.DS;q >= 0 && q > s-60;q -= K.DS) pass(q, t-(s-q)/r.v, r.v) }
    E = Eat(r, s); const j = Math.floor(E*10); for (let i = 0;i < NE;i++) { const back = (E-(j-i)/10)/(13+.5*r.v), q = s-r.v*back; emit(j-i, q, r.side, t-back, r.v, .6, r.v > 2 && q > 0 && !K.isGap(q) ? tab(TAIL, q)*.78 : 0) }
    last = {t, s, v:r.v, slip:r.slip, side:r.side}; tPath.needsUpdate = tEm.needsUpdate = true
  }
  // how far ahead of the lens the first ground comes into the picture (its lower edge and both corners), with some spare
  const G0 = {}, first = (cs,cp) => {
    K.at(clamp(cs, 0, K.LEN-1), 0, 0, G0); const m = ctx.cam.matrixWorld.elements, n = G0.n, f = G0.f, th = Math.tan(ctx.cam.fov*Math.PI/360), h = (cp.x-G0.x)*n[0]+(cp.y-G0.y)*n[1]+(cp.z-G0.z)*n[2]; let q = 9
    if (h < .3) return -1
    for (let x = -1;x < 2;x++) { const a = x*th*ctx.cam.aspect, d = [0, 1, 2].map(i => -m[8+i]-th*m[4+i]+a*m[i]), dn = d[0]*n[0]+d[1]*n[1]+d[2]*n[2], df = d[0]*f[0]+d[1]*f[1]+d[2]*f[2]; if (dn < -.02) q = Math.min(q, h*df/-dn) }
    return clamp(q*.75-.5, -1, 3) }
  const cp = ctx.cam.position, F0 = K.at(823, 0, 2)
  return {group, SET, count:car.n, zones:car.zones, took, ms:gr?.ms || 'from the file', dump:() => pack(key, car), u:S, meshes:{near, mid, far, xfar, back, tail, low, air, close}, update(t,dt,r) {
    const s = r.s-SET.rear, slip = Math.max(0, r.slip, r.throttle > .25 && r.v > .3 && !r.air ? 13-r.v : 0); where(r)      // while he pulls away the petals fly as if the wheel turned at least 13 m/s
    if (!last || Math.abs(s-last.s) > 3 || t < last.t) restart(t, r)
    else {
      const e1 = Math.max(E, Eat(r, s)), go = K.sm(.6, 5, r.v+slip)
      for (let j = Math.floor(E*10)+1;j <= e1*10;j++) { const f = (j/10-E)/(e1-E), q = mix(last.s, s, f); emit(j, q, mix(last.side, r.side, f), mix(last.t, t, f), mix(last.v, r.v, f), mix(last.slip, slip, f), go*amount(q, r), rear[0], rear[1]); tEm.needsUpdate = true }
      if (s > last.s) for (let i = Math.floor(last.s/K.DS)+1;i*K.DS <= s;i++) { const f = (i*K.DS-last.s)/(s-last.s); if (!r.air) pass(i*K.DS, mix(last.t, t, f), Math.min(99, mix(last.v, r.v, f))+100*Math.round(10*Math.exp(-((r.landT/.07)**2)))); if (r.air) real(i*K.DS+.75, off); tPath.needsUpdate = true }
      if (!S.uJet.value.w && r.v < 2.5 && r.slip > 1.5) S.uJet.value.set(s, r.side, t, 1)
      E = e1; last = {t, s, v:r.v, slip, side:r.side}
    }
    S.uDt.value = dt; { const k = ctx.film && ctx.P.n > 2 && dt < .004 ? ctx.P.k : -1; if (k === 0) { S.uStr.value = Math.min(1, dt/Math.max(dt, gap+dt)); gap = 0 } else if (k > 0) { S.uStr.value = 1; gap = 0 } else { S.uStr.value = 0; gap += dt } }
    // which petals to draw
    const cs = K.locate(cp.x, cp.y, cp.z, r.s-3, 30).s, F = car.from, a = F(cs+first(cs, cp)), lq = less(), b = lq < .7 ? a : Math.max(a, F(cs+2.9)), c = Math.max(a, F(cs+(lq < .7 ? 5 : 6.6))), look = K.at(clamp(cs, 0, K.LEN-1)).f, m = ctx.cam.matrixWorld.elements, ahead = -(m[8]*look[0]+m[9]*look[1]+m[10]*look[2]) > .55, d = Math.max(c, F(cs+42)), e = r.s > 600 && r.s < 684 ? Math.max(d, Math.min(F(cs+150), F(690+100*K.sm(664, 684, r.s)))) : F(cs+150)   // the ground of the great tree is still under the clouds
    put(back, ahead ? a : F(cs-16), a); put(near, a, b); put(mid, b, c); put(far, c, d); put(xfar, Math.ceil(d/4)*4, e, 4)
    // the part of the tail that can still be seen: about 1.3 s at speed, 3.5 s at the start
    const P = SET.perM, i1 = Math.floor(E*P/5)*5, life = mix(3., 1.25, sm(4, 15, r.v)); let j0 = Math.floor(E*10), n0 = 0; while (n0 < SET.back*10 && t-ed[((j0-n0)%NE)*4+2] < life) n0 += 5
    const wd = Math.min(SET.back, n0/10+.5), i0 = Math.max(0, Math.floor((E-wd)*P/5)*5), n5 = (i1-i0)/5; S.uGo.value.set(Math.floor(E*10)/10, r.side, s, wd)
    low.u.uBase.value = tail.u.uBase.value = i0; low.geometry.instanceCount = n5*3; tail.geometry.instanceCount = n5*2
    // uCar: the swarm of the last jump is torn along with him
    air.u.uDen.value = tab(AIR, r.s); air.geometry.instanceCount = Math.round(SET.air*less()); const q = S.uCen.value, f = K.at(r.s).f; q.set(cp.x+f[0]*9, cp.y+f[1]*9+1.5, cp.z+f[2]*9); close.u.uDen.value = tab(NEAR, r.s); close.visible = close.u.uDen.value > 0; const fl = r.s > 827 ? Math.hypot(cp.x-F0.x, cp.y-F0.y, cp.z-F0.z) : 0, kc = .62*sm(0, 9, fl); S.uCar.value.set((cp.x-F0.x)*kc, (cp.y-F0.y)*kc, (cp.z-F0.z)*kc); close.geometry.instanceCount = SET.close; close.u.uCen.value.set(cp.x+f[0]*3.2, cp.y+f[1]*3.2+.4, cp.z+f[2]*3.2)
  }}
}
