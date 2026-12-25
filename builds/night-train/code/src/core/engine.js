import * as THREE from 'three';
import { NOISE, SAMPLE } from './glsl.js';
import { G, pmat } from './mats.js';
const HF = THREE.HalfFloatType, FL = THREE.FloatType;
const FSQ = new THREE.PlaneGeometry(2, 2), FCAM = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const quad = new THREE.Mesh(FSQ, null); quad.frustumCulled = false; const qs = new THREE.Scene(); qs.add(quad);
const VS = `out vec2 uv0; void main(){ uv0=uv; gl_Position=vec4(position.xy,0.,1.); }`;
const pass = (fs, uniforms, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: `precision highp float; precision highp int; in vec2 uv0; ${o.mrt ? '' : 'layout(location=0) out vec4 O;'}\n${fs}`, uniforms, depthTest: o.depthTest ?? false, depthWrite: o.depthWrite ?? false, depthFunc: THREE.AlwaysDepth, blending: o.blending ?? THREE.NoBlending, ...(o.mat || {}) });
export const halton = (i, b) => { let f = 1, r = 0; i++; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const VIEW = `
uniform sampler2D tDepth; uniform mat4 uP; uniform mat4 uPI; uniform vec2 uNF;
float eyeZ(float d){ float z=d*2.-1.; return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x)); }
vec3 vpos(vec2 uv,float d){ vec4 p=uPI*vec4(uv*2.-1.,d*2.-1.,1.); return p.xyz/p.w; }
vec2 proj(vec3 p){ vec4 c=uP*vec4(p,1.); return c.xy/c.w*.5+.5; }
`;
export class Film {
  constructor(canvas, w, h) {
    this.w = w; this.h = h;
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(w, h, false); r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.BasicShadowMap; r.info.autoReset = false;
    r.debug.onShaderError = (gl, prog, vs, fs) => { const e = [gl.getShaderInfoLog(vs), gl.getShaderInfoLog(fs), gl.getProgramInfoLog(prog)].join('\n'); const src = gl.getShaderSource(gl.getShaderInfoLog(fs) ? fs : vs).split('\n'); const ln = [...e.matchAll(/ERROR: \d+:(\d+)/g)].slice(0, 4).map(m => { const n = +m[1]; return src.slice(Math.max(0, n - 2), n + 1).map((s, i) => (n - 1 + i) + ': ' + s.slice(0, 260)).join('\n'); }); console.error('SHADER', e.slice(0, 900), '\n' + ln.join('\n--\n')); };
    const rt = (o = {}) => new THREE.WebGLRenderTarget(o.w || w, o.h || h, { type: o.type || HF, count: o.count || 1, minFilter: o.f || THREE.LinearFilter, magFilter: o.f || THREE.LinearFilter, depthBuffer: !!o.depth, depthTexture: o.dt || null, generateMipmaps: false });
    const dt = new THREE.DepthTexture(w, h, FL); dt.minFilter = dt.magFilter = THREE.NearestFilter;
    this.gb = rt({ count: 5, depth: true, dt }); this.dt = dt; this.gb.textures[3].minFilter = this.gb.textures[3].magFilter = THREE.NearestFilter;
    this.gi = rt({ count: 2 }); this.comp0 = rt(); this.comp1 = rt({ depth: true }); this.vol = rt(); this.acc = rt({ type: FL });
    this.bl = []; for (let i = 0, a = w >> 1, b = h >> 1; i < 7 && b > 4; i++, a >>= 1, b >>= 1) this.bl.push([rt({ w: a, h: b }), rt({ w: a, h: b })]);
    const T = this.gb.textures; const U = this.U = {
      uI: { value: 0 }, uN: { value: 1 }, uP: { value: new THREE.Matrix4() }, uPI: { value: new THREE.Matrix4() }, uNF: { value: new THREE.Vector2() }, uRes: { value: new THREE.Vector2(w, h) },
      tDir: { value: T[0] }, tIndD: { value: T[1] }, tIndS: { value: T[2] }, tNrm: { value: T[3] }, tAlb: { value: T[4] }, tDepth: { value: dt },
      uGIR: { value: 3 }, uGIK: { value: 1 }, uSSR: { value: 12 }, uFocus: { value: 5 }, uCoc: { value: 0 }, uThick: { value: .35 }, uClamp: { value: 90 } };
    this.pLit = pass(`uniform sampler2D tDir,tIndD; void main(){ O=vec4(texture(tDir,uv0).rgb+texture(tIndD,uv0).rgb,1.); }`, U);
    this.lit = rt();
    // Screen-space bounce light, ambient shadowing and glossy reflections. One sub-frame is noisy; the accumulation smooths it.
    this.pGI = pass(`layout(location=0) out vec4 oD; layout(location=1) out vec4 oS;
      uniform sampler2D tLit,tNrm,tAlb,tIndS; uniform vec2 uRes; uniform float uGIR,uSSR,uThick; ${SAMPLE} ${VIEW}
      void main(){ float d=textureLod(tDepth,uv0,0.).r; vec4 nr=textureLod(tNrm,uv0,0.); oD=vec4(0,0,0,1); oS=vec4(0,0,0,1); if(d>=1.||dot(nr.xyz,nr.xyz)<.1) return;
        vec3 p=vpos(uv0,d), n=normalize(nr.xyz), v=normalize(p); vec4 alb=textureLod(tAlb,uv0,0.);
        vec3 t=normalize(abs(n.y)<.9?cross(n,vec3(0,1,0)):cross(n,vec3(1,0,0))), b=cross(n,t);
        vec3 sum=vec3(0); float miss=0.; const int R=3, S=9;
        if(alb.a<.95) for(int k=0;k<R;k++){ vec2 u=r2(k*3+1); float ph0=6.2831853*u.x, st=sqrt(u.y); vec3 dir=normalize(t*cos(ph0)*st+b*sin(ph0)*st+n*sqrt(max(0.,1.-u.y)));
          float j=r1(k+20); float L=uGIR; bool hit=false; vec3 o=p+n*(.004-p.z*.0008);
          for(int i=0;i<S;i++){ float a=(float(i)+j)/float(S); a*=a; vec3 q=o+dir*L*a; if(q.z>-.02) break; vec2 uv=proj(q); if(uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.) break;
            float sz=-eyeZ(textureLod(tDepth,uv,0.).r); float dz=sz-q.z; if(dz>.002-q.z*.0006 && dz<uThick+L*a*.35){ vec3 hn=textureLod(tNrm,uv,0.).xyz; if(dot(hn,hn)>.1&&dot(hn,dir)<.15) sum+=min(textureLod(tLit,uv,0.).rgb,vec3(24.)); hit=true; break; } }
          if(!hit) miss+=1.; } else miss=float(R);
        oD=vec4(sum/float(R),miss/float(R));
        float rg=nr.w; if(rg<.55){ vec2 u=r2(41); float a=rg*rg; float c=sqrt((1.-u.y)/(1.+(a*a-1.)*u.y)); float s=sqrt(max(0.,1.-c*c)); float ph1=6.2831853*u.x; vec3 hN=normalize(t*cos(ph1)*s+b*sin(ph1)*s+n*c); vec3 dir=reflect(v,hN); if(dot(dir,n)<0.) dir=reflect(dir,n);
          float j=r1(77); const int S2=22; vec3 o=p+n*(.004-p.z*.001); float L=uSSR; float pa=0.; 
          for(int i=0;i<S2;i++){ float a2=(float(i)+j)/float(S2); a2*=a2; vec3 q=o+dir*L*a2; if(q.z>-.02) break; vec2 uv=proj(q); if(uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.) break;
            float dz=-eyeZ(textureLod(tDepth,uv,0.).r)-q.z; float st2=L*(a2-pa); if(dz>.0015-q.z*.0008&&dz<uThick*.6+st2*1.2){
              float lo=pa,hi=a2; for(int m=0;m<4;m++){ float md=.5*(lo+hi); vec3 qq=o+dir*L*md; vec2 u2=proj(qq); if(-eyeZ(textureLod(tDepth,u2,0.).r)-qq.z>0.) hi=md; else lo=md; } uv=proj(o+dir*L*hi);
              vec2 e=smoothstep(vec2(0.),vec2(.06),uv)*smoothstep(vec2(0.),vec2(.06),1.-uv); float fd=e.x*e.y; oS=vec4(min(textureLod(tLit,uv,0.).rgb,vec3(60.))*fd,1.-fd); break; } pa=a2; } }
        else oS=vec4(0,0,0,mix(1.,miss/float(R),.8)); }`, { ...U, tLit: { value: this.lit.texture } }, { mrt: true });
    this.pComp = pass(`uniform sampler2D tDir,tIndD,tIndS,tNrm,tAlb,tG0,tG1,tDepth; uniform vec2 uRes; uniform float uGIK; uniform mat4 uPI;
      void main(){ vec3 c=texture(tDir,uv0).rgb; float d=texture(tDepth,uv0).r; gl_FragDepth=d; vec4 nr=texture(tNrm,uv0); if(d<1.&&dot(nr.xyz,nr.xyz)>.1){ vec4 al=texture(tAlb,uv0),g=texture(tG0,uv0),s=texture(tG1,uv0);
        vec4 pp=uPI*vec4(uv0*2.-1.,d*2.-1.,1.); vec3 v=normalize(pp.xyz/pp.w); float f=pow(clamp(1.-abs(dot(v,normalize(nr.xyz))),0.,1.),5.);
        vec3 F0=mix(vec3(.04),al.rgb,al.a); vec3 F=F0+(max(vec3(1.-nr.w),F0)-F0)*f;
        c+=texture(tIndD,uv0).rgb*g.a+al.rgb*(1.-al.a)*g.rgb*uGIK+texture(tIndS,uv0).rgb*s.a+F*s.rgb; } O=vec4(c,1.); }`, { ...U, tG0: { value: this.gi.textures[0] }, tG1: { value: this.gi.textures[1] } }, { depthTest: true, depthWrite: true });
    const ACC = `uniform sampler2D tC,tAlb; uniform vec2 uRes; uniform float uFocus,uCoc,uClamp,uK; ${SAMPLE} ${VIEW}
      void main(){ float z=eyeZ(texture(tDepth,uv0).r); float coc=uCoc*abs(1./uFocus-1./max(z,.05)); float r=min(coc/sqrt(float(uN))*1.7,48.); if(textureLod(tAlb,uv0,0.).a>1.5) r=0.; vec3 c=textureLod(tC,uv0,0.).rgb; if(r>.7){ c=vec3(0.); float ws=0.; float ro=r1(90)*6.2831853, r9=r1(91); for(int i=0;i<10;i++){ float a=ro+float(i)*2.39996; float q=sqrt((float(i)+r9)/10.)*r; vec2 uv=uv0+vec2(cos(a),sin(a))*q/uRes; float zs=eyeZ(textureLod(tDepth,uv,0.).r); float cs=uCoc*abs(1./uFocus-1./max(zs,.05))/sqrt(float(uN))*1.7; float w=clamp(cs-q+1.,.02,1.); c+=min(textureLod(tC,uv,0.).rgb,vec3(90.))*w; ws+=w; } c/=ws; } c=clamp(c,vec3(0.),vec3(1e4)); float m=max(c.r,max(c.g,c.b)); c*=min(1.,uClamp/max(m,1e-4)); O=vec4(max(c,vec3(0.))*uK/float(uN),1.); }`; this.pAcc = pass(ACC, { ...U, tC: { value: null }, uK: { value: 1 } }, { blending: THREE.CustomBlending, mat: { blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true } });
    this.pDown = pass(`uniform sampler2D t; uniform vec2 px; uniform float first; vec3 s(vec2 o){ vec3 c=texture(t,uv0+o*px).rgb; if(first>.5){ float m=max(c.r,max(c.g,c.b)); c*=1./(1.+m*.04); } return c; }
      void main(){ vec3 c=s(vec2(0))*.125; c+=(s(vec2(-1,-1))+s(vec2(1,-1))+s(vec2(-1,1))+s(vec2(1,1)))*.125; c+=(s(vec2(-2,0))+s(vec2(2,0))+s(vec2(0,-2))+s(vec2(0,2)))*.0625; c+=(s(vec2(-2,-2))+s(vec2(2,-2))+s(vec2(-2,2))+s(vec2(2,2)))*.03125; O=vec4(c,1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } });
    this.pUp = pass(`uniform sampler2D t,t2; uniform vec2 px; uniform float k; void main(){ vec3 c=vec3(0); for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++) c+=texture(t,uv0+vec2(x,y)*px).rgb*float((2-abs(x))*(2-abs(y)))/16.; O=vec4(texture(t2,uv0).rgb+c*k,1.); }`, { t: { value: null }, t2: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } });
    this.pFinal = pass(`uniform sampler2D tC,tB; uniform vec2 uRes; uniform float uExp,uBloom,uSat,uCon,uVig,uGrain,uSeed,uCA,uFade; uniform vec3 uLift,uGain,uShad,uHigh; ${NOISE}
      vec3 aces(vec3 v){ const mat3 A=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777); const mat3 B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); v=A*v; vec3 a=v*(v+.0245786)-.000090537, b=v*(.983729*v+.4329510)+.238081; return clamp(B*(a/b),0.,1.); }
      void main(){ vec2 q=uv0-.5; float r2=dot(q*vec2(1.,uRes.y/uRes.x)*1.15,q*vec2(1.,uRes.y/uRes.x)*1.15); vec2 ca=q*r2*uCA; vec3 c=vec3(texture(tC,uv0+ca).r,texture(tC,uv0).g,texture(tC,uv0-ca).b); vec3 b=texture(tB,uv0).rgb;
        c=mix(c,b,uBloom); c+=b*vec3(1.,.42,.18)*uBloom*.22; c*=uExp; c*=mix(1.,smoothstep(.62,.0,r2*1.25),uVig);
        float l=dot(c,vec3(.2126,.7152,.0722)); c=max(mix(vec3(l),c,uSat),0.); c=c*uGain+uLift*.02; float w=smoothstep(.02,.6,l); c*=mix(uShad,uHigh,w);
        c=pow(max(c,0.)/.18,vec3(uCon))*.18; c=aces(c*1.15); c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));
        float g=h12(gl_FragCoord.xy+uSeed*vec2(17.3,9.1))+h12(gl_FragCoord.yx*1.03+uSeed*vec2(5.3,29.7)+77.)-1.; float L2=dot(c,vec3(.3,.6,.1)); c+=g*uGrain*(.35+.65*sqrt(clamp(L2,0.,1.))*(1.-.5*L2)); O=vec4(c*uFade,1.); }`,
      { tC: { value: this.acc.texture }, tB: { value: this.bl[0][1].texture }, uRes: { value: new THREE.Vector2(w, h) }, uExp: { value: 1 }, uBloom: { value: .08 }, uSat: { value: 1.05 }, uCon: { value: 1.05 }, uVig: { value: .6 }, uGrain: { value: .035 }, uSeed: { value: 0 }, uCA: { value: .012 }, uFade: { value: 1 }, uLift: { value: new THREE.Vector3() }, uGain: { value: new THREE.Vector3(1, 1, 1) }, uShad: { value: new THREE.Vector3(1, 1, 1) }, uHigh: { value: new THREE.Vector3(1, 1, 1) } });
    this.pCopy = pass(`uniform sampler2D tC; void main(){ O=texture(tC,uv0); }`, { tC: { value: null } });
    this.pScale = pass(ACC, { ...U, tC: { value: null }, uK: { value: 1 } }); // same lens blur, drawn into the doorway picture
    this.volCache = new Map(); this.cam = new THREE.PerspectiveCamera(45, w / h, .03, 400);
  }
  blit(mat, target) { this.r.setRenderTarget(target); quad.material = mat; this.r.render(qs, FCAM); }
  /** Raymarched air for a world. code defines: vec4 air(vec3 ro, vec3 rd, float tmax, float j) returning light and transmittance. */
  volPass(world) {
    if (!world.air) return null; if (this.volCache.has(world)) return this.volCache.get(world);
    const extra = world.air.uniforms || {}; const decl = Object.entries(extra).map(([k, v]) => `uniform ${v.type} ${k};`).join('\n');
    const m = pass(`uniform sampler2D tC; uniform mat4 uCW; uniform vec3 uCP; uniform float uT; ${NOISE} ${SAMPLE} ${VIEW} ${decl}
      bool lit(sampler2D s, mat4 M, vec3 p, out vec2 suv){ vec4 q=M*vec4(p,1.); q.xyz/=q.w; suv=q.xy; if(q.w<0.||q.x<0.||q.y<0.||q.x>1.||q.y>1.||q.z>1.) return false; return texture(s,q.xy).r>q.z-.0008; }
      ${world.air.code}
      void main(){ float d=texture(tDepth,uv0).r; vec3 vp=vpos(uv0,d); float t=length(vp); vec3 rd=normalize((uCW*vec4(normalize(vp),0.)).xyz); vec4 a=air(uCP,rd,d>=1.?1e4:t,r1(60)); O=vec4(texture(tC,uv0).rgb*a.a+a.rgb,1.); }`,
      { ...this.U, tC: { value: this.comp1.texture }, uCW: { value: new THREE.Matrix4() }, uCP: { value: new THREE.Vector3() }, uT: G.uT, ...extra });
    this.volCache.set(world, m); return m;
  }
  /** Compiles every material at once on worker threads. Call after the world is built and before the first frame. */
  async warm(world, t = 0) {
    const { r, cam } = this; if (!this.dummy) { const pm = new THREE.PMREMGenerator(r); this.dummy = pm.fromScene(new THREE.Scene(), 0, .1, 10, { size: 256 }).texture; pm.dispose(); }
    world.scene.environment ||= this.dummy; world.update(t, 0, 1, () => .5, world.camera(t)); cam.layers.enableAll(); r.setRenderTarget(this.gb); this.volPass(world); const extra = new THREE.Scene();
    for (const m of [this.pGI, this.pComp, this.pAcc, this.pFinal, this.pLit, this.pUp, this.pDown, this.pCopy, this.pScale, this.volPass(world)]) if (m) { const q = new THREE.Mesh(FSQ, m); extra.add(q); }
    world.scene.traverse(o => { if (o.isMesh && o.castShadow) for (const m of [o.customDepthMaterial, o.customDistanceMaterial]) if (m) { const q = o.isInstancedMesh ? new THREE.InstancedMesh(o.geometry, m, 1) : new THREE.Mesh(o.geometry, m); extra.add(q); } });
    await Promise.all([r.compileAsync(world.scene, cam), r.compileAsync(extra, cam)]); cam.layers.set(0);
  }
  bakeEnv(world, positions = [world.envPos || new THREE.Vector3(0, 1.6, 0)], bounces = 2) {
    G.uGB.value = 0; const pm = new THREE.PMREMGenerator(this.r); const ac = this.r.autoClear; this.r.autoClear = true;
    for (let b = 0; b < bounces; b++) { this.r.shadowMap.needsUpdate = true; const e = pm.fromScene(world.scene, 0, .05, 600, { size: 256, position: positions[0] }); const old = world.env; world.env = e; world.scene.environment = e.texture; if (old) old.dispose(); }
    if (!world.cube) world.cube = new THREE.WebGLCubeRenderTarget(512, { type: HF, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const cc = new THREE.CubeCamera(.05, 600, world.cube); cc.position.copy(positions[0]); this.r.shadowMap.needsUpdate = true; cc.update(this.r, world.scene);
    world.scene.environmentIntensity = world.envK ?? 1; pm.dispose(); this.r.autoClear = ac; G.uGB.value = 1;
  }
  /** Renders one jittered sub-frame of a world from camera state c. Returns the texture holding linear light. rect limits drawing to part of the frame. */
  sub(world, c, t, ti, i, spp, rnd, rect) {
    const { r, U, cam, w, h } = this, sh = world.look || {};
    U.uN.value = spp; U.uI.value = i; G.uT.value = ti; U.uGIR.value = sh.giR ?? 3; U.uGIK.value = sh.giK ?? 1; U.uSSR.value = sh.ssr ?? 12; U.uThick.value = sh.thick ?? .35; U.uClamp.value = (sh.clamp ?? 45) / (sh.exp ?? 1);
    if (!world.env && world.envK !== 0) { const te = world.envT ?? world.t ?? t; world.update(te, 0, 1, (d) => halton(0, 2)); this.bakeEnv(world); }
    r.setClearColor(0, 0); const all = [this.gb, this.lit, this.gi, this.comp0, this.comp1, this.vol]; for (const T of all) { T.scissorTest = !!rect; if (rect) T.scissor.set(...rect); else T.scissor.set(0, 0, w, h); }
    world.cam = c; world.update(ti, i, spp, rnd, c);
    cam.fov = c.fov; cam.near = c.near ?? .03; cam.far = c.far ?? 200; cam.position.copy(c.pos); cam.up.set(0, 1, 0); cam.lookAt(c.target); if (c.roll) cam.rotateZ(c.roll);
    const focus = c.focus ?? 5, ap = c.aperture ?? 0; const la = halton(i, 2) * 6.2831853, lr = Math.sqrt(halton(i, 3)) * ap; const lx = Math.cos(la) * lr, ly = Math.sin(la) * lr;
    const f = h / (2 * Math.tan(cam.fov * Math.PI / 360)); // pixels per unit slope
    const jx = halton(i, 5) - .5, jy = halton(i, 7) - .5;
    cam.setViewOffset(w, h, jx - lx * f / focus, jy + ly * f / focus, w, h); cam.updateMatrixWorld(); const m = cam.matrixWorld; cam.position.add(new THREE.Vector3(m.elements[0], m.elements[1], m.elements[2]).multiplyScalar(lx)).add(new THREE.Vector3(m.elements[4], m.elements[5], m.elements[6]).multiplyScalar(ly)); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
    U.uP.value.copy(cam.projectionMatrix); U.uPI.value.copy(cam.projectionMatrixInverse); U.uNF.value.set(cam.near, cam.far); U.uFocus.value = focus; U.uCoc.value = ap * f;
    cam.layers.set(0); if (world.pre) world.pre(r, cam, i, rnd);
    r.shadowMap.autoUpdate = true; r.setRenderTarget(this.gb); r.setClearColor(0, 0); r.clear(true, true, false); r.render(world.scene, cam); r.shadowMap.autoUpdate = false;
    this.blit(this.pLit, this.lit); this.blit(this.pGI, this.gi);
    r.setRenderTarget(this.comp1); r.clear(true, true, false); this.blit(this.pComp, this.comp1);
    if (world.transparent !== false) {
      this.pCopy.uniforms.tC.value = this.comp1.texture; this.blit(this.pCopy, this.comp0);
      world.scene.traverse(ob => { const u = ob.material?.uniforms; if (u?.tScene) { u.tScene.value = this.comp0.texture; u.tDepth.value = this.dt; u.uRes.value.set(w, h); u.uNF.value.set(cam.near, cam.far); if (world.cube) u.uCube.value = world.cube.texture; } });
      cam.layers.set(1); r.setRenderTarget(this.comp1); const bg = world.scene.background; world.scene.background = null; r.render(world.scene, cam); world.scene.background = bg;
    }
    const vp = this.volPass(world); if (vp) { vp.uniforms.uCW.value.copy(cam.matrixWorld); vp.uniforms.uCP.value.copy(cam.position); if (world.air.update) world.air.update(vp.uniforms, ti); this.blit(vp, this.vol); }
    return vp ? this.vol.texture : this.comp1.texture;
  }
  /** Renders frame at time t into the canvas, blending spp jittered sub-frames. */
  render(world, t, o = {}) {
    const { r, w, h } = this, spp = o.spp || 32, shutter = (o.shutter ?? world.shutter ?? .5) / 30;
    r.setRenderTarget(this.acc); r.setClearColor(0, 0); if (!(o.from > 0)) r.clear(true, false, false); // later chunks add to the same frame
    const from = o.from ?? 0, to = o.to ?? spp;
    for (let i = from; i < to; i++) {
      const ti = t + shutter * ((i + .5) / spp - .5); const rnd = d => (halton(i, [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37][d % 12]) + d * .3819) % 1;
      this.pAcc.uniforms.uK.value = 1; this.pAcc.uniforms.tC.value = this.sub(world, world.camera(ti), t, ti, i, spp, rnd); this.blit(this.pAcc, this.acc);
    }
    if (to >= spp) this.post(world, t, o);
  }
  /** Renders a film frame. dir.at(t) names the world the camera is in and, if a doorway or window shows another world, that world and its camera. */
  renderFilm(dir, t, o = {}) {
    const { r, w, h } = this, spp = o.spp || 32; r.setRenderTarget(this.acc); r.setClearColor(0, 0); if (!(o.from > 0)) r.clear(true, false, false); const from = o.from ?? 0, to = o.to ?? spp; const shutter = (o.shutter ?? dir.shutter(t)) / 30;
    if (!this.portalRT) this.portalRT = new THREE.WebGLRenderTarget(w, h, { type: HF, depthBuffer: false });
    for (let i = from; i < to; i++) {
      const ti = t + shutter * ((i + .5) / spp - .5); const rnd = d => (halton(i, [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37][d % 12]) + d * .3819) % 1; const S = dir.at(ti);
      if (S.next) { const e = S.next.look.exp ?? 1; this.pScale.uniforms.uK.value = e * spp; this.pScale.uniforms.tC.value = this.sub(S.next, S.nextCam, t, ti, i, spp, rnd, S.rect && S.rect(w, h)); this.blit(this.pScale, this.portalRT); }
      const e = S.main.look.exp ?? 1; PORTAL.tPortal.value = S.next ? this.portalRT.texture : null; PORTAL.uPK.value = S.next ? 1 / e : 0; PORTAL.uPR.value.set(w, h);
      this.pAcc.uniforms.uK.value = e; this.pAcc.uniforms.tC.value = this.sub(S.main, S.cam, t, ti, i, spp, rnd); this.blit(this.pAcc, this.acc);
    }
    if (to >= spp) this.post({ look: { ...dir.grade(t), exp: 1 } }, t, o);
  }
  post(world, t, o = {}) {
    const L = world.look || {}, F = this.pFinal.uniforms; let src = this.acc.texture, sw = this.w, sh = this.h;
    this.bl.forEach(([a], i) => { const D = this.pDown.uniforms; D.t.value = src; D.px.value.set(1 / sw, 1 / sh); D.first.value = i ? 0 : 1; this.blit(this.pDown, a); src = a.texture; sw = a.width; sh = a.height; });
    const n = this.bl.length; let up = this.bl[n - 1][0]; for (let i = n - 2; i >= 0; i--) { const D = this.pUp.uniforms; D.t.value = up.texture; D.t2.value = this.bl[i][0].texture; D.px.value.set(1 / up.width, 1 / up.height); D.k.value = L.bloomSpread ?? .9; this.blit(this.pUp, this.bl[i][1]); up = this.bl[i][1]; }
    const s = L.bloomSpread ?? .9; let nrm = 0; for (let i = 0; i < n; i++) nrm += s ** i;
    F.uExp.value = L.exp ?? 1; F.uBloom.value = (L.bloom ?? .1) / nrm * 2.2; F.uSat.value = L.sat ?? 1.06; F.uCon.value = L.con ?? 1.06; F.uVig.value = L.vig ?? .6; F.uGrain.value = L.grain ?? .03; F.uSeed.value = Math.round(t * 30) % 997; F.uFade.value = o.fade ?? 1;
    F.uShad.value.set(...(L.shad || [1, 1, 1])); F.uHigh.value.set(...(L.high || [1, 1, 1])); F.uLift.value.set(...(L.lift || [0, 0, 0])); F.uCA.value = L.ca ?? .012; this.blit(this.pFinal, null);
  }
}
/** What a doorway or window shows: the other world, already rendered from the same camera. */
export const PORTAL = { tPortal: { value: null, type: 'sampler2D' }, uPK: { value: 0, type: 'float' }, uPR: { value: new THREE.Vector2(1, 1), type: 'vec2' } };
/** Opaque material for the surface of a doorway. fallback: emissive colour shown while no other world is loaded. */
export const portalMat = (fallback = [0, 0, 0]) => pmat({ name: 'portal', color: 0, rough: 1, env: 0, double: true, uniforms: PORTAL, tail: 'gAlb.a=2.; gl_FragColor=vec4(min(emi,vec3(400.)),1.); gInd=vec4(0.); gSpec=vec4(0.);', S: `emi=uPK>0.?textureLod(tPortal,gl_FragCoord.xy/uPR,0.).rgb*uPK:vec3(${fallback.map(x => x.toFixed(3))});` });
/** A fixed set of shadowed point lights that hop between many lamps from one sub-frame to the next. */
export class LampPool {
  constructor(scene, n, { size = 512, near = .04, far = 14, bias = -.002, nbias = .01 } = {}) { this.src = []; this.l = []; for (let i = 0; i < n; i++) { const p = new THREE.PointLight(0xffffff, 1, 0, 2); p.castShadow = true; p.shadow.mapSize.set(size, size); p.shadow.camera.near = near; p.shadow.camera.far = far; p.shadow.bias = bias; p.shadow.normalBias = nbias; p.layers.enableAll(); scene.add(p); this.l.push(p); } }
  add(pos, color, power, radius = .03) { this.src.push({ pos, color: new THREE.Color(color), power, radius }); return this.src[this.src.length - 1]; }
  update(i, rnd, cam) {
    const n = this.l.length; let S = this.src; if (!S.length) return;
    // choose lamps in proportion to how much light they give near the camera
    const wt = S.map(s => s.power * Math.max(s.color.r, s.color.g, s.color.b) / (3 + s.pos.distanceToSquared(cam.pos) * .25)); const tot = wt.reduce((a, b) => a + b, 0);
    for (let k = 0; k < n; k++) { let u = ((halton(i, 2) + k) / n) % 1 * tot, j = 0; while (j < S.length - 1 && u > wt[j]) { u -= wt[j]; j++; } const s = S[j], p = this.l[k], pr = wt[j] / tot; const a = rnd(3 + k) * 6.2831853, z = rnd(6 + k) * 2 - 1, q = Math.sqrt(1 - z * z); p.position.set(s.pos.x + Math.cos(a) * q * s.radius, s.pos.y + z * s.radius, s.pos.z + Math.sin(a) * q * s.radius); p.color.copy(s.color); p.intensity = s.power / (pr * n); }
  }
}
