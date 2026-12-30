// Scanned ground, rock and bark as two array textures. A: colour + height. N: normal xy, roughness, occlusion.
import * as THREE from 'three';
export const L = {}; const G = ['leafy_grass', 'sparse_grass', 'withered_grass', 'gravelly_sand', 'rock_boulder_dry', 'marble_cliff_04', 'leaves_forest_ground', 'forest_leaves_04', 'snow_02', 'rock_face_04', 'mossy_rock', 'sakura_bark', 'pine_bark', 'rock_face_03', 'aerial_grass_rock', 'snow_01']; G.forEach((n, i) => L[n] = i);
export const KIT = ['coastal_cliff_01', 'coastal_cliff_02', 'coastal_cliff_04', 'mountainside', 'namaqualand_cliff_02', 'rock_face_02', 'namaqualand_boulder_04']; KIT.forEach((n, i) => L[n] = G.length + i); export const NL = G.length + KIT.length; L.bark_platanus = L.pine_bark;
const img = async (u, S, cv) => { const b = await createImageBitmap(await (await fetch(u)).blob(), { resizeWidth: S, resizeHeight: S, resizeQuality: 'high', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); const c = cv.getContext('2d', { willReadFrequently: true }); c.globalCompositeOperation = 'copy'; c.drawImage(b, 0, 0, S, S); b.close(); return c.getImageData(0, 0, S, S).data; };
export function rawArray(E, S, n, fmt, H = S) { const gl = E.gl, t = new THREE.DataArrayTexture(null, S, H, n), tex = gl.createTexture(); E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, tex); const lv = Math.floor(Math.log2(Math.max(S, H))) + 1; gl.texStorage3D(gl.TEXTURE_2D_ARRAY, lv, fmt, S, H, n); const A = gl.TEXTURE_2D_ARRAY; gl.texParameteri(A, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(A, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(A, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(A, gl.TEXTURE_WRAP_T, gl.REPEAT); const x = gl.getExtension('EXT_texture_filter_anisotropic'); if (x) gl.texParameterf(A, x.TEXTURE_MAX_ANISOTROPY_EXT, 8); const p = E.r.properties.get(t); p.__webglTexture = tex; p.__webglInit = true; t._tex = tex; t._lv = lv; return t; }
export async function loadTex(E) { const S = 1024, gl = E.gl, A = rawArray(E, S, NL, gl.SRGB8_ALPHA8), N = rawArray(E, S, NL, gl.RGBA8); const cvs = [0, 1, 2, 3].map(() => { const c = document.createElement('canvas'); c.width = c.height = S; return c; });
  const put = (t, l, d) => { E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, t._tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, l, S, S, 1, gl.RGBA, gl.UNSIGNED_BYTE, d); };
  const one = async (l, u) => { const [d, n, r, h] = await Promise.all(u.slice(0, 4).map((x, i) => x ? img(x, S, cvs[i]) : null)); const arm = u[4]; const a = new Uint8Array(d.buffer.slice(0)), b = new Uint8Array(n.buffer.slice(0)); for (let i = 0; i < S * S * 4; i += 4) { a[i + 3] = h ? h[i] : 128; b[i + 2] = arm ? r[i + 1] : r[i]; b[i + 3] = arm ? r[i] : 255; } put(A, l, a); put(N, l, b); };
  for (const n of G) await one(L[n], ['diff', 'nor_gl', 'rough', 'disp'].map(k => `assets/tex/${n}_${k}.jpg`)); for (const n of KIT) await one(L[n], [`assets/kit/${n}_diff.jpg`, `assets/kit/${n}_nor_gl.jpg`, `assets/kit/${n}_arm.jpg`, null, true]);
  for (const t of [A, N]) { E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, t._tex); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); } E.r.state.unbindTexture(); E.U.tA = { value: A }; E.U.tN = { value: N }; }
