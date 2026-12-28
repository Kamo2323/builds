// The one input table. Keyboard and mouse first, gamepad as an extra. Keys go by their place on the board (event.code), so WASD also sits right on a French or German one.
// Ctrl is never used: Ctrl+W closes the browser tab.
export const ACTIONS = ['sprint', 'jump', 'slide', 'use', 'hit', 'aim', 'fire', 'walk', 'handbrake', 'lamps', 'radio', 'leave', 'pause', 'ahead', 'back', 'left', 'right'];
export const BIT = Object.fromEntries(ACTIONS.map((a, i) => [a, 1 << i]));
export const BINDINGS = {
  foot: { ahead: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], sprint: ['ShiftLeft', 'ShiftRight', 'Pad10', 'Pad4'], jump: ['Space', 'Pad0'], slide: ['KeyC', 'Pad1'], use: ['KeyE', 'Pad3'], hit: ['Mouse0', 'Pad2'], fire: ['Mouse0', 'Pad7'], aim: ['Mouse2', 'Pad6'], walk: ['KeyX'], pause: ['Escape', 'Pad9'] },
  car: { ahead: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], handbrake: ['Space', 'Pad0'], lamps: ['KeyL', 'Pad12'], radio: ['KeyR', 'Pad15'], leave: ['KeyE', 'Pad3'], pause: ['Escape', 'Pad9'] },
};
export const LABELS = { Space: 'Space', ShiftLeft: 'Shift', Mouse0: 'Left mouse', Mouse2: 'Right mouse', Escape: 'Esc', Pad0: 'A', Pad1: 'B', Pad2: 'X', Pad3: 'Y', Pad4: 'LB', Pad6: 'LT', Pad7: 'RT', Pad9: 'Menu', Pad10: 'Left stick', Pad12: 'Up', Pad15: 'Right' };
const MOVE = BIT.ahead | BIT.back | BIT.left | BIT.right, OWN = new Set(Object.values(BINDINGS).flatMap(b => Object.values(b).flat()));
const stick = (x, y, out, dead = .14) => { const l = Math.hypot(x, y); if (l < dead) { out.x = out.y = 0; return; } const k = Math.min(1, (l - dead) / (.96 - dead)) / l; out.x = x * k; out.y = y * k; };

export const newCommand = () => ({ mx: 0, my: 0, yaw: 0, pitch: 0, held: 0, down: 0, up: 0, throttle: 0, brake: 0, steer: 0 });

export class Input {
  constructor() {
    this.keys = new Set(); this.edges = []; this.stale = new Set(); this.context = 'foot'; this.device = 'keys'; this.enabled = true; this.locked = false;
    this.dx = this.dy = 0;                                       // look, radians since the last picture
    this.settings = { look: .0021, padLook: 3.1, invertY: false };
    this.L = { x: 0, y: 0 }; this.R = { x: 0, y: 0 }; this.LT = this.RT = 0; this.padKeys = 0; this.last = 0; this.wantPause = false; this.offs = []; this.fovScale = 1; this.pad = false;
    this.free = false;                                           // the browser does not give the mouse away: hold a button and move to look round
    this.may = null; this.onFree = null; this.onPad = null;      // may(): false keeps the mouse out for now (loading). onFree(): the mouse stays free, say so. onPad(code): a gamepad button while the game is paused
  }
  // The three doors everything comes through, also for tests and scripts.
  key(code, down) { if (down === this.keys.has(code)) return; if (down) { this.keys.add(code); this.edges.push(code); if (this.edges.length > 32) this.edges.shift(); } else { this.keys.delete(code); this.stale.delete(code); } this.device = code.startsWith('Pad') ? 'pad' : 'keys'; if (down && !this.enabled && code.startsWith('Pad')) { this.onPad?.(code); return; } if (down && (code === 'Escape' || code === 'Pad9')) this.wantPause = true; }
  mouse(px, py) { const s = this.settings.look * this.fovScale; this.dx -= px * s; this.dy -= py * s * (this.settings.invertY ? -1 : 1); if (px || py) this.device = 'keys'; }
  release() { this.keys.clear(); this.edges.length = 0; this.stale.clear(); this.dx = this.dy = 0; this.L.x = this.L.y = this.R.x = this.R.y = this.LT = this.RT = 0; this.padKeys = 0; }
  // A key that is still down when she gets into the car does nothing there until it is pressed again. Moving keys carry on, so holding W drives off.
  setContext(c) { if (c === this.context) return; this.context = c; this.edges.length = 0; const b = BINDINGS[c]; for (const k of this.keys) if (!b.ahead.includes(k) && !b.back.includes(k) && !b.left.includes(k) && !b.right.includes(k)) this.stale.add(k); }
  bits() { let m = 0; const b = BINDINGS[this.context]; for (const a in b) for (const c of b[a]) if (this.keys.has(c) && !this.stale.has(c)) m |= BIT[a]; return m; }
  label(action, context = this.context) { const pad = this.device === 'pad', c = BINDINGS[context][action]?.find(k => k.startsWith('Pad') === pad); return c ? LABELS[c] || c.replace(/^Key/, '') : ''; }

