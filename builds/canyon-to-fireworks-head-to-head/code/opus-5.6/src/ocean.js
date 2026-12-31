// FFT ocean: three wave fields of different size, resolved to plain height maps with sharp crests and foam
import * as THREE from '../node_modules/three/build/three.module.js'; import { HEAD, FS_VS } from './glsl_common.js';
const N = 512;
const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
function spectrum(L, kmin, kmax, wind, wdir, seed) {
  const r = rng(seed), g = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.2831853 * r()), h = new Float32Array(N * N * 2), out = new Float32Array(N * N * 4), G = 9.81, dk = 2 * Math.PI / L, fetch = 9e4;
  const wp = 22 * Math.pow(G * G / (wind * fetch), 1 / 3), al = .076 * Math.pow(wind * wind / (fetch * G), .22);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const kx = (i < N / 2 ? i : i - N) * dk, kz = (j < N / 2 ? j : j - N) * dk, k = Math.hypot(kx, kz), o = (j * N + i) * 2, a = g(), b = g(); if (k < kmin || k >= kmax || k == 0) continue;
    const w = Math.sqrt(G * k + 7.4e-5 * k * k * k), s = w > wp ? .09 : .07, q = Math.exp(-((w - wp) ** 2) / (2 * s * s * wp * wp)), J = al * G * G / w ** 5 * Math.exp(-1.25 * (wp / w) ** 4) * 3.3 ** q, dw = (G + 3 * 7.4e-5 * k * k) / (2 * w);
    const th = Math.atan2(kz, kx) - wdir, sp = w > wp ? 9.77 * (w / wp) ** -2.0 : 6.97 * (w / wp) ** 5, D = (Math.pow(Math.abs(Math.cos(th / 2)), 2 * Math.max(sp, 1.2)) * (.25 + .28 * Math.sqrt(sp)) + .035), S = J * D * dw / k * dk * dk * 2, am = Math.sqrt(S / 2); h[o] = a * am; h[o + 1] = b * am;
  }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const o = (j * N + i), m = ((N - j) % N) * N + (N - i) % N; out[o * 4] = h[o * 2]; out[o * 4 + 1] = h[o * 2 + 1]; out[o * 4 + 2] = h[m * 2]; out[o * 4 + 3] = -h[m * 2 + 1]; }
  return out;
}
const EV = HEAD + `uniform sampler2D tH; uniform float uL,uT; out vec4 o; vec2 cm(vec2 a,vec2 b){return vec2(a.x*b.x-a.y*b.y,a.x*b.y+a.y*b.x);} void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec4 h=texelFetch(tH,p,0); vec2 k=vec2(p.x<${N / 2}?p.x:p.x-${N},p.y<${N / 2}?p.y:p.y-${N})*2.*PI/uL; float l=length(k); if(l==0.){o=vec4(0);return;} float w=sqrt(9.81*l+7.4e-5*l*l*l)*uT; vec2 e=vec2(cos(w),sin(w)); vec2 H=cm(h.xy,e)+cm(h.zw,vec2(e.x,-e.y)); vec2 iH=vec2(-H.y,H.x); vec2 dx=iH*k.x/l,dz=iH*k.y/l; o=vec4(H+vec2(-dx.y,dx.x),dz); }`;
const FT = HEAD + `uniform sampler2D tH; uniform int uP; uniform bool uV; out vec4 o; vec2 cm(vec2 a,vec2 b){return vec2(a.x*b.x-a.y*b.y,a.x*b.y+a.y*b.x);} void main(){ ivec2 p=ivec2(gl_FragCoord.xy); int i=uV?p.y:p.x,m=1<<uP,k=i&(m-1),j=((i>>(uP+1))<<uP)|k; int q=(i>>uP)&1; ivec2 a=uV?ivec2(p.x,j):ivec2(j,p.y),b=uV?ivec2(p.x,j+${N / 2}):ivec2(j+${N / 2},p.y); vec4 A=texelFetch(tH,a,0),B=texelFetch(tH,b,0); float t=PI*float(k)/float(m); vec2 w=vec2(cos(t),sin(t))*(q==1?-1.:1.); o=vec4(A.xy+cm(B.xy,w),A.zw+cm(B.zw,w)); }`;
const RS = HEAD + `uniform sampler2D tH; uniform float uL,uC,uG; out vec4 o; vec4 S(vec2 u){return textureLod(tH,u,0.);} float hh(vec2 x){ vec2 u=x; for(int i=0;i<5;i++){vec4 s=S(u);u=x+uC*s.yz/uL;} return S(u).x; } void main(){ vec2 x=gl_FragCoord.xy/${N}.,e=vec2(1./${N}.,0); vec2 u=x; for(int i=0;i<5;i++){vec4 s=S(u);u=x+uC*s.yz/uL;} float h=S(u).x; float d=uL*2./${N}.; vec2 g=vec2(hh(x+e)-hh(x-e),hh(x+e.yx)-hh(x-e.yx))/d; vec4 a=S(u+e),b=S(u-e),c=S(u+e.yx),f=S(u-e.yx); float xx=-uC*(a.y-b.y)/d,zz=-uC*(c.z-f.z)/d,xz=-uC*(c.y-f.y)/d; float J=(1.+xx)*(1.+zz)-xz*xz; o=vec4(h,g*uG,smoothstep(.70,.15,J)); }`;
export class Ocean {
  constructor(R, quad) {
    this.R = R; this.quad = quad; const rt = (t, mip) => new THREE.WebGLRenderTarget(N, N, { type: t, format: THREE.RGBAFormat, minFilter: mip ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter, magFilter: mip ? THREE.LinearFilter : THREE.NearestFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: mip, depthBuffer: false, anisotropy: mip ? 8 : 1 });
    this.a = rt(THREE.FloatType); this.b = rt(THREE.FloatType); this.L = [613, 97, 14.3]; const W = 12.5, dir = 2.2, cut = [0, 2 * Math.PI / 97 * 5, 2 * Math.PI / 14.3 * 5, 2 * Math.PI / 14.3 * 250];
    this.sp = this.L.map((L, i) => { const t = new THREE.DataTexture(spectrum(L, cut[i], cut[i + 1], W, dir, 11 + i * 7), N, N, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t; });
    this.out = this.L.map(() => rt(THREE.HalfFloatType, true)); const m = (f, u) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FS_VS, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false });
    this.ev = m(EV, { tH: { value: null }, uL: { value: 1 }, uT: { value: 0 } }); this.ft = m(FT, { tH: { value: null }, uP: { value: 0 }, uV: { value: false } }); this.rs = m(RS, { tH: { value: null }, uL: { value: 1 }, uC: { value: 1 }, uG: { value: 1 } });
  }
  update(t) {
    this.L.forEach((L, i) => {
      this.ev.uniforms.tH.value = this.sp[i]; this.ev.uniforms.uL.value = L; this.ev.uniforms.uT.value = t + 40; this.quad(this.ev, this.a); let s = this.a, d = this.b;
      for (const v of [false, true]) for (let p = 0; p < 9; p++) { this.ft.uniforms.tH.value = s.texture; this.ft.uniforms.uP.value = p; this.ft.uniforms.uV.value = v;[s, d] = [d, s]; this.quad(this.ft, s); }
      this.rs.uniforms.tH.value = s.texture; this.rs.uniforms.uL.value = L; this.rs.uniforms.uC.value = [1.15, 1.0, .75][i]; this.quad(this.rs, this.out[i]);
    });
  }
}
