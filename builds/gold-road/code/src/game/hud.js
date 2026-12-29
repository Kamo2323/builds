// Words on the screen: the plain sheet for start and pause (only seen when the menu is not there), one line of help that fades, the prompt for E, frames per second on F3.
// h.screen is the menu (src/menu/screen.js) once src/pages/game.js has made it: steps of the loading, faults that end the game and everything said go there too.
export function sheet() {
  const css = document.createElement('style'); css.textContent = `.gr{position:fixed;font:500 20px/1.5 "Segoe UI",system-ui,sans-serif;color:#fff;text-shadow:0 1px 4px #000a;pointer-events:none;white-space:pre}
#gr-sheet{inset:0;display:grid;place-content:center;justify-items:center;background:#0b0e1299;transition:opacity .35s}#gr-sheet b{font-size:30px;font-weight:600}#gr-sheet span{opacity:.85}
#gr-escape{top:clamp(14px,2.7vh,32px);right:clamp(16px,2vw,40px);z-index:2;display:flex;align-items:center;gap:8px;padding:6px 10px 6px 7px;border-radius:7px;background:#10151bc4;font:500 clamp(13px,1vw,16px)/1.2 "Segoe UI",system-ui,sans-serif;text-shadow:none}
#gr-escape[hidden]{display:none}#gr-escape kbd{font:inherit;font-weight:650;color:#15191e;background:#fff;border-radius:4px;padding:3px 6px;box-shadow:0 2px #bfc3c7;margin-bottom:2px}
#gr-help{left:50%;bottom:5%;transform:translateX(-50%);opacity:0;transition:opacity 1.4s}#gr-use{left:50%;bottom:12%;transform:translateX(-50%)}#gr-fps{left:16px;top:12px;font-variant-numeric:tabular-nums;display:none}`; document.head.append(css);
  const el = id => { const e = document.createElement('div'); e.id = 'gr-' + id; e.className = 'gr'; document.body.append(e); return e; }, S = el('sheet'), title = S.appendChild(document.createElement('b')), line = S.appendChild(document.createElement('span')), help = el('help'), use = el('use'), fps = el('fps'); let timer = 0;
  const escape = el('escape');
  escape.hidden = true;
  const key = document.createElement('kbd');
  key.textContent = 'Esc';
  escape.append(key, 'Pause & release mouse');
  const plain = (a, b) => { S.style.background = ''; S.style.opacity = 1; title.textContent = a; line.textContent = b; };
  const h = { screen: null, say(a, b = '') { plain(a, b); h.screen?.say(a, b); }, clear() { S.style.opacity = 0; }, step(name) { plain('Gold Road', 'Loading: ' + name); h.screen?.step(name); },
    // the end of this start: a sentence, what to do, and what a click does
    stop(a, b = '', f = null) { escape.hidden = true; plain(a, b); if (h.screen) return h.screen.stop(a, b, f); if (f) { S.style.pointerEvents = 'auto'; S.onclick = f; } },
    playing(on) { escape.hidden = !on; if (!on) help.style.opacity = 0; },
    help(text, seconds = 9) { help.textContent = text; help.style.opacity = 1; clearTimeout(timer); timer = setTimeout(() => help.style.opacity = 0, seconds * 1000); },
    use(text) { if (use.textContent !== text) use.textContent = text; }, fps(text) { fps.style.display = text ? 'block' : 'none'; if (text) fps.textContent = text; } };
  h.say(''); S.style.background = '#000'; return h;   // black and without words until the start picture is there
}
