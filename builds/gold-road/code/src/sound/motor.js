// The slot for the engine sound: { out (AudioNode), set(T, rpm, throttle, gear, running, dt), dispose() }. rpm 900 to 9000, throttle 0 to 1, gear 0 (none) to 6. The sound itself is motor-core.js, running in the sound thread.
// Give the gear in the same call in which the speed starts to change: the level dip of a change begins there.
// Tables: while playing the small file (public/sound/web/engine.bin, squeeze.js), unpacked in a worker and handed on without a copy. The film and every sound made without playing read motor-1..3.bin as before.
import { MotorCore, CONSTANTS } from './motor-core.js'; import { Squeeze, asText } from './squeeze.js'; import { get } from '../shared/files.js';
const TAIL = `registerProcessor('gold-road-motor', class extends AudioWorkletProcessor {
  static get parameterDescriptors() { return [['rpm', 1000], ['throttle', 0], ['gear', 0], ['run', 0]].map(([name, defaultValue]) => ({ name, defaultValue, minValue: 0, maxValue: 12000, automationRate: name === 'rpm' || name === 'throttle' ? 'a-rate' : 'k-rate' })); }
  constructor(o) { super(); const p = o.processorOptions; const fill = t => { this.m = new Motor(t, p.seed, { idle: 8, gain: 15 }); }; this.m = null; if (p.tables) fill(p.tables); else this.port.onmessage = e => { try { fill(e.data); this.port.postMessage('here'); } catch (x) { this.m = null; this.port.postMessage(String(x)); } }; this.rpm = 1000; this.on = false; this.g = 0; this.up = 1 - Math.exp(-1 / (sampleRate * .06)); this.down = 1 - Math.exp(-1 / (sampleRate * .09)); }
  process(I, O, P) { const o = O[0][0], n = o.length, run = P.run[0] > .5; if (!this.m || !run && this.g < 1e-4) { this.g = 0; this.rpm = P.rpm[P.rpm.length - 1]; return true; } const r = P.rpm[P.rpm.length - 1], t = P.throttle[P.throttle.length - 1]; this.m.process(o, n, this.rpm, r, t, Math.round(P.gear[0])); this.rpm = r; for (let i = 0; i < n; i++) { this.g += ((run ? 1 : 0) - this.g) * (run ? this.up : this.down); o[i] *= this.g; } return true; } });`;
let tables = null; const known = new WeakSet();
const load = base => tables ||= (async () => { const head = await (await fetch(base + 'motor.json')).json(); return { head, files: await Promise.all(head.files.map(async f => (await fetch(base + f)).arrayBuffer())) }; })();
async function small(base) {
  const b = await get(base + 'web/engine.bin', { rank: 5 }), u = URL.createObjectURL(new Blob([asText('Unpack', Squeeze), 'onmessage = e => { const r = new Unpack().open(e.data); postMessage(r, r.files); };'], { type: 'text/javascript' })), w = new Worker(u);
  try { return await new Promise((ok, no) => { w.onmessage = e => ok(e.data); w.onerror = e => no(new Error('engine tables: ' + (e.message || 'worker'))); w.postMessage(b, [b]); }); } finally { w.terminate(); URL.revokeObjectURL(u); }
}
export async function motor(S) {
  const ac = S.ac, web = S.bank.web, t = web ? null : await load(S.bank.base); if (ac.sampleRate !== 48000) console.warn('sound: the engine expects 48 kHz'); if (t) S.bank.bytes += t.files.reduce((s, f) => s + f.byteLength, 0);
  if (!known.has(ac)) { const code = `${asText('Motor', MotorCore)}Object.assign(Motor.prototype, ${JSON.stringify(CONSTANTS())});\n${TAIL}`, u = URL.createObjectURL(new Blob([code], { type: 'text/javascript' })); await ac.audioWorklet.addModule(u); URL.revokeObjectURL(u); known.add(ac); }
  const out = new AudioWorkletNode(ac, 'gold-road-motor', { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1], processorOptions: { tables: t, seed: S.seed ?? 1 } }), p = Object.fromEntries(['rpm', 'throttle', 'gear', 'run'].map(k => [k, out.parameters.get(k)])); tables = null;      // the sound thread has its own copy
  // the game does not wait for the engine: until its tables are here the node is silent
  let size = 0, over = false; const fill = async left => { try { const t = await small(S.bank.base), n = t.files.reduce((s, f) => s + f.byteLength, 0); if (over) return; await new Promise((ok, no) => { out.port.onmessage = e => e.data === 'here' ? ok() : no(new Error(e.data)); out.port.postMessage(t, t.files); }); S.bank.bytes += size = n; } catch (e) { if (over) return; S.trouble?.('the engine tables', e); if (!left) throw e; await new Promise(k => setTimeout(k, 10000)); if (!over) return fill(left - 1); } };          // five times, 10 s apart
  const here = web ? fill(4) : Promise.resolve();
  let end = 0, last = 1000, foot = 0, gear = 0, on = false; out.onprocessorerror = e => { console.error('sound: the engine stopped', e); if (!over) S.trouble?.('the engine stopped', e, true); };
  return { out, here, get gear() { return gear; },
    set(T, rpm, throttle, g, running, dt = 1 / 60) {
      if (running !== on) { on = running; p.run.setValueAtTime(on ? 1 : 0, T); } if (!running && T > end + 3) return; if (g !== gear) { gear = g; p.gear.setValueAtTime(g, T); }
      // straight lines from picture to picture, one picture late. A gap (a slow picture) is held, then goes on from there
      if (T > end) { p.rpm.setValueAtTime(last, T); p.throttle.setValueAtTime(foot, T); end = T; } const to = Math.max(T + Math.min(.04, Math.max(dt, .012)), end + .002); p.rpm.linearRampToValueAtTime(rpm, to); p.throttle.linearRampToValueAtTime(throttle, to); last = rpm; foot = throttle; end = to;
    }, dispose() { over = true; S.bank.bytes -= size; size = 0; try { out.disconnect(); } catch { } } };
}
