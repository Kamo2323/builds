// Browser-side offline renderer. WebGL2, deterministic: every frame is rendered from scratch for a given
// frame index (no temporal feedback between frames). Pipeline per frame:
//   N passes of the ray-marched scene (each pass: per-pixel stratified time/lens/jitter) -> additive HDR accumulation
//   -> bloom pyramid -> composite (lens effects, AgX tonemap, grade) -> filtered downscale + grain -> RGBA8 readback.
import * as W from './world.js';

const CFG = {
  outW: 960, outH: 1080,
  ss: 2,               // supersample factor of the accumulation buffer
  passes: 7,           // accumulation passes (each pass has its own time / lens / jitter samples)
  shutter: 0.32,        // shutter angle as fraction of the frame (0.5 = 180 degrees)
  tile: 256,           // tile size in hi-res pixels (keeps each draw call short)
  maxSteps: 400,
  volSteps: 40,
  bake: { nu: 192, ny: 176, nz: 512 },
};

const q = new URLSearchParams(location.search);
for (const k of ['outW', 'outH', 'ss', 'passes', 'tile', 'maxSteps', 'volSteps']) if (q.has(k)) CFG[k] = Number(q.get(k));
if (q.has('shutter')) CFG.shutter = Number(q.get('shutter'));
if (q.has('bake')) { const [a, b, c] = q.get('bake').split(',').map(Number); CFG.bake = { nu: a, ny: b, nz: c }; }

let gl, vao, progs = {}, tex = {}, fbo = {}, srcs = {};
const BAKE_BOX = { u0: -24, u1: 24, y0: -4, y1: 40, z0: -4, z1: 124 };

async function fetchText(u) { const r = await fetch(u + '?v=' + Date.now()); if (!r.ok) throw new Error('fetch ' + u); return r.text(); }