  // Once per picture: gamepad. Returns nothing, the look angles are read through dx, dy.
  poll(dt) {
    const pads = globalThis.navigator?.getGamepads?.(); let p = null; if (pads) for (const g of pads) if (g?.connected && g.mapping === 'standard') { p = g; break; }
    if (!p) { if (this.pad) { this.pad = false; for (const k of [...this.keys]) if (k.startsWith('Pad')) this.key(k, false); this.L.x = this.L.y = this.R.x = this.R.y = this.LT = this.RT = 0; this.padKeys = 0; } return; }      // unplugged or empty: nothing stays pressed
    this.pad = true; let bits = 0; for (let i = 0; i < p.buttons.length; i++) { const on = p.buttons[i].value > .35; if (on) bits |= 1 << i; if (on !== !!(this.padKeys >> i & 1)) this.key('Pad' + i, on); } this.padKeys = bits;
    stick(p.axes[0], p.axes[1], this.L); stick(p.axes[2], p.axes[3], this.R); this.LT = p.buttons[6]?.value || 0; this.RT = p.buttons[7]?.value || 0;
    if (Math.hypot(this.L.x, this.L.y, this.R.x, this.R.y) + this.LT + this.RT > .2) this.device = 'pad';
    const l = Math.hypot(this.R.x, this.R.y); if (l > 0) { const s = this.settings.padLook * this.fovScale * l * dt; this.dx -= this.R.x * s; this.dy -= this.R.y * s * .7 * (this.settings.invertY ? -1 : 1); }
  }
  // 60 times a second: everything the game may know about the player's hands, in one small record. Rounded to 32 bit, so a recording replays exactly.
  sample(c, yaw, pitch) {
    const held = this.enabled ? this.bits() : 0; let down = 0; const b = BINDINGS[this.context];
    if (this.enabled) for (const k of this.edges) for (const a in b) if (b[a].includes(k)) down |= BIT[a]; this.edges.length = 0;
    c.down = down | held & ~this.last & ~MOVE; c.up = this.last & ~held; c.held = held | down; this.last = held;
    let x = (held & BIT.right ? 1 : 0) - (held & BIT.left ? 1 : 0), y = (held & BIT.ahead ? 1 : 0) - (held & BIT.back ? 1 : 0); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
    if (!l && this.enabled) { x = this.L.x; y = -this.L.y; }
    c.mx = Math.fround(x); c.my = Math.fround(y); c.yaw = Math.fround(yaw); c.pitch = Math.fround(pitch);
    const car = this.context === 'car'; c.throttle = car ? Math.fround(Math.max(held & BIT.ahead ? 1 : 0, this.enabled ? this.RT : 0)) : 0; c.brake = car ? Math.fround(Math.max(held & BIT.back ? 1 : 0, this.enabled ? this.LT : 0)) : 0; c.steer = car ? c.mx : 0;
    return c;
  }

