// Scanned ground, rock and bark as two array textures. A: colour + height. N: normal xy, roughness, occlusion.
import * as THREE from 'three';
export const L = {}; const G = ['asphalt_02', 'asphalt_04', 'flower_scattered_asphalt', 'leafy_grass', 'sparse_grass', 'withered_grass', 'gravelly_sand', 'rock_boulder_dry', 'marble_cliff_04', 'leaves_forest_ground', 'forest_leaves_04', 'snow_02', 'asphalt_snow', 'rock_face_04', 'mossy_rock', 'stacked_stone_wall', 'sakura_bark', 'bark_platanus', 'pine_bark', 'rock_face_03', 'aerial_grass_rock', 'snow_01']; G.forEach((n, i) => L[n] = i);
const M = { rock_moss_set_01: ['1k', 'rough'], fern_02: ['1k', 'arm'], grass_medium_01: ['1k', 'arm'], shrub_04: ['1k', 'arm'], rock_face_01: ['2k', 'arm'] }; Object.keys(M).forEach((n, i) => L[n] = G.length + i); export const NL = G.length + Object.keys(M).length;
const img = async (u, S, cv) => { const b = await createImageBitmap(await (await fetch(u)).blob(), { resizeWidth: S, resizeHeight: S, resizeQuality: 'high', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); const c = cv.getContext('2d', { willReadFrequently: true }); c.globalCompositeOperation = 'copy'; c.drawImage(b, 0, 0, S, S); b.close(); return c.getImageData(0, 0, S, S).data; };
export function rawArray(E, S, n, fmt, H = S) { const gl = E.gl, t = new THREE.DataArrayTexture(null, S, H, n), tex = gl.createTexture(); E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, tex); const lv = Math.floor(Math.log2(Math.max(S, H))) + 1; gl.texStorage3D(gl.TEXTURE_2D_ARRAY, lv, fmt, S, H, n); const A = gl.TEXTURE_2D_ARRAY; gl.texParameteri(A, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(A, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(A, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(A, gl.TEXTURE_WRAP_T, gl.REPEAT); const x = gl.getExtension('EXT_texture_filter_anisotropic'); if (x) gl.texParameterf(A, x.TEXTURE_MAX_ANISOTROPY_EXT, 8); const p = E.r.properties.get(t); p.__webglTexture = tex; p.__webglInit = true; t._tex = tex; t._lv = lv; return t; }
export async function loadTex(E) { const S = 1024, gl = E.gl, A = rawArray(E, S, NL, gl.SRGB8_ALPHA8), N = rawArray(E, S, NL, gl.RGBA8); const cvs = [0, 1, 2, 3].map(() => { const c = document.createElement('canvas'); c.width = c.height = S; return c; });
  const put = (t, l, d) => { E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, t._tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, l, S, S, 1, gl.RGBA, gl.UNSIGNED_BYTE, d); };
  const one = async (l, u) => { const [d, n, r, h] = await Promise.all(u.slice(0, 4).map((x, i) => x ? img(x, S, cvs[i]) : null)); const arm = u[4]; const a = new Uint8Array(d.buffer.slice(0)), b = new Uint8Array(n.buffer.slice(0)); for (let i = 0; i < S * S * 4; i += 4) { a[i + 3] = h ? h[i] : 128; b[i + 2] = arm ? r[i + 1] : r[i]; b[i + 3] = arm ? r[i] : 255; } put(A, l, a); put(N, l, b); };
  for (const n of G) await one(L[n], ['diff', 'nor_gl', 'rough', 'disp'].map(k => `assets/tex/${n}_${k}.jpg`)); for (const n in M) { const [k, r] = M[n], b = `assets/m/${n}/textures/${n}_`; await one(L[n], [`${b}diff_${k}.jpg`, `${b}nor_gl_${k}.jpg`, `${b}${r}_${k}.jpg`, null, r === 'arm']); }
  for (const t of [A, N]) { E.r.state.bindTexture(gl.TEXTURE_2D_ARRAY, t._tex); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); } E.r.state.unbindTexture(); E.U.tA = { value: A }; E.U.tN = { value: N }; }
/** One glTF mesh as a three geometry. */
export async function model(name) { const b = `assets/m/${name}/`, g = await (await fetch(b + name + '.gltf')).json(), bin = await (await fetch(b + g.buffers[0].uri)).arrayBuffer(); const acc = i => { const a = g.accessors[i], v = g.bufferViews[a.bufferView], n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type], T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array }[a.componentType]; const o = (v.byteOffset || 0) + (a.byteOffset || 0), st = v.byteStride; if (st && st !== n * T.BYTES_PER_ELEMENT) { const out = new T(a.count * n), dv = new T(bin); for (let i = 0; i < a.count; i++) for (let k = 0; k < n; k++) out[i * n + k] = dv[(o + i * st) / T.BYTES_PER_ELEMENT + k]; return new THREE.BufferAttribute(out, n); } return new THREE.BufferAttribute(new T(bin.slice(o, o + a.count * n * T.BYTES_PER_ELEMENT)), n); };
  return g.meshes.map(m => { const p = m.primitives[0], q = new THREE.BufferGeometry(); q.setAttribute('position', acc(p.attributes.POSITION)); q.setAttribute('normal', acc(p.attributes.NORMAL)); q.setAttribute('uv', acc(p.attributes.TEXCOORD_0)); q.setIndex(acc(p.indices)); return q; }); }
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