function compile(type, src, name) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(s);
    const lines = src.split('\n');
    const m = /ERROR: \d+:(\d+)/.exec(log);
    let ctx = '';
    if (m) { const ln = Number(m[1]); ctx = lines.slice(Math.max(0, ln - 3), ln + 2).map((l, i) => (ln - 2 + i) + ': ' + l).join('\n'); }
    throw new Error(`Shader ${name} failed:\n${log}\n${ctx}`);
  }
  return s;
}
function program(name, fsSrc, defines = '') {
  const vs = `#version 300 es
  void main(){ vec2 p = vec2((gl_VertexID<<1)&2, gl_VertexID&2); gl_Position = vec4(p*2.0-1.0, 0.0, 1.0); }`;
  const fs = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D;
${defines}
${fsSrc}`;
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl.VERTEX_SHADER, vs, name + '.vs'));
  gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fs, name + '.fs'));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link ' + name + ': ' + gl.getProgramInfoLog(p));
  const locs = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); const nm = info.name.replace(/\[0\]$/, ''); locs[nm] = gl.getUniformLocation(p, info.name); }
  return { p, locs, name };
}

function mkTex2D(w, h, fmt = 'rgba16f', filter = gl.LINEAR) {
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  const f = { rgba16f: gl.RGBA16F, rgba32f: gl.RGBA32F, rgba8: gl.RGBA8 }[fmt];
  gl.texStorage2D(gl.TEXTURE_2D, 1, f, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return { t, w, h };
}
function mkFbo(tx) {
  const f = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx.t, 0);
  const st = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
  if (st !== gl.FRAMEBUFFER_COMPLETE) throw new Error('FBO incomplete ' + st.toString(16));
  return f;
}

function use(p) { gl.useProgram(p.p); progs.cur = p; }
function u1f(n, v) { const l = progs.cur.locs[n]; if (l != null) gl.uniform1f(l, v); }
function u1i(n, v) { const l = progs.cur.locs[n]; if (l != null) gl.uniform1i(l, v); }
function u2f(n, a, b) { const l = progs.cur.locs[n]; if (l != null) gl.uniform2f(l, a, b); }
function u3f(n, a, b, c) { const l = progs.cur.locs[n]; if (l != null) gl.uniform3f(l, a, b, c); }
function u4f(n, a, b, c, d) { const l = progs.cur.locs[n]; if (l != null) gl.uniform4f(l, a, b, c, d); }
function u3fv(n, arr) { const l = progs.cur.locs[n]; if (l != null) gl.uniform3fv(l, arr); }
function bindTex(unit, target, t, name) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, t); u1i(name, unit); }
function draw() { gl.drawArrays(gl.TRIANGLES, 0, 3); }

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const hash01 = (n) => { let x = (n * 0x9E3779B1) >>> 0; x ^= x >>> 15; x = Math.imul(x, 0x85EBCA6B) >>> 0; x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35) >>> 0; x ^= x >>> 16; return (x >>> 0) / 4294967296; };

function scenePrelude() {
  return `#define MAX_STEPS ${CFG.maxSteps}
#define VOL_STEPS ${CFG.volSteps}
#define PROF_N ${W.PROF_N}.0
#define PROF_Z0 ${W.prof().z0.toFixed(3)}
#define PROF_DZ ${W.prof().dz.toFixed(6)}
#define PLANE_TRIS ${W.PLANE_TRIS}
#define TOP_Y ${W.WORLD.topY.toFixed(3)}
#define HEAD_Z ${W.WORLD.headZ.toFixed(3)}
#define VB_U0 ${BAKE_BOX.u0.toFixed(2)}
#define VB_U1 ${BAKE_BOX.u1.toFixed(2)}
#define VB_Y0 ${BAKE_BOX.y0.toFixed(2)}
#define VB_Y1 ${BAKE_BOX.y1.toFixed(2)}
#define VB_Z0 ${BAKE_BOX.z0.toFixed(2)}
#define VB_Z1 ${BAKE_BOX.z1.toFixed(2)}
#define SLAB_U ${W.WORLD.slab.u.toFixed(3)}
#define SLAB_Z ${W.WORLD.slab.z.toFixed(3)}
#define SLAB_HU ${W.WORLD.slab.hu.toFixed(3)}
#define SLAB_HZ ${W.WORLD.slab.hz.toFixed(3)}
#define SLAB_TOP ${W.WORLD.slab.top.toFixed(3)}
`;
}

export async function init() {
  const canvas = document.createElement('canvas');
  canvas.width = 16; canvas.height = 16;
  document.body.appendChild(canvas);
  gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  if (!gl) throw new Error('no webgl2');
  const exts = ['EXT_color_buffer_float', 'EXT_color_buffer_half_float', 'EXT_float_blend', 'OES_texture_float_linear'];
  const got = {};
  for (const e of exts) got[e] = !!gl.getExtension(e);
  if (!got.EXT_color_buffer_float) throw new Error('EXT_color_buffer_float missing');
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const renderer = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
  vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);

  const files = ['common', 'terrain', 'atmos', 'plane', 'scene', 'bake', 'post'];
  for (const f of files) srcs[f] = await fetchText('/src/shaders/' + f + '.glsl');
  const pre = scenePrelude();
  const sceneSrc = pre + srcs.common + srcs.terrain + srcs.atmos + srcs.plane + srcs.scene;
  progs.scene = program('scene', sceneSrc, '#define SCENE_PASS 1');
  progs.bake = program('bake', pre + srcs.common + srcs.terrain + srcs.atmos + srcs.bake, '');
  const postSrc = srcs.post;
  progs.down = program('down', postSrc, '#define PASS_DOWN 1');
  progs.up = program('up', postSrc, '#define PASS_UP 1');
  progs.comp = program('comp', postSrc, '#define PASS_COMP 1');
  progs.final = program('final', postSrc, '#define PASS_FINAL 1');

  // profile texture (RGBA32F, 2048 x 3)
  const P = W.prof();
  const pt = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, pt);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, W.PROF_N, 3);
  gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, W.PROF_N, 3, gl.RGBA, gl.FLOAT, P.data);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  tex.prof = { t: pt };

  const HW = CFG.outW * CFG.ss, HH = CFG.outH * CFG.ss;
  tex.accum = mkTex2D(HW, HH, 'rgba16f'); fbo.accum = mkFbo(tex.accum);
  tex.disp = mkTex2D(HW, HH, 'rgba16f'); fbo.disp = mkFbo(tex.disp);
  tex.out = mkTex2D(CFG.outW, CFG.outH, 'rgba8', gl.NEAREST); fbo.out = mkFbo(tex.out);
  // bloom pyramid
  tex.bd = []; fbo.bd = []; tex.bu = []; fbo.bu = [];
  let bw = Math.floor(HW / 2), bh = Math.floor(HH / 2);
  for (let i = 0; i < 6; i++) {
    tex.bd.push(mkTex2D(bw, bh, 'rgba16f')); fbo.bd.push(mkFbo(tex.bd[i]));
    tex.bu.push(mkTex2D(bw, bh, 'rgba16f')); fbo.bu.push(mkFbo(tex.bu[i]));
    bw = Math.max(1, Math.floor(bw / 2)); bh = Math.max(1, Math.floor(bh / 2));
  }
  // volume texture (RGBA8): R sun visibility, G sky visibility, B bounce-lit fraction, A inside-rock flag
  const { nu, ny, nz } = CFG.bake;
  tex.vol = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_3D, tex.vol);
  gl.texStorage3D(gl.TEXTURE_3D, 1, gl.RGBA8, nu, ny, nz);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, gl.CLAMP_TO_EDGE);
  return { renderer, exts: got };
}

function setCommon(pr) {
  const sd = W.sunDir();
  u3f('uSunDir', sd[0], sd[1], sd[2]);
  const rp = W.planeBase(0); u2f('uRestXZ', rp[0], rp[2]);
  bindTex(0, gl.TEXTURE_2D, tex.prof.t, 'uProf');
  bindTex(1, gl.TEXTURE_3D, tex.vol, 'uVol');
}

export async function bake(onProgress) {
  const { nu, ny, nz } = CFG.bake;
  use(progs.bake);
  setCommon();
  u3f('uVolDim', nu, ny, nz);
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.viewport(0, 0, nu, ny);
  const t0 = performance.now();
  for (let z = 0; z < nz; z++) {
    gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, tex.vol, 0, z);
    u1f('uSlice', z);
    draw();
    if (z % 16 === 15) { gl.finish(); if (onProgress) onProgress(z / nz); await new Promise(r => setTimeout(r, 0)); }
  }
  gl.finish();
  gl.deleteFramebuffer(fb);
  return performance.now() - t0;
}

function toArr(v) { return v; }

let dbgCam = null;
export function setDbgCam(o) { dbgCam = o; }

function setScenePass(frame, passIdx, nPass) {
  use(progs.scene);
  setCommon();
  const HW = tex.accum.w, HH = tex.accum.h;
  const t0 = (frame - 0.5 * CFG.shutter) / W.FPS;      // shutter open
  const t1 = (frame + 0.5 * CFG.shutter) / W.FPS;      // shutter close
  let c0 = W.cameraAt(t0), c1 = W.cameraAt(t1);
  const dc = dbgCam || (q.has('camc') ? { camc: q.get('camc'), fov: q.get('fov'), focus: q.get('focus'), ap: q.get('ap') } : null);
  if (dc) {
    // debug camera in canyon coordinates: camc=u,y,z,tu,ty,tz  (and optional fov, focus, ap)
    const a = String(dc.camc).split(',').map(Number);
    const mk = (u, y, z) => [W.profAt(z).xc + u, y, z];
    const pos = mk(a[0], a[1], a[2]), tg = mk(a[3], a[4], a[5]);
    let f = [tg[0] - pos[0], tg[1] - pos[1], tg[2] - pos[2]]; const l = Math.hypot(...f); f = f.map((x) => x / l);
    let r = [-f[2], 0, f[0]]; const rl = Math.hypot(...r); r = r.map((x) => x / rl);
    const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    c0 = c1 = { pos, fwd: f, right: r, up: u, fov: dc.fov != null && dc.fov !== '' ? Number(dc.fov) : 50, focus: dc.focus != null && dc.focus !== '' ? Number(dc.focus) : l, aperture: dc.ap != null && dc.ap !== '' ? Number(dc.ap) : 0 };
  }
  u2f('uRes', HW, HH);
  u3f('uCam0P', ...c0.pos); u3f('uCam0F', ...c0.fwd); u3f('uCam0R', ...c0.right); u3f('uCam0U', ...c0.up);
  u3f('uCam1P', ...c1.pos); u3f('uCam1F', ...c1.fwd); u3f('uCam1R', ...c1.right); u3f('uCam1U', ...c1.up);
  const cm = dc ? c0 : W.cameraAt(frame / W.FPS);
  u1f('uTanH', Math.tan(0.5 * cm.fov * Math.PI / 180));
  u1f('uFocus', cm.focus);
  u1f('uAperture', cm.aperture);
  u1f('uTime0', t0);
  u1f('uShutterDt', t1 - t0);
  u1f('uPass', passIdx); u1f('uNPass', nPass);
  u1f('uFrame', frame);
  u1f('uHazeK', q.has('haze') ? Number(q.get('haze')) : W.hazeScaleAt(frame / W.FPS));
  u1f('uDbg', q.has('dbg') ? Number(q.get('dbg')) : 0);
  // sub-pixel jitter + lens sequence (Cranley-Patterson rotated per frame, per pixel inside the shader)
  const si = passIdx + 1 + frame * 7;
  u2f('uJitSeq', halton(si, 2), halton(si, 3));
  u2f('uLensSeq', (passIdx * 0.7548776662 + hash01(frame * 3 + 1)) % 1, (passIdx * 0.5698402910 + hash01(frame * 3 + 2)) % 1);
  const p0 = W.planeWorldTris(t0), p1 = W.planeWorldTris(t1);
  u3fv('uPV0', p0); u3fv('uPV1', p1);
  const s0 = W.planeState(t0).pos, s1 = W.planeState(t1).pos;
  u3f('uPlaneC', (s0[0] + s1[0]) / 2, (s0[1] + s1[1]) / 2, (s0[2] + s1[2]) / 2);
  u1f('uPlaneR', 0.26 + Math.hypot(s1[0] - s0[0], s1[1] - s0[1], s1[2] - s0[2]));
  return { cm };
}

export async function renderFrame(frame, opts = {}) {
  const nPass = opts.passes ?? CFG.passes;
  const HW = tex.accum.w, HH = tex.accum.h;
  const T = CFG.tile;
  // ---- accumulate scene passes
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.accum);
  gl.viewport(0, 0, HW, HH);
  gl.disable(gl.SCISSOR_TEST);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.blendEquation(gl.FUNC_ADD);
  let cm;
  for (let p = 0; p < nPass; p++) {
    ({ cm } = setScenePass(frame, p, nPass));
    gl.enable(gl.SCISSOR_TEST);
    for (let y = 0; y < HH; y += T) for (let x = 0; x < HW; x += T) {
      gl.scissor(x, y, Math.min(T, HW - x), Math.min(T, HH - y));
      draw();
      gl.flush();
    }
    gl.disable(gl.SCISSOR_TEST);
    gl.finish();
    await new Promise(r => setTimeout(r, 0));
  }
  gl.disable(gl.BLEND);
  // ---- bloom: downsample chain
  use(progs.down);
  let src = tex.accum;
  for (let i = 0; i < 6; i++) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.bd[i]);
    gl.viewport(0, 0, tex.bd[i].w, tex.bd[i].h);
    bindTex(0, gl.TEXTURE_2D, src.t, 'uSrc');
    u2f('uTexel', 1 / src.w, 1 / src.h);
    u1f('uLevel', i);
    draw();
    src = tex.bd[i];
  }
  // upsample chain (additive tents), result in bu[0]
  use(progs.up);
  for (let i = 5; i >= 0; i--) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.bu[i]);
    gl.viewport(0, 0, tex.bu[i].w, tex.bu[i].h);
    bindTex(0, gl.TEXTURE_2D, tex.bd[i].t, 'uSrc');
    bindTex(1, gl.TEXTURE_2D, (i === 5 ? tex.bd[5] : tex.bu[i + 1]).t, 'uSrc2');
    u2f('uTexel', 1 / tex.bd[i].w, 1 / tex.bd[i].h);
    u1f('uTop', i === 5 ? 1 : 0);
    u1f('uLevel', i);
    draw();
  }
  // ---- composite at hi-res
  use(progs.comp);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.disp);
  gl.viewport(0, 0, HW, HH);
  bindTex(0, gl.TEXTURE_2D, tex.accum.t, 'uHdr');
  bindTex(1, gl.TEXTURE_2D, tex.bu[0].t, 'uBloom');
  u1f('uInvPass', 1 / nPass);
  u2f('uRes', HW, HH);
  u1f('uFrame', frame);
  // sun in screen space for glare / flare
  const cam = W.cameraAt(frame / W.FPS);
  const sd = W.sunDir();
  const cf = sd[0] * cam.fwd[0] + sd[1] * cam.fwd[1] + sd[2] * cam.fwd[2];
  const cr = sd[0] * cam.right[0] + sd[1] * cam.right[1] + sd[2] * cam.right[2];
  const cu = sd[0] * cam.up[0] + sd[1] * cam.up[1] + sd[2] * cam.up[2];
  const th = Math.tan(0.5 * cam.fov * Math.PI / 180);
  const asp = HW / HH;
  const sx = cf > 0.01 ? (cr / cf) / (th * asp) : 9, sy = cf > 0.01 ? (cu / cf) / th : 9;
  u3f('uSunScreen', sx, sy, cf);
  u1f('uTime', frame / W.FPS);
  u1f('uExposure', W.exposureAt(frame / W.FPS));
  u1f('uFade', fadeAt(frame / W.FPS));
  draw();
  // ---- final: filtered downscale + grain + dither
  use(progs.final);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo.out);
  gl.viewport(0, 0, CFG.outW, CFG.outH);
  bindTex(0, gl.TEXTURE_2D, tex.disp.t, 'uDisp');
  u2f('uInTexel', 1 / HW, 1 / HH);
  u2f('uOutRes', CFG.outW, CFG.outH);
  u1f('uFrame', frame);
  u1f('uScale', CFG.ss);
  draw();
  gl.finish();
  // ---- readback
  const buf = new Uint8Array(CFG.outW * CFG.outH * 4);
  gl.readPixels(0, 0, CFG.outW, CFG.outH, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  return buf;
}

function fadeAt(t) {
  // short fade in at the start; the end holds on the final frame
  return 1.0;
}

export function bufToBase64(buf) {
  let s = '';
  const CH = 0x8000;
  for (let i = 0; i < buf.length; i += CH) s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
  return btoa(s);
}

export const config = CFG;
export function readVolumeSlice(z) { return null; }
export { gl as _gl };