  // Browser side. onLost runs when the browser takes the mouse back: Esc does that itself and never tells the page about the key.
  attach(el, onLost) {
    this.el = el; const on = (t, n, f, o) => { t.addEventListener(n, f, o); this.offs.push(() => t.removeEventListener(n, f, o)); };
    // A Mac sends no "key up" for a key that is let go while Cmd is down. So Cmd lets go of all keys, and nothing counts as long as it is held
    const drop = () => { for (const k of [...this.keys]) if (!/^(Pad|Mouse)/.test(k)) this.key(k, false); }, meta = e => /^(Meta|OS)/.test(e.code);
    on(window, 'keydown', e => { if (e.target?.matches?.('input,textarea,select')) return; if (meta(e)) return drop(); if (e.metaKey) return; if (this.enabled && !e.ctrlKey && (OWN.has(e.code) || e.code === 'Tab')) e.preventDefault(); if (!e.repeat) this.key(e.code, true); }); on(window, 'keyup', e => meta(e) ? drop() : this.key(e.code, false));
    on(window, 'wheel', e => { if (this.enabled) e.preventDefault(); }, { passive: false }); for (const n of ['gesturestart', 'gesturechange']) on(window, n, e => e.preventDefault(), { passive: false });      // two fingers sideways on a trackpad is no "page back", pinching no bigger page
    let held = null; on(el, 'mousedown', e => { if (!this.locked) { if (this.may?.() === false) return; held = [e.screenX, e.screenY]; if (!this.free || !this.enabled) this.lock(); return; } this.key('Mouse' + e.button, true); }); on(window, 'mouseup', e => { held = null; this.key('Mouse' + e.button, false); }); on(el, 'contextmenu', e => e.preventDefault());
    let calm = 0; on(document, 'mousemove', e => { if (!this.locked) { if (this.free && this.enabled && held && e.buttons) { this.mouse((e.screenX - held[0]) * 1.6, (e.screenY - held[1]) * 1.6); held = [e.screenX, e.screenY]; } return; } const m = Math.abs(e.movementX) + Math.abs(e.movementY); if (m > 350 && m > calm * 12 + 60) { calm = calm * .5 + 20; return; } calm = m; this.mouse(e.movementX, e.movementY); });   // Chrome on Windows now and then reports one huge jump
    on(document, 'pointerlockchange', () => { const l = document.pointerLockElement === el; if (this.locked && !l) { this.release(); onLost?.(); } this.locked = l; if (l) this.free = false; });
    const gone = () => { this.release(); onLost?.(); }; on(window, 'blur', gone); on(document, 'visibilitychange', () => { if (document.hidden) gone(); });
  }
  // Needs a click or key press. After Esc the browser refuses for about a second, so it tries again.
  async lock(tries = 6) { if (this.asking) return false; this.asking = true; try { const got = await this.#ask(tries); if (!got && this.enabled && !globalThis.document?.hidden && !this.free) { this.free = true; this.onFree?.(); } return got; } finally { this.asking = false; } }
  async #ask(tries) { for (let i = 0; i < tries; i++) { try { await this.el.requestPointerLock({ unadjustedMovement: true }); return true; } catch (e) { if (e.name === 'NotSupportedError') try { await this.el.requestPointerLock(); return true; } catch {} } await new Promise(r => setTimeout(r, 300)); if (document.pointerLockElement === this.el) return true; if (!this.enabled || document.hidden) return false; /* paused again in the meantime: the mouse is not caught behind his back */ } return false; }
  unlock() { if (globalThis.document?.pointerLockElement) document.exitPointerLock(); }
  dispose() { for (const f of this.offs) f(); this.offs.length = 0; this.unlock(); }
}
