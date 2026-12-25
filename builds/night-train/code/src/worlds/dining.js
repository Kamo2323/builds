import * as THREE from 'three';
import { pmat, tmat, G } from '../core/mats.js';
import { LampPool } from '../core/engine.js';
import { Builder, V, mtx, box, rbox, cyl, sph, torus, lathe, slathe, tube, vtube, para, extrude, shape, archPts, warp, mulberry, TAU, lerp, ss, upTo } from '../core/geo.js';
import { wood, brass, velvet, linen, china, silver, glass, glows, glowMat, Ember } from '../core/lib.js';
import { gangway, AP } from './gangway.js';
import { camera, ember as emberAt, emberOn, lampK, LAMPK, arrive, doorOpen, hush } from './dining-time.js';
import { banquet } from './dining-banquet.js';
import { trees } from './dining-trees.js';

const L = 22, W = 1.7, BAY = 2.4, N = 9, Z0 = -1.4; // bays run toward -z
export const tableProfile = () => {};
export default async function dining(film) {
  const scene = new THREE.Scene(), rnd = mulberry(7);
  const drops = [], loose = []; // loose: everything that can leave the tables, {k: kind, m: resting place, s: side, i: bay, f: cover}
  const B = new Builder(), S = new Builder(); // S = no shadow
  const M = { wz: wood('z'), wy: wood('y'), wx: wood('x'), burlY: wood('y', { dark: [.045, .014, .005], mid: [.21, .075, .02], light: [.42, .18, .06], scale: 1.6 }), brass: brass(), brassD: brass({ rough: .34, color: 0xb98238 }), velvet: velvet(0xa01226, 0xff6a58), curtain: velvet(0x7c0a1c, 0xff5038), linen: linen(), china: china(), silver: silver() };
  const carpet = pmat({ name: 'carpet', color: 0xffffff, rough: 1, sheen: .6, sheenColor: 0xff8060, sheenRough: .5, hf: 420, H: `return .0016*vn(p*vec3(420.,1.,420.))+.0012*fbm(p*60.);`,
    S: `vec2 q=vec2(P.x,P.z); float x=abs(q.x); vec3 red=vec3(.19,.008,.018), navy=vec3(.010,.014,.05), gold=vec3(.42,.22,.06), cream=vec3(.5,.38,.22); col=red;
      vec2 c=vec2(x,mod(q.y,.8)-.4); float a=atan(c.y,c.x), r=length(c*vec2(1.,.8)); float pet=.17+.05*cos(a*8.); float l=.006;
      if(r<pet) col=navy; if(abs(r-pet)<l) col=gold; float p2=.09+.025*cos(a*8.+3.14); if(r<p2) col=red*1.6; if(abs(r-p2)<l*.7) col=gold; if(r<.03) col=cream; 
      vec2 d=vec2(x-.31,mod(q.y+.4,.8)-.4); float r3=length(d); float a3=atan(d.y,d.x); float p3=.085+.03*cos(a3*5.+1.); if(r3<p3) col=mix(navy,vec3(.03,.10,.07),.6); if(abs(r3-p3)<l*.7) col=gold; if(r3<.025) col=gold;
      float vine=abs(x-.2-.05*sin(q.y*15.7)); if(vine<.005&&r>pet+.01&&r3>p3) col=gold*.8; float lf=length(vec2(x-.2-.05*sin(q.y*15.7),mod(q.y,.1)-.05)*vec2(1.,.6)); if(lf<.014&&r>pet+.01&&r3>p3) col=vec3(.06,.12,.05);
      if(x>.42){ col=navy; float e=mod(q.y,.12)-.06; if(abs(abs(x-.485)+abs(e)-.035)<.007) col=gold; if(abs(x-.485)+abs(e)<.016) col=cream*.8; } if(abs(x-.42)<.006||abs(x-.55)<.006) col=gold; if(x>.57) col=red*.6;
      float t=vn(vec3(q*330.,1.)); col*=.55+.7*t; col*=.75+.4*fbm(vec3(q*3.,2.));` });
  const parquet = pmat({ name: 'parquet', rough: .3, clearcoat: .7, ccRough: .12, S: `vec2 q=vec2(P.x,P.z)*7.; float k=floor(q.x); q.y+=mod(k,2.)*.5+k*.37; vec2 id=vec2(k,floor(q.y*.3)); vec2 f=vec2(fract(q.x),fract(q.y*.3)); float g=h12(id); float n=fbm(vec3(P.x*60.,P.z*4.,g*20.)); col=mix(vec3(.04,.014,.006),vec3(.16,.06,.022),n*.7+g*.4); col*=smoothstep(0.,.03,f.x)*smoothstep(1.,.97,f.x)*smoothstep(0.,.01,f.y); rgh=.25+.2*n;` });
  // painted vault: midnight blue with gold-leaf stars and ribs of ornament
  const vault = pmat({ name: 'vault', rough: .55, S: `float a=P.x, z=P.z; vec2 q=vec2(vLp.y*1.0,0.); vec3 blue=vec3(.016,.045,.17); vec2 uvv=vec2(P.x*1.0,P.z); col=blue*(.6+.8*fbm(P*3.)); 
      vec2 g=uvv*9.; vec2 i=floor(g), f=fract(g)-.5; vec2 o=(h22(i)-.5)*.5; float sz=h12(i+4.); vec2 d=f-o; float rr=length(d), an=atan(d.y,d.x); float st=smoothstep(.0,.02,(.05+.13*sz*sz)*(.55+.45*pow(abs(cos(an*2.5)),6.))-rr); 
      float zz=abs(mod(z+1.4+1.2,2.4)-1.2); float mz=mod(z+1.4,2.4)-1.2; float R=length(vec2(P.x,mz)); float med=0.; med=max(med,smoothstep(.008,.004,abs(R-.52))); med=max(med,smoothstep(.006,.003,abs(R-.47))); float aa=atan(mz,P.x); med=max(med,smoothstep(.012,.006,abs(R-(.33+.09*cos(aa*12.))))*step(R,.46)); med=max(med,smoothstep(.01,.005,abs(sin(aa*8.))*R*.35)*step(.52,R)*step(R,.75)); if(R<.5) st=0.;
      float e=smoothstep(.02,.012,abs(abs(P.x)-1.42)); e=max(e,smoothstep(.006,.003,abs(abs(P.x)-1.36))); float k=clamp(max(max(st,med),e),0.,1.); col=mix(col,vec3(1.,.68,.26),k); mtl=k; rgh=mix(.6,.27+.2*fbm(P*30.),k);` });
  const panel = pmat({ name: 'panel', rough: .35, clearcoat: 1, ccRough: .07, S: `// marquetry: burl field, brass line inlay, fan motif
      vec3 q=P; float n=fbm(q*vec3(7.,7.,7.)+vSeed*13.); float n2=fbm(q*16.+n*3.); col=mix(vec3(.10,.032,.009),vec3(.42,.17,.05),smoothstep(.25,.75,n2)); col*=.7+.5*vn(q*vec3(90.,30.,90.));
      vec2 u=vec2(q.z,q.y); vec2 hs=vec2(.92,.30); vec2 b=hs-abs(u); float bd=min(b.x,b.y); float ln=smoothstep(.0045,.003,abs(bd-.05))+smoothstep(.0025,.0015,abs(bd-.066)); 
      vec2 c=vec2(abs(u.x),u.y+.235); float r=length(c), a=atan(c.y,c.x); float fan=0.; if(r<.36&&c.y>0.){ float s=fract(a/3.14159*13.); float lobe=.30+.035*abs(sin(a*13.)); fan=step(r,lobe); if(fan>.5){ col=mix(vec3(.05,.016,.006),vec3(.55,.30,.11),step(.5,fract(a/3.14159*6.5)))*(.6+.6*n2);} ln+=smoothstep(.004,.002,abs(r-lobe))+smoothstep(.003,.0015,abs(sin(a*13.))*r*.077)*fan+smoothstep(.003,.0015,abs(r-.09)); }
      if(bd<.05) col=mix(vec3(.02,.008,.004),vec3(.08,.03,.012),n); ln=clamp(ln,0.,1.); col=mix(col,vec3(.95,.62,.24),ln); mtl=ln; rgh=mix(.35,.2,ln);` });

  // ---- shell
  S.add(parquet, box(W * 2, .04, L), mtx([0, -.02, -L / 2]));
  B.add(carpet, box(1.24, .016, L), mtx([0, .008, -L / 2]));
  const R = (W * W + .8 * .8) / (2 * .8), cy = 3.35 - R; // vault arc
  const vg = para((u, v) => { const x = lerp(W, -W, u); return [x, cy + Math.sqrt(R * R - x * x), -v * L]; }, 40, 2); S.add(vault, vg);
  const winW = 1.46, winH = 1.28, winY = 1.02, half = .115;
  for (const s of [-1, 1]) {
    // lower wall and frieze
    S.add(M.wz, box(.05, .98, L), mtx([s * (W + .02), .49, -L / 2]), { seed: s }); S.add(M.wz, box(.05, .26, L), mtx([s * (W + .02), 2.46, -L / 2]), { seed: s + 3 });
    B.add(M.wz, rbox(.07, .05, L, .015), mtx([s * (W - .02), .985, -L / 2]), { seed: 5 }); B.add(M.wz, rbox(.06, .14, L, .02), mtx([s * (W - .02), .07, -L / 2]), { seed: 6 }); B.add(M.brass, cyl(.007, .007, L, 8), mtx([s * (W - .058), .99, -L / 2], [Math.PI / 2, 0, 0]));
    // cornice with hidden warm strip
    const cor = shape([[0, 0], [.03, 0], [.05, .03], [.11, .05], [.14, .1], [.14, .13], [0, .13]]); const cg = extrude(cor, L); B.add(M.wz, cg, mtx([s * W, 2.46, s > 0 ? 0 : -L], [0, s > 0 ? Math.PI : 0, 0])); 
    B.add(M.brass, cyl(.009, .009, L, 8), mtx([s * (W - .145), 2.588, -L / 2], [Math.PI / 2, 0, 0])); S.add(cove, box(.05, .012, L - .1), mtx([s * (W - .07), 2.6, -L / 2]));
    // luggage rail
    for (const y of [2.33]) B.add(M.brass, cyl(.011, .011, L, 10), mtx([s * (W - .22), y, -L / 2], [Math.PI / 2, 0, 0]));
    for (let i = 0; i <= N; i++) {
      const z = Z0 + BAY / 2 - i * BAY; // pillar between bays
      if (z > 0 || z < -L) continue;
      B.add(M.burlY, rbox(.07, 1.5, .34, .02), mtx([s * (W - .015), 1.75, z]), { seed: i + s * 10 }); B.add(M.brass, box(.004, 1.36, .006), mtx([s * (W - .052), 1.75, z - .12])); B.add(M.brass, box(.004, 1.36, .006), mtx([s * (W - .052), 1.75, z + .12]));
      B.add(M.brass, rbox(.05, .035, .38, .01), mtx([s * (W - .03), 2.44, z])); B.add(M.brass, rbox(.05, .035, .38, .01), mtx([s * (W - .03), 1.04, z]));
      const br = tube([[0, 0, 0], [-.05, .03, 0], [-.13, .02, 0], [-.18, -.03, 0], [-.2, .02, 0]], .008, 20, 8); B.add(M.brass, br, mtx([s * (W - .04), 2.31, z], [0, s > 0 ? 0 : Math.PI, 0]));
      // sconce: tulip shade on a curled arm
      const arm = tube([[0, -.12, 0], [-.05, -.15, 0], [-.11, -.12, 0], [-.12, -.04, 0]], .007, 24, 8); const F = mtx([s * (W - .055), 1.86, z], [0, s > 0 ? 0 : Math.PI, 0]); B.push(F); B.add(M.brass, arm); B.add(M.brass, slathe([[0, 0], [.035, .005], [.045, .02], [.02, .05], [.008, .09]], 24, 16), mtx([-.0, -.12, 0], [0, 0, Math.PI / 2])); B.add(M.brass, slathe([[.0, 0], [.014, .0], [.03, .02], [.026, .03]], 24, 12), mtx([-.12, -.045, 0])); B.pop();
      S.push(F); S.add(tulip, slathe([[.018, 0], [.045, .03], [.04, .07], [.052, .105], [.066, .12]], 32, 20), mtx([-.12, -.03, 0])); S.pop();
      lamp(V(s * (W - .175), 1.88, z), 0xff9a48, 1.3, .03);
      // roof rib
      const rib = para((u, v) => { const x = lerp(-W, W, u), a = v * 4, k = [[0, -.09], [-.05, -.09], [-.05, .09], [0, .09], [0, .09]][Math.min(4, Math.floor(a))]; const y = cy + Math.sqrt(R * R - x * x); return [x, y + k[0], k[1]]; }, 40, 4);
      if (s > 0) { B.add(M.wx, warp(rib, () => {}), mtx([0, .0, z]), { seed: i }); for (const o of [-.07, .07]) B.add(M.brass, tube([...Array(21)].map((_, k) => { const x = lerp(-W, W, k / 20); return [x, cy + Math.sqrt(R * R - x * x) - .052, o]; }), .006, 60, 6), mtx([0, 0, z])); }
    }
    for (let i = 0; i < N; i++) bay(s, Z0 - i * BAY, i);
  }
  // ---- one bay: window, curtains, panel, table, chairs
  function bay(s, z, i) {
    const X = s * (W - .01);
    S.add(M.burlY, extrude(shape([[-BAY / 2, .96], [BAY / 2, .96], [BAY / 2, 2.5], [-BAY / 2, 2.5]], [archPts(winW + .02, winH + .02, .42, 24, 0, winY + .02)]), .03), mtx([s * (W + .012), 0, z], [0, -s * Math.PI / 2, 0]), { seed: i * 3 + s });
    B.add(panel, rbox(.03, .68, 1.92, .01), mtx([X, .56, z]), { seed: i + s * 7 + 20 });
    // arched window surround
    const fr = extrude(shape(archPts(winW + .2, winH + .14, .5, 24), [archPts(winW, winH, .42, 24, 0, .05)]), .05, .012, 3, 24); B.add(M.wy, fr, mtx([s * W, winY - .02, z], [0, -s * Math.PI / 2, 0]), { seed: i + s });
    const bead = archPts(winW, winH, .42, 24, 0, .05).map(p => [p[0], p[1], 0]); B.add(M.brass, tube(bead, .011, 160, 8, true), mtx([s * (W - .055), winY - .02, z], [0, -s * Math.PI / 2, 0]));
    B.add(M.brass, box(.012, .014, winW), mtx([s * (W - .01), winY + .86, z])); for (const k of [-1, 0, 1]) B.add(M.brass, box(.012, .36, .012), mtx([s * (W - .01), winY + 1.04, z + k * .36]));
    // curtains: gathered at a tie, falling to the sill
    for (const e of [-1, 1]) {
      const cu = para((u, v) => { const y = lerp(2.36, .93, v), tie = Math.exp(-(((y - 1.36) / .2) ** 2)), wid = lerp(.44, .11, tie) * (y < 1.36 ? lerp(1, .62, ss(1.36, .95, y)) : 1); const f = Math.sin(u * TAU * 6.5 + Math.sin(y * 5) * .5 + i) * (.026 - .012 * tie) + Math.sin(u * TAU * 13 + 2) * .005; const swag = (1 - tie) * .03 * Math.sin(v * 3); return [-(.075 + f + .03 * tie + swag), y, e * (.86 - u * wid)]; }, 90, 40);
      B.add(M.curtain, cu, mtx([s * W, 0, z], [0, s > 0 ? 0 : Math.PI, 0]), { seed: i + e }); B.add(M.brassD, torus(.07, .012, 32, 8), mtx([s * (W - .1), 1.36, z + e * .8], [Math.PI / 2, 0, 0], [1, 1.1, 1]));
      B.add(M.brassD, slathe([[0, 0], [.016, -.01], [.02, -.03], [.012, -.045], [.02, -.06], [.024, -.14], [0, -.142]], 16, 20), mtx([s * (W - .17), 1.33, z + e * .78]));
    }
    B.add(M.brass, cyl(.012, .012, 1.9, 10), mtx([s * (W - .08), 2.37, z], [Math.PI / 2, 0, 0]));
    // pelmet
    B.add(M.curtain, para((u, v) => { const zz = lerp(-.93, .93, u); const sc = .16 + .09 * Math.abs(Math.sin(u * Math.PI * 3)); return [-(.12 + .015 * Math.sin(u * TAU * 22) * (.3 + v)), 2.44 - v * sc, zz]; }, 180, 8), mtx([s * W, 0, z], [0, s > 0 ? 0 : Math.PI, 0]), { seed: i });
    table(s, z, i); for (const f of [-1, 1]) chair(s * 1.08, z + f * .83, f, i);
  }
  function chair(x, z, f, i) { // f: +1 back toward +z
    B.push(mtx([x, 0, z], [0, f > 0 ? 0 : Math.PI, 0]));
    const seed = i * 3 + f + x;
    B.add(M.velvet, warp(new THREE.BoxGeometry(.6, .14, .5, 24, 4, 20), v => { const e = (1 - (v.x / .3) ** 6) * (1 - (v.z / .25) ** 6); if (v.y > 0) v.y += .045 * Math.max(0, e) ** .4 - .02; v.x *= 1 - .02 * (1 - e); }), mtx([0, .43, .02]), { seed });
    // buttoned back
    const back = para((u, v) => { const x = (u - .5) * .6, y = v * .72; const top = .5 + .06 * Math.cos((u - .5) * Math.PI); const yy = v * top; const gx = x / .1, gy = yy / .1; const a = (gx + gy) / 2, b = (gx - gy) / 2; const da = Math.abs(a - Math.round(a)), db = Math.abs(b - Math.round(b)); const ridge = Math.min(da, db), btn = Math.hypot(da, db); const edge = Math.min(1, Math.min(u, 1 - u, v, 1 - v) * 14); const puff = (.045 * Math.sqrt(Math.min(1, ridge * 3.2)) + .02 * Math.min(1, btn * 2)) * edge; return [x, .5 + yy, -.02 - puff - .02 * edge + v * .1]; }, 72, 84);
    B.add(M.velvet, back, mtx([0, 0, .22]), { seed }); const bo = []; for (let a = -3; a <= 3; a++) for (let b = 0; b <= 8; b++) if ((a + b) % 2 === 0 && b > 0 && b * .1 < .5 && Math.abs(a) < 3) bo.push(mtx([a * .1, .5 + b * .1, .19 + b * .1 / .56 * .1], [0, 0, 0], .011)); for (const m of bo) B.add(M.brassD, sph(1, 8, 6), m);
    B.add(M.velvet, para((u, v) => { const x = (u - .5) * .6, top = .5 + .06 * Math.cos((u - .5) * Math.PI); return [-x, .5 + v * top, .03 + v * .1]; }, 20, 10), mtx([0, 0, .22]), { seed });
    const rim = [...Array(25)].map((_, k) => { const u = k / 24; if (u < .3) return [-.31, .3 + u / .3 * .7, .22 + (u / .3 * .7 - .2) / .56 * .1]; if (u > .7) return [.31, .3 + (1 - u) / .3 * .7, .22 + ((1 - u) / .3 * .7 - .2) / .56 * .1]; const q = (u - .3) / .4; return [lerp(-.31, .31, q), 1.0 + .08 * Math.sin(q * Math.PI), .315]; }); B.add(M.wy, tube(rim, .024, 90, 10), undefined, { seed });
    for (const e of [-1, 1]) { B.add(M.wy, tube([[e * .29, .36, -.2], [e * .3, .22, -.22], [e * .28, .1, -.2], [e * .3, .0, -.23]], .022, 16, 8), undefined, { seed }); B.add(M.wy, tube([[e * .29, .36, .22], [e * .3, .2, .25], [e * .3, .0, .32]], .022, 16, 8), undefined, { seed });
      B.add(M.wy, tube([[e * .31, .72, .24], [e * .33, .74, .05], [e * .33, .72, -.12], [e * .31, .66, -.18], [e * .3, .5, -.16], [e * .3, .36, -.18]], .02, 30, 8), undefined, { seed }); B.add(M.velvet, rbox(.055, .035, .22, .015), mtx([e * .33, .755, .03]), { seed }); }
    B.add(M.wx, rbox(.62, .06, .5, .02), mtx([0, .345, .02]), { seed }); B.pop();
  }

  function table(s, z, i) {
    const x = s * 1.12, H = .76; B.push(mtx([x, 0, z]));
    // cloth: flat top, fluted skirt
    const hw = .5, hd = .42; const per = u => { u = (u % 1) * 4; const r = .05; const k = Math.floor(u), f = u - k; const c = [[-1, -1], [1, -1], [1, 1], [-1, 1]]; const a = c[k], b = c[(k + 1) % 4]; return [lerp(a[0], b[0], f) * hw, lerp(a[1], b[1], f) * hd, k, f]; };
    B.add(M.linen, para((u, v) => { const [px, pz, k, f] = per(u); const cor = Math.pow(Math.abs(f - .5) * 2, 6); const dr = v * .34 * (1 + .28 * cor); const n = k % 2 ? [k === 1 ? 1 : -1, 0] : [0, k === 0 ? -1 : 1]; const w = v ** .8 * (.012 + .03 * cor) * Math.sin(f * TAU * 5 + k + i) + v * .02 + v * cor * .05; return [px + n[0] * w + Math.sign(px) * cor * v * .02, H - dr, pz + n[1] * w + Math.sign(pz) * cor * v * .02]; }, 240, 16), undefined, { seed: i });
    B.add(M.linen, new THREE.BoxGeometry(hw * 2, .008, hd * 2), mtx([0, H - .003, 0])); B.add(M.wy, slathe([[.2, 0], [.19, .03], [.06, .07], [.045, .2], [.06, .35], [.05, .7]], 24, 30));
    for (const f of [-1, 1]) { // two covers
      const cx = -s * .02, cz = f * .235; B.push(mtx([cx, H + .002, cz], [0, f > 0 ? 0 : Math.PI, 0]));
      const put = (k, m) => loose.push({ k, m: B.top.clone().multiply(m || mtx()), s, i, f }); const cl = f * s > 0; put('charger'); put('plate', mtx([0, .014, 0]));
      if (cl) { put('cloche', mtx([0, .024, 0])); put('pudding', mtx([0, .021, 0])); } else { put('napkin', mtx([0, .024, 0], [0, i, 0])); put('ring', mtx([0, .055, 0], [Math.PI / 2, 0, 0])); }
      const fork = [[-.155, 0], [-.18, .005]], knife = [[.155, 0], [.18, .004]];
      for (const [k] of fork) put('fork', mtx([k, .003, 0]));
      for (const [k] of knife) put('knife', mtx([k, .004, 0])); B.pop();
      loose.push({ k: 'goblet', m: mtx([x - s * .3, H + .001, z + f * .13]), s, i, f }, { k: 'flute', m: mtx([x - s * .235, H + .001, z + f * .06]), s, i, f });
    }
    // lamp
    B.push(mtx([-s * .1, H, 0])); B.add(M.brass, slathe([[.0, .0], [.06, 0], [.062, .008], [.04, .018], [.016, .035], [.012, .06], [.024, .085], [.012, .11], [.008, .16], [.008, .235]], 32, 50)); B.add(M.brass, sph(.008, 10, 8), mtx([0, .335, 0])); B.add(M.brass, torus(.095, .003, 40, 6), mtx([0, .205, 0], [Math.PI / 2, 0, 0])); B.add(M.brass, torus(.05, .003, 40, 6), mtx([0, .32, 0], [Math.PI / 2, 0, 0])); B.pop();
    S.push(mtx([x - s * .1, H, z])); S.add(shade, para((u, v) => { const a = u * TAU, r = lerp(.05, .095, v) * (1 + .03 * Math.sin(a * 36)) + .008 * Math.sin(v * Math.PI) * -1; return [Math.cos(a) * r, .32 - v * .115, -Math.sin(a) * r]; }, 220, 6)); S.pop();
    for (let k = 0; k < 40; k++) { const a = k / 40 * TAU; B.add(M.brassD, cyl(.0011, .0015, .022, 5), mtx([-s * .1 + Math.cos(a) * .096, H + .193, Math.sin(a) * .096])); }
    lamp(V(x - s * .1, H + .26, z), 0xffa050, 1.55, .05);
    // roses in a silver cup
    B.push(mtx([s * .27, H, 0])); B.add(M.silver, slathe([[0, 0], [.03, 0], [.012, .015], [.012, .03], [.035, .05], [.042, .09], [.046, .1]], 32, 30)); for (let k = 0; k < 6; k++) { const a = k * 2.4, r = .012 + .006 * k; B.push(mtx([Math.cos(a) * r, .115 + .012 * (k % 3), Math.sin(a) * r], [Math.sin(a) * .5, 0, -Math.cos(a) * .5])); for (let q = 0; q < 9; q++) { const b = q * 2.39996, rr = .003 + q * .0021; B.add(rose, petal, mtx([Math.cos(b) * rr, .002 - q * .0008, Math.sin(b) * rr], [0, -b, -.9 + q * .13], .7 + q * .06), { tint: k % 2 ? 0xffffff : 0xffb0a0, seed: q }); } B.pop(); } for (let k = 0; k < 9; k++) { const a = k * .7; B.add(leaf, petal, mtx([Math.cos(a) * .035, .097, Math.sin(a) * .035], [0, -a, .9], [1.2, 1.7, 1])); } B.pop(); B.pop();
  }
  function lamp(p, c, k, r) { (dining._l ||= []).push([p, c, k, r]); }
  // ---- chandeliers
  for (let i = 0; i < 5; i++) { const z = Z0 - BAY * (i === 4 ? 7 : i * 2), y0 = 3.3; B.push(mtx([0, y0, z]));
    B.add(M.brass, slathe([[0, 0], [.1, 0], [.11, -.02], [.05, -.04], [.012, -.07], [.012, -.16], [.035, -.19], [.05, -.22], [.03, -.26], [.012, -.3], [.02, -.33], [0, -.36]], 32, 60));
    for (const [r, y] of [[.27, -.24], [.17, -.17], [.12, -.34]]) { B.add(M.brass, torus(r, .008, 64, 8), mtx([0, y, 0], [Math.PI / 2, 0, 0])); const n = Math.round(r * 150); for (let k = 0; k < n; k++) { const a = k / n * TAU; const len = 4 + (r === .27 ? 2 : 0) - (k % 2) * 2; for (let q = 0; q < len; q++) drops.push({ i, z, m: mtx([Math.cos(a) * r, y0 + y - .016 - q * .021, z + Math.sin(a) * r], [0, a + q, 0], q === len - 1 ? [.009, .017, .009] : .0075), seed: rnd() }); } }
    for (let k = 0; k < 6; k++) { const a = k / 6 * TAU; B.add(M.brass, tube([[0, -.27, 0], [Math.cos(a) * .12, -.3, Math.sin(a) * .12], [Math.cos(a) * .27, -.24, Math.sin(a) * .27], [Math.cos(a) * .27, -.19, Math.sin(a) * .27]], .006, 24, 8)); S.add(candle, slathe([[0, .055], [.004, .045], [.011, .02], [.009, .003], [0, 0]], 12, 14), mtx([Math.cos(a) * .27, y0 - .185, z + Math.sin(a) * .27])); for (let q = 1; q < 12; q++) { const t = q / 12; const p = [Math.cos(a) * lerp(.02, .27, t), y0 - .1 - .14 * t - .09 * Math.sin(t * Math.PI), z + Math.sin(a) * lerp(.02, .27, t)]; drops.push({ i, z, m: mtx(p, [q, a, 0], .0065), seed: rnd() }); } }
    B.pop(); lamp(V(0, y0 - .2, z), 0xffb468, 4.2, .2); }
  // ---- end wall with doorway glowing green, vines creeping through
  const ez = -L; const dw = AP.w, dh = AP.h; S.add(M.burlY, extrude(shape([[-W, 0], [W, 0], [W, 3.4], [-W, 3.4]], [archPts(dw, dh, dw / 2, 24, 0, .003)]), .06), mtx([0, 0, ez - .06])); 
  B.add(M.wy, extrude(shape(archPts(dw + .26, dh + .13, (dw + .26) / 2, 30), [archPts(dw, dh, dw / 2, 30, 0, .003)]), .05, .015, 3), mtx([0, 0, ez])); B.add(M.brass, tube(archPts(dw, dh, dw / 2, 30).slice(1).concat([[-dw / 2, 0]]).map(p => [p[0], p[1], 0]), .012, 160, 8), mtx([0, 0, ez + .065]));
  for (const e of [-1, 1]) { B.add(panel, rbox(.03, .68, 1.92, .01), mtx([e * 1.13, .56, ez + .01], [0, Math.PI / 2, 0], [1, 1, .5]), { seed: e }); B.add(M.brass, torus(.3, .008, 60, 8), mtx([e * 1.13, 1.7, ez + .01], [0, 0, 0], [1, 1.3, 1])); S.add(pmat({ name: 'mirror', color: 0xcfd6d8, metal: 1, rough: .06 }), new THREE.CircleGeometry(.29, 48), mtx([e * 1.13, 1.7, ez + .008], [0, 0, 0], [1, 1.3, 1])); }
  { const lv = [], r2 = mulberry(3); for (let k = 0; k < 15; k++) { const left = k % 2 ? 1 : -1; const pts = []; let p = V(left * (.44 + r2() * .06), r2() * 2.0, ez - .05), d = V(left * .4, (r2() - .3) * 1.2, .55).normalize(); for (let q = 0; q < 14; q++) { pts.push(p.clone()); d.add(V((r2() - .5) * .7, (r2() - .42) * .8, (r2() - .3) * .25)).normalize(); p.addScaledVector(d, .1 + r2() * .05); p.x = Math.sign(left) * Math.max(.46, Math.min(1.6, Math.abs(p.x))); p.y = Math.max(.03, Math.min(2.55, p.y)); p.z = Math.max(ez + .035, Math.min(ez + .1 + k * .13 * (p.y < .1 ? 1 : .15), p.z)); } const cu = new THREE.CatmullRomCurve3(pts); B.add(vine, vtube(cu, t => .009 * (1 - t * .75), 60, 6)); for (let q = 0; q < 46; q++) { const t = r2(), a = cu.getPointAt(t); lv.push({ m: mtx([a.x, a.y, a.z + .01], [r2() * 1.2 - .3, r2() * TAU, r2() * TAU], .8 + r2() * 1.3), tint: new THREE.Color().setHSL(.27 + r2() * .1, .7, .3 + r2() * .25).getHex() }); } } B.instance(leaf, ivy, lv); }

  B.build(scene); S.build(scene, { cast: false });
  // crystals and glassware
  const gw = gangway(scene, { front: false, fallback: [.02, .075, .07] });
  // window panes and the night outside
  for (const s of [-1, 1]) { const o = new THREE.Mesh(new THREE.PlaneGeometry(L + 6, 6), outside); o.position.set(s * 2.6, 1.6, -L / 2); o.rotation.y = -s * Math.PI / 2; prep(o); scene.add(o); const g = new THREE.Mesh(new THREE.PlaneGeometry(L, 1.5), pane); g.position.set(s * (W + .015), 1.7, -L / 2); g.rotation.y = -s * Math.PI / 2; g.layers.set(1); scene.add(g); }
  const pool = new LampPool(scene, 3, { size: 512, far: 9 }); const lamps = dining._l.map(l => { const o = pool.add(...l); o.p0 = o.power; return o; }); dining._l = null;
  const ember = new Ember(scene, 0xff7a22, .22); const eS = pool.add(V(), 0xff7020, 2.2, .02); const show = banquet(scene, { M, loose, drops, pool, lamps, R, cy, W, L });
  const gl = new THREE.PointLight(0x5ce0a4, 5, 7, 2); gl.position.set(0, 1.4, ez - .8); gl.layers.enableAll(); scene.add(gl);
  scene.add(glows([...Array(260)].map(() => ({ p: [(rnd() - .5) * 3, .5 + rnd() * 2.5, -rnd() * L], c: 0xffc080, s: .012, k: .05 + rnd() * .12 }))));
  const moon = new THREE.DirectionalLight(0x86b4ff, 1.5); moon.castShadow = true; moon.shadow.mapSize.set(2048, 2048); Object.assign(moon.shadow.camera, { left: -13, right: 13, top: 6, bottom: -6, near: .1, far: 30 }); moon.shadow.bias = -.0006; moon.shadow.normalBias = .02; moon.layers.enableAll(); const mdir = V(1, .82, -.42).normalize(); scene.add(moon, moon.target);
  const air = { uniforms: { uMd: { value: mdir, type: 'vec3' }, uE: { value: ember.pos, type: 'vec3' }, uDo: { value: 0, type: 'float' } }, code: `${LAMPK}
    float shaft(vec3 p){ float t=(1.7-p.x)/uMd.x; vec3 w=p+uMd*t; if(w.z>0.||w.z<-22.) return 0.; float zz=mod(w.z+1.4+1.2,2.4)-1.2; float y=w.y-1.05; float h=y<.86?.6:.6*sqrt(max(0.,1.-pow((y-.86)/.42,2.))); return smoothstep(h,h-.05,abs(zz))*smoothstep(0.,.04,y)*step(y,1.28); }
    vec4 air(vec3 ro,vec3 rd,float tm,float j){ tm=min(tm,24.); vec3 L=vec3(0); const int N=14; float T=1.; for(int i=0;i<N;i++){ float a=(float(i)+j)/float(N); float t=tm*a*a; float dt=tm*2.*a/float(N); vec3 p=ro+rd*t; if(abs(p.x)>1.72||p.y>3.35||p.z>0.||p.z<-22.) continue; float d=.030*(.5+fbm(p*vec3(1.6,2.4,1.6)+vec3(0.,-uT*.12,uT*.1))); vec3 s=vec3(.16,.34,.95)*3.*shaft(p); float zz=mod(p.z+1.4+1.2,2.4)-1.2; vec3 q=vec3(abs(p.x)-1.02,p.y-1.03,zz); s+=vec3(1.,.42,.12)*.055/(dot(q,q)+.05)*lampK(p.z); vec3 e=p-uE; s+=vec3(1.,.33,.08)*.03/(dot(e,e)+.02); vec3 g=p-vec3(0.,1.2,-22.); s+=vec3(.05,1.,.4)*(.05+.5*uDo)/(dot(g,g)+.5); s+=vec3(.10,.045,.02)*.35; L+=T*s*d*dt; T*=exp(-d*dt*.7); } return vec4(L,T); }` };
  const doors = glassDoors(scene, ez, M);
  const last = V(), nz = z => z > -22.65;
  const world = { scene, air, portalMesh: gw.portal, t: 9.6, envT: 14.5, envPos: V(0, 1.85, -14.6), envK: .85, look: { clamp: 7.5, exp: 0.7, giR: 2.6, giK: 1.25, bloom: .12, sat: 1.08, con: 1.12, shad: [.92, .96, 1.12], high: [1.04, 1, .94], vig: .75 },
    update(t, i, n, rr, c) {
      const on = emberOn(t), e = emberAt(t); last.copy(emberAt(t - .02)); ember.set(e); ember.vel.copy(last.sub(e)).multiplyScalar(6); ember.g.visible = ember.trail.visible = !!on; eS.pos.copy(e); eS.power = on * (2.2 + 4.5 * ss(6.6, 6.95, t) * (1 - ss(8.3, 9, t)));
      for (const l of lamps) l.power = l.p0 * lampK(l.pos.z, t); const o = doorOpen(t); doors.set(o); gl.intensity = 3.2 * o; air.uniforms.uDo.value = o; show.update(t, i, n, rr, c, e);
      { const a = rr(9) * TAU, q = .02 * Math.sqrt(rr(10)); moon.position.set(mdir.x + Math.cos(a) * q, mdir.y + Math.sin(a) * q, mdir.z + Math.sin(a) * q).multiplyScalar(14).add(V(0, 1, -10)); moon.target.position.set(0, 1, -10); moon.target.updateMatrixWorld(); }
      pool.update(i, rr, c || { pos: V(0, 1.5, -6) }); },
    camera };
  return world;
}
/** Two arched leaves of etched glass that swing away from the camera. */
function glassDoors(scene, ez, M) {
  const w = AP.w / 2 - .004, h = AP.h - .004, R = AP.w / 2, y0 = h - R; const half = (k, n = 22) => { const a = [[k, .004 + k], [w - k * .7, .004 + k]]; for (let i = 0; i <= n; i++) { const an = i / n * Math.PI / 2 * .999; a.push([w - k * .7 - 0 - (w - k * 1.7) * 0 + ((R - k) * Math.cos(an) - (R - k)) * 0 - (w - k * .7) + (w - k * .7) * 1, y0 + (R - k) * Math.sin(an)]); } return a; };
  // leaf coordinates: x from the hinge (0) to the meeting edge (w); the arch rises toward the meeting edge
  const leaf = k => { const a = [[k, .004 + k * 1.6], [w - k * .8, .004 + k * 1.6]]; const n = 24, top = x => y0 + Math.sqrt(Math.max(0, (R - k) ** 2 - (w - x) ** 2)); for (let i = 0; i <= n; i++) { const u = i / n, x = lerp(w - k * .8, k, u ** .7 * .999); a.push([x, top(x)]); } return a; };
  const g = [-1, 1].map(s => { const B = new Builder(), G2 = new THREE.Group(); const fr = extrude(shape(leaf(0), [leaf(.05)]), .026, .004, 2); B.add(M.wy, fr, mtx([0, 0, -.013]), { seed: 4 + s });
    for (const z of [-.02, .02]) B.add(M.brass, tube(leaf(.052).map(p => [p[0], p[1], z]), .004, 200, 6, true)); B.add(M.wx, rbox(w - .08, .05, .024, .006), mtx([w / 2, .72, 0]), { seed: 9 });
    B.add(M.brass, rbox(.03, .20, .006, .003), mtx([w - .032, 1.02, .02])); B.add(M.brass, tube([[w - .032, .94, .02], [w - .032, .95, .055], [w - .032, 1.09, .055], [w - .032, 1.10, .02]], .007, 30, 8)); for (const y of [.35, 1.45]) B.add(M.brass, cyl(.011, .011, .09, 12), mtx([0, y, .012]));
    B.build(G2); const pg = new THREE.Mesh(extrude(shape(leaf(.045)), .004), etched); pg.position.z = -.002; pg.layers.set(1); G2.add(pg); const O = new THREE.Group(); O.position.set(s * AP.w / 2, 0, ez - .004); O.scale.x = -s; O.add(G2); scene.add(O); return { O: G2, s }; });
  return { set(o) { for (const { O } of g) O.rotation.y = o * 1.56; } };
}
const etched = tmat({ double: true, vdecl: 'out vec3 vN; out vec3 vW; out vec3 vL;', vert: `vL=position; vec4 p=modelMatrix*vec4(position,1.); vW=p.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*p;`, decl: 'in vec3 vN; in vec3 vW; in vec3 vL;', frag: `
  vec2 q=vec2(vL.x-.476,vL.y); float x=-q.x; float fr=1.; vec2 c=vec2(x,q.y-1.32); float r=length(c), a=atan(c.x,c.y);
  // sunburst above, lily stems below, clear borders
  float clear=0.; float ray=abs(fract(a*6.366+.5)-.5)/6.366*r; if(r>.13&&r<.62&&q.y>1.32) clear=max(clear,smoothstep(.0045,.003,ray)); clear=max(clear,smoothstep(.004,.0025,abs(r-.13))); clear=max(clear,smoothstep(.003,.0018,abs(r-.145)));
  clear=max(clear,smoothstep(.0035,.002,abs(r-.36-.03*abs(sin(a*10.))))*step(1.32,q.y)); for(int i=0;i<3;i++){ float fi=float(i); float sx=.06+.13*fi+.05*sin(q.y*4.+fi*1.7)*(q.y-.75); float st=smoothstep(.0035,.002,abs(x-sx))*step(.78,q.y)*step(q.y,1.02+.12*fi); clear=max(clear,st); vec2 fl=vec2(x-(.06+.13*fi+.05*sin((1.05+.12*fi)*4.+fi*1.7)*(.30+.12*fi)),q.y-1.05-.12*fi); float fa=atan(fl.x,fl.y), fr2=length(fl); float pe=.045*(.45+.55*abs(cos(fa*2.5))); clear=max(clear,smoothstep(.0035,.002,abs(fr2-pe))); }
  if(q.y<.69){ vec2 g=vec2(x*8.,(q.y-.05)*8.); vec2 f=abs(fract(g)-.5); clear=max(clear,smoothstep(.03,.015,abs(f.x+f.y-.5)*.7)); clear=max(clear,smoothstep(.12,.10,length(fract(g)-.5))); }
  vec2 u0=gl_FragCoord.xy/uRes; vec3 bg=vec3(0.); float s0=h12(gl_FragCoord.xy+fract(uT*913.7)*vec2(83.,57.)); for(int i=0;i<6;i++){ float an=(float(i)+s0)*2.39996, rr=sqrt((float(i)+s0)/6.)*mix(.030,.0015,clear); bg+=texture(tScene,clamp(u0+vec2(cos(an)*uRes.y/uRes.x,sin(an))*rr,.001,.999)).rgb; } bg/=6.;
  vec3 N=normalize(vN), D=normalize(vW-cameraPosition); if(dot(N,D)>0.) N=-N; float cc=clamp(-dot(N,D),0.,1.); float F=.04+.96*pow(1.-cc,5.); vec3 R=reflect(D,N); vec3 rf=min(textureLod(uCube,vec3(-R.x,R.yz),mix(4.,0.,clear)).rgb,vec3(5.))*mix(.13,.8,clear);
  vec3 col=mix(bg*mix(vec3(.86,.93,.90),vec3(1.),clear)+mix(vec3(.010,.013,.012)+textureLod(uCube,vec3(-N.x,N.yz),6.).rgb*.10,vec3(0.),clear),rf,F); O=vec4(col,1.);` });