/** One simplified scan as a geometry. */
export async function kit(name) { const b = await (await fetch(`assets/kit/${name}.bin`)).arrayBuffer(), [nv, ni] = new Uint32Array(b, 0, 2), n8 = new Int8Array(b, 8 + nv * 20, nv * 3), N = new Float32Array(nv * 3); for (let i = 0; i < nv * 3; i++) N[i] = n8[i] / 127; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b, 8, nv * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(b, 8 + nv * 12, nv * 2), 2)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(b, 8 + nv * 20 + Math.ceil(nv * 3 / 4) * 4, ni), 1)); return g; }
export const TEX = /* glsl */`
uniform sampler2DArray tA,tN;
struct Tx{ vec3 c; float h; vec3 n; float r; float ao; };
Tx tx(float l,vec2 u){ vec4 a=texture(tA,vec3(u,l)),b=texture(tN,vec3(u,l)); Tx t; t.c=a.rgb; t.h=a.a; t.n=vec3(b.xy*2.-1.,0.); t.n.z=sqrt(max(.05,1.-dot(t.n.xy,t.n.xy))); t.r=b.z; t.ao=b.w; return t; }
Tx mixT(Tx a,Tx b,float k){ a.c=mix(a.c,b.c,k); a.h=mix(a.h,b.h,k); a.n=mix(a.n,b.n,k); a.r=mix(a.r,b.r,k); a.ao=mix(a.ao,b.ao,k); return a; }
// the same picture laid twice, turned and shifted, mixed by noise so no tile repeats
Tx txx(float l,vec2 u){ float k=ss(.40,.60,vn(u*.73)+.25*(vn(u*3.1)-.5)); Tx a=tx(l,u); mat2 m=mat2(.7547,.656,-.656,.7547); Tx b=tx(l,m*u*.87+vec2(.37,.71)); b.n.xy=b.n.xy*m; float w=sat(k+(b.h-a.h)*1.2*(1.-abs(2.*k-1.))); return mixT(a,b,w); }
Tx hmix(Tx a,Tx b,float k){ float w=ss(-.18,.18,(b.h-.5)*.5-(a.h-.5)*.5+(k-.5)*1.5); w=mix(w,k,.0); if(k<=0.) w=0.; if(k>=1.) w=1.; return mixT(a,b,w); }
// three projections, normal in world space
struct Tw{ vec3 c; float h; vec3 n; float r; };
Tw tri3(float l,vec3 p,vec3 n,float s){ vec3 w=pow(abs(n),vec3(5.)); w/=w.x+w.y+w.z; Tw o; o.c=vec3(0.); o.h=0.; o.r=0.; vec3 g=vec3(0.); 
  if(w.x>.02){ Tx t=tx(l,vec2(p.z,p.y)*s); o.c+=t.c*w.x; o.h+=t.h*w.x; o.r+=t.r*w.x; g+=vec3(0.,t.n.y,t.n.x)*w.x; }
  if(w.y>.02){ Tx t=tx(l,p.xz*s); o.c+=t.c*w.y; o.h+=t.h*w.y; o.r+=t.r*w.y; g+=vec3(t.n.x,0.,-t.n.y)*w.y; }
  if(w.z>.02){ Tx t=tx(l,vec2(p.x,p.y)*s+.37); o.c+=t.c*w.z; o.h+=t.h*w.z; o.r+=t.r*w.z; g+=vec3(t.n.x,t.n.y,0.)*w.z; } o.n=g; return o; }
float triH(float l,vec3 p,vec3 n,float s,float lod){ vec3 w=pow(abs(n),vec3(5.)); w/=w.x+w.y+w.z; return textureLod(tA,vec3(vec2(p.z,p.y)*s,l),lod).a*w.x+textureLod(tA,vec3(p.xz*s,l),lod).a*w.y+textureLod(tA,vec3(vec2(p.x,p.y)*s+.37,l),lod).a*w.z; }
// tangent-space normal without stored tangents

#ifdef FS
vec3 bump(vec3 N,vec3 wp,vec2 uv,vec3 t){ vec3 a=dFdx(wp),b=dFdy(wp); vec2 c=dFdx(uv),d=dFdy(uv); vec3 q1=cross(b,N),q0=cross(N,a); vec3 T=q1*c.x+q0*d.x,B=q1*c.y+q0*d.y; float k=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20)); return normalize(T*k*t.x+B*k*t.y+N*t.z); }
#endif
`;
