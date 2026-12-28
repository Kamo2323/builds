// Two things about shader texts while playing. The film never comes here (src/frame/view.js, lean.js).
import { uniform, renderGroup } from 'three/tsl'; import { L } from '../shared/level.js';
// 1. Chrome keeps every shader text and what it made of it as long as somebody holds the module: 577 of them, about 300 MB (M, OVERDEEP). A pipeline that is finished needs none of it. So a module is let go a second after its last use, and written again if somebody asks after all.
export function lean(b) {
  const make = b.createProgram; b.createProgram = function (p) {
    make.call(this, p); const q = this.get(p).module, label = p.stage + (p.name ? '_' + p.name : ''); let m = q.module, t = 0; const later = () => { clearTimeout(t); t = setTimeout(() => { if (m) { m = null; waste += p.code.length; } }, 1000); };
    Object.defineProperty(q, 'module', { enumerable: true, configurable: true, get: () => { later(); return m ||= b.device.createShaderModule({ label, code: p.code }); } }); later(); };
}
// Asks the browser to count its memory. It cleans up before it counts, and that is the point: command lists, let go modules, pictures. Needs the two isolation headers (tools/serve.mjs, tools/play.mjs), without them nothing happens
export const tidied = []; /* for tests: when, how long, megabytes */ let asked = false, waste = 0, last = 0; export const tidy = async () => { if (asked || !globalThis.crossOriginIsolated || !performance.measureUserAgentSpecificMemory) return null; asked = true; waste = 0; last = performance.now(); try { const { bytes } = await performance.measureUserAgentSpecificMemory(); tidied.push([Math.round(last), Math.round(performance.now() - last), Math.round(bytes / 1e6)]); if (tidied.length > 40) tidied.shift(); return bytes; } catch { return null; } finally { asked = false; } };
// When: never on a clock while somebody drives. The browser waits up to 20 s for a good moment and then cleans anyway, that stops the picture for 42 + 100 ms (M, 25 December, on this PC). So: after many texts were let go (that is behind the loading picture), every 15 s in a pause, and in play only when the script's memory really grows
export const rest = { is: null }; const used = () => performance.memory?.usedJSHeapSize || 0;
setInterval(() => { if (L.film || document.hidden) return; const t = performance.now() - last, calm = !L.one || rest.is?.(); if (waste > 1e6 && calm || t > 14500 && rest.is?.() || L.mem && t > 60000 && used() > (L.one ? 1.5e9 : 9e8)) tidy(); }, 1000);
// 2. The inner picture is smaller than the screen, so the card picks blurrier levels of every picture than the finished one needs. The smoothing gathers several shifted pictures and could show more: this moves the choice back by a part of the difference. A number, so it follows L.step. Mirrors, shadows and the cube keep 0
// 1 is the whole difference. Standing still it flickers no more than 0 (M, mean change from picture to picture at 60 m .714 against .722, at 1650 m 1.155 against 1.170)
export const shift = { part: 1 };
export function sharper(view) {
  const b = view.renderer.backend, own = b.createNodeBuilder, amount = uniform(0).setGroup(renderGroup).onRenderUpdate(({ renderer }) => renderer.getRenderTarget() === view.rt ? -shift.part * Math.log2(Math.max(1, view.w / (view.rw || view.w) / Math.max(1, renderer.getPixelRatio()))) : 0); amount.setName('sharper');
  b.createNodeBuilder = function (...a) {
    const n = own.apply(this, a), was = n._generateTextureSample; n._generateTextureSample = function (t, name, uv, depth, offset, stage = this.shaderStage) {
      if (stage !== 'fragment' || offset || !t || t.isDepthTexture || t.isRenderTargetTexture || t.isStorageTexture || t.isExternalTexture || t.isCubeTexture || !(t.generateMipmaps || t.mipmaps?.length > 1) || !this.object?.isMesh) return was.call(this, t, name, uv, depth, offset, stage);
      return `textureSampleBias( ${name}, ${name}_sampler, ${uv}, ${depth ? depth + ', ' : ''}${amount.build(this, 'float')} )`; }; return n; };
}