const prep = m => { const g = m.geometry, n = g.attributes.position.count; g.setAttribute('lp', g.attributes.position.clone()); g.setAttribute('tint', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3)); g.setAttribute('seed', new THREE.BufferAttribute(new Float32Array(n), 1)); return m; };
const shade = pmat({ name: 'shade', color: 0x2a0d04, rough: .8, double: true, S: `float v=(.32-P.y)/.115; float a=atan(P.z,P.x); float pl=.75+.25*sin(a*36.); float hot=exp(-pow((v-.55)*2.1,2.)); emi=mix(vec3(1.,.30,.07),vec3(1.,.62,.26),hot)*(.35+hot)*pl*2.6; if(v>.93||v<.05) emi*=.25; emi*=lampK(vWp.z);`, decl: LAMPK });
const cove = pmat({ name: 'cove', color: 0, rough: 1, env: 0, S: 'emi=vec3(1.,.366,.069)*4.*lampK(vWp.z);', decl: LAMPK });
const tulip = pmat({ name: 'tulip', color: 0, rough: 1, env: 0, S: 'emi=vec3(1.,.352,.08)*2.6*mix(.35,1.3,smoothstep(.1,.0,P.y))*(.75+.35*abs(sin(atan(P.z,P.x)*4.)))*lampK(vWp.z);', decl: LAMPK });
const candle = pmat({ name: 'flame', color: 0, S: `float v=P.y/.055; emi=mix(vec3(.6,.25,1.),vec3(1.,.62,.22),smoothstep(0.,.25,v))*12.*lampK(vWp.z);`, decl: LAMPK });
const rose = pmat({ name: 'rose', color: 0xb00a1c, rough: .6, double: true, transl: [.8, .2, .2], sheen: .5, sheenColor: 0xff8080, S: `col*=.6+.6*fbm(P*90.);` });
const leaf = pmat({ name: 'leaf', color: 0x3f8a2c, rough: .42, double: true, transl: [.9, 1., .3], S: `float r=abs(P.x); col*=.65+.6*fbm(P*50.+vSeed*9.); col=mix(col,col*1.6,smoothstep(.0014,.0,r));` });
const vine = pmat({ name: 'vine', color: 0x4a3a1c, rough: .8, H: `return .001*fbm(p*70.);` });
const petal = warp(new THREE.PlaneGeometry(.026, .03, 6, 6), v => { const t = (v.y + .015) / .03; v.x *= Math.sqrt(Math.max(.05, Math.sin(Math.PI * Math.min(.97, .15 + t * .8)))); v.z = -(v.x * v.x) * 26 + t * t * .008; v.y += .012; });
const ivy = warp(new THREE.PlaneGeometry(.05, .06, 8, 8), v => { const t = (v.y + .03) / .06; const w = Math.sin(Math.PI * Math.min(1, t * .85 + .12)) ** .7 * (1 - .5 * t); v.x *= Math.max(.02, w) * 1.25; v.z = Math.abs(v.x) * .35 - t * t * .012; v.y += .03; });
const outside = trees();
const pane = tmat({ vdecl: 'out vec3 vW; out vec3 vN;', vert: `vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w;`, decl: 'in vec3 vW; in vec3 vN;', frag: `vec3 D=normalize(vW-cameraPosition); float c=abs(dot(D,vN)); float F=.05+.95*pow(1.-c,5.); vec3 R=reflect(D,vN); vec3 e=textureLod(uCube,vec3(-R.x,R.yz),1.).rgb; float zz=mod(vW.z+1.4+1.2,2.4)-1.2; float ed=smoothstep(.45,.74,abs(zz))+smoothstep(1.45,1.0,vW.y); float fr=smoothstep(.45,.75,fbm(vec3(vW.zy*26.,1.))*.6+ed*.42); vec3 f=vec3(.55,.68,.85)*.10*fr; O=vec4(min(e,vec3(12.))*F+f,fr*.55+F);` });
