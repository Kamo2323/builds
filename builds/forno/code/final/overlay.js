/* Deterministic overlay for the Forno final cut.
 * Every style is a pure function of the frame number, so a frame-by-frame capture is exact.
 * window.renderFrame(n) loads picture frame n and lays out the overlay for it. */
(() => {
  const TL = window.TL;
  const F = (m) => TL.first_out[m]; // master frame -> final frame
  const ui = document.getElementById('ui');
  const frame = document.getElementById('frame');

  const clamp = (x) => Math.max(0, Math.min(1, x));
  const outExpo = (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t));
  const outCubic = (t) => 1 - Math.pow(1 - t, 3);
  const inCubic = (t) => t * t * t;
  const seg = (f, start, dur, ease) => ease(clamp((f - start) / dur));
  const el = (tag, cls, html) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  };

  // ---- chapters. `in` and `out` are final frame numbers.
  const T = TL.marks;
  const CH = [
    { n: 1, x: 56, top: 128, w: 540, max: 150, in: -90, out: F(78),
      kicker: 'Slow dough &middot; oak fire', lines: ['Pour', 'the', 'flour.'],
      aside: { x: 1404, y: 772, body: 'Seventy-two hour dough, crushed San Marzano tomatoes, and an oak fire burning since dawn.', cta: 'Order a pizza' } },
    { n: 2, x: 1372, top: 292, w: 480, max: 136, in: F(93) + 2, out: F(146),
      kicker: 'Ferment', lines: [{ count: 72, from: F(93) + 4, to: F(138), k: 2.25 }, 'hours.'],
      body: 'Tipo 00 flour, cold water, sea salt, and patience until the dough turns airy and alive.' },
    { n: 3, x: 56, top: 104, w: 540, max: 112, in: T.t1[0] + 16, out: F(244),
      kicker: 'Stretch', lines: ['By hand,', 'never', 'rolled.'],
      body: 'Pressed gently from the center out, pushing every pocket of air into the rim.' },
    { n: 4, x: 1336, top: 120, w: 528, max: 136, in: F(255), out: F(322),
      kicker: 'Sauce', lines: ['Crushed', 'raw.'],
      body: 'Whole San Marzano tomatoes broken by hand with sea salt, spiraled wide to the edge.' },
    { n: 5, x: 56, top: 104, w: 540, max: 112, in: F(333), out: F(392),
      kicker: 'Dress', lines: ['Tear the', 'fior di', 'latte.'],
      body: 'Fresh milky mozzarella, sweet Genovese basil, and a ribbon of cold-pressed olive oil.' },
    { n: 6, x: 1396, top: 226, w: 468, max: 118, dark: true, in: T.t2[0] + 20, out: F(530),
      kicker: 'Oak fire &middot; 485&deg;C', lines: [{ count: 90, from: T.bake[0] - 2, to: T.bake[1] - 4, k: 2.5 }, 'seconds.'],
      body: 'Blistered crust, bubbling milk, and caramelized tomato before the center ever dries.' },
    { n: 7, x: 1440, top: 262, w: 424, max: 128, in: T.t3[0] + 22, out: 1e6,
      kicker: 'Forno &middot; since dawn', lines: ['Make', 'fire', 'taste', 'simple.'],
      body: 'Four ingredients. Three days of patience. Ninety seconds in oak flame.', cta: 'Find our oven', ctaAt: F(628) },
  ];
  const SPECS = [
    { val: '00', unit: '', lab: 'Tipo flour<br>stone milled' },
    { val: '72', unit: 'h', lab: 'Cold<br>ferment' },
    { val: '485', unit: '&deg;C', lab: 'Oak fire<br>hearth' },
    { val: '90', unit: 's', lab: 'In the<br>flame' },
  ];
  const SPEC_IN = F(612);

  // ---- build DOM
  const logo = el('div', 'logo', 'forno');
  const nav = el('div', 'nav', '<span>Menu</span><span>Our story</span><span>Pizzas</span><span>Visit</span>');
  const order = el('div', 'order', 'Order <span>&rarr;</span>');
  const numeral = el('div', 'numeral');
  numeral.innerHTML = '<div class="digits"><div class="col"><span class="cur"></span><span class="next"></span></div><div class="col"><span class="cur"></span><span class="next"></span></div></div><div class="of">/ 07</div>';
  const rail = el('div', 'pager');
  CH.forEach(() => rail.appendChild(el('i')));
  ui.append(logo, nav, order, numeral, rail);

  CH.forEach((c) => {
    const b = el('div', 'block' + (c.dark ? ' on-dark' : ''));
    b.style.left = c.x + 'px';
    b.style.top = c.top + 'px';
    b.style.width = c.w + 'px';
    c.kEl = el('div', 'kicker', c.kicker);
    c.hEl = el('div', 'head');
    c.lineEls = c.lines.map((ln) => {
      const wrap = el('span', 'line' + (typeof ln === 'object' ? ' count' : ''));
      const inner = el('span');
      if (typeof ln === 'object') {
        inner.innerHTML = '<span class="d">0</span><span class="d">0</span>';
        ln.digits = [...inner.querySelectorAll('.d')];
      } else inner.textContent = ln;
      wrap.appendChild(inner);
      c.hEl.appendChild(wrap);
      return inner;
    });
    b.append(c.kEl, c.hEl);
    if (c.body) { c.bEl = el('div', 'body', c.body); b.appendChild(c.bEl); }
    if (c.cta) { c.cEl = el('div', 'cta', `${c.cta} <span>&rarr;</span>`); b.appendChild(c.cEl); }
    if (c.aside) {
      c.aEl = el('div', 'aside');
      c.aEl.style.left = c.aside.x + 'px';
      c.aEl.style.top = c.aside.y + 'px';
      c.aEl.append(el('div', 'body', c.aside.body), el('div', 'cta', `${c.aside.cta} <span>&rarr;</span>`));
      ui.appendChild(c.aEl);
    }
    c.el = b;
    ui.appendChild(b);
  });

  const specs = el('div', 'specs');
  SPECS.forEach((s) => {
    const row = el('div', 'spec', `<div class="val"><span>${s.val}<small>${s.unit}</small></span></div><div class="lab">${s.lab}</div>`);
    s.el = row;
    specs.appendChild(row);
  });
  ui.appendChild(specs);

  // ---- fit each headline to its column once the fonts are in
  function fit() {
    CH.forEach((c) => {
      c.hEl.style.fontSize = '100px';
      let widest = 0;
      c.lines.forEach((ln, i) => {
        const k = typeof ln === 'object' ? ln.k : 1;
        if (typeof ln === 'object') {
          // fixed-width digit cells so the counter does not jitter
          ln.digits.forEach((d) => { d.style.width = 'auto'; });
          let w = 0;
          for (let dgt = 0; dgt <= 9; dgt++) { ln.digits[0].textContent = dgt; w = Math.max(w, ln.digits[0].getBoundingClientRect().width); }
          ln.cell = w / 100;
          widest = Math.max(widest, (2 * w * k));
        } else widest = Math.max(widest, c.lineEls[i].getBoundingClientRect().width);
      });
      const size = Math.min(c.max, (c.w / widest) * 100);
      c.hEl.style.fontSize = size + 'px';
      c.lines.forEach((ln, i) => {
        if (typeof ln === 'object') {
          c.lineEls[i].parentElement.style.fontSize = ln.k + 'em';
          ln.digits.forEach((d) => { d.style.width = ln.cell + 'em'; });
        }
      });
    });
  }

  const pad2 = (n) => String(n).padStart(2, '0');
  const flag = (zone, n) => TL.ui[zone][Math.max(0, Math.min(TL.count - 1, n))] === '1';

  function update(n) {
    // UI colour follows the picture behind each element
    logo.classList.toggle('on-dark', flag('navL', n));
    nav.classList.toggle('on-dark', flag('navL', n));
    order.classList.toggle('on-dark', flag('navR', n));
    numeral.classList.toggle('on-dark', flag('num', n));
    rail.classList.toggle('on-dark', flag('navC', n));

    // active chapter
    let cur = 0;
    CH.forEach((c, i) => { if (n >= c.in) cur = i; });
    [...rail.children].forEach((t, i) => t.classList.toggle('active', i === cur));

    // chapter numeral rolls like an odometer
    const prev = Math.max(0, cur - 1);
    const p = cur === 0 ? 1 : seg(n, CH[cur].in, 30, outExpo);
    const a = pad2(CH[prev].n), b = pad2(CH[cur].n);
    numeral.querySelectorAll('.col').forEach((col, i) => {
      const curEl = col.querySelector('.cur'), nextEl = col.querySelector('.next');
      if (a[i] === b[i] || p >= 1) {
        curEl.textContent = b[i]; curEl.style.transform = 'none'; nextEl.style.visibility = 'hidden';
      } else {
        curEl.textContent = a[i]; nextEl.textContent = b[i]; nextEl.style.visibility = 'visible';
        curEl.style.transform = `translateY(${-p * 105}%)`;
        nextEl.style.transform = `translateY(${(1 - p) * 105}%)`;
      }
    });

    CH.forEach((c) => {
      const live = n >= c.in - 1 && n <= c.out + 30;
      c.el.style.visibility = live ? 'visible' : 'hidden';
      if (c.aEl) c.aEl.style.visibility = live ? 'visible' : 'hidden';
      if (!live) return;
      const gone = seg(n, c.out, 14, inCubic);
      c.lineEls.forEach((inner, i) => {
        const yIn = (1 - seg(n, c.in + i * 5, 38, outExpo)) * 112;
        const yOut = -seg(n, c.out + i * 2, 16, inCubic) * 112;
        inner.style.transform = `translateY(${yIn + yOut}%)`;
        const ln = c.lines[i];
        if (typeof ln === 'object') {
          const v = Math.round(ln.count * (1 - Math.pow(1 - clamp((n - ln.from) / (ln.to - ln.from)), 1.5)));
          const s = pad2(v);
          ln.digits[0].textContent = s[0];
          ln.digits[1].textContent = s[1];
        }
      });
      const kIn = seg(n, c.in + 2, 24, outCubic);
      c.kEl.style.opacity = kIn * (1 - gone);
      c.kEl.style.transform = `translateY(${(1 - kIn) * 14}px)`;
      if (c.bEl) {
        const bIn = seg(n, c.in + 14, 28, outCubic);
        c.bEl.style.opacity = 0.8 * bIn * (1 - gone);
        c.bEl.style.transform = `translateY(${(1 - bIn) * 18}px)`;
      }
      if (c.cEl) {
        const cIn = seg(n, c.ctaAt, 30, outExpo);
        c.cEl.style.opacity = cIn;
        c.cEl.style.transform = `translateY(${(1 - cIn) * 22}px)`;
      }
      if (c.aEl) {
        c.aEl.style.opacity = 1 - gone;
        c.aEl.style.transform = `translateY(${-gone * 16}px)`;
      }
    });

    specs.style.visibility = n >= SPEC_IN - 1 ? 'visible' : 'hidden';
    SPECS.forEach((s, i) => {
      const t0 = SPEC_IN + i * 7;
      s.el.style.setProperty('--rule', seg(n, t0, 34, outExpo));
      s.el.querySelector('.val span').style.transform = `translateY(${(1 - seg(n, t0 + 4, 36, outExpo)) * 115}%)`;
      const l = seg(n, t0 + 12, 26, outCubic);
      const lab = s.el.querySelector('.lab');
      lab.style.opacity = 0.75 * l;
      lab.style.transform = `translateX(${(1 - l) * 14}px)`;
    });
  }

  window.ready = document.fonts.ready.then(() => Promise.all([
    document.fonts.load('900 100px "Bodoni Moda"'), document.fonts.load('italic 800 40px "Bodoni Moda"'),
    document.fonts.load('500 100px "Bodoni Moda"'), document.fonts.load('700 70px "Bodoni Moda"'),
    document.fonts.load('500 15px "DM Mono"'), document.fonts.load('400 20px "DM Sans"'), document.fonts.load('600 18px "DM Sans"'),
  ])).then(() => { fit(); return true; });

  window.renderFrame = async (n) => {
    frame.src = `../assets/interp/final/f_${String(n).padStart(4, '0')}.jpg`;
    await frame.decode();
    update(n);
    return n;
  };
})();
