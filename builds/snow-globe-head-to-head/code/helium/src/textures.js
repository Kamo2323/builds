import * as THREE from 'three';

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return { c, ctx: c.getContext('2d') };
}

function configureTex(canvas, repeatX = 1, repeatY = 1, srgb = true) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 8;
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

export function createWalnutTextures() {
  const size = 1024;
  const rng = mulberry32(101);
  const { c: albedoC, ctx: aCtx } = makeCanvas(size, size);
  const { c: roughC, ctx: rCtx } = makeCanvas(size, size);
  const { c: bumpC, ctx: bCtx } = makeCanvas(size, size);

  // Rich dark walnut base
  aCtx.fillStyle = '#2d1a10';
  aCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = '#5a5a5a';
  rCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#808080';
  bCtx.fillRect(0, 0, size, size);

  // Horizontal plank seams (4 planks)
  const plankCount = 4;
  const plankH = size / plankCount;
  for (let p = 0; p < plankCount; p++) {
    const y0 = p * plankH;
    const toneShift = (rng() - 0.5) * 18;
    const baseR = Math.round(52 + toneShift);
    const baseG = Math.round(30 + toneShift * 0.6);
    const baseB = Math.round(18 + toneShift * 0.35);
    aCtx.fillStyle = `rgb(${baseR},${baseG},${baseB})`;
    aCtx.fillRect(0, y0, size, plankH);

    const knotX = rng() * size;
    const knotY = y0 + (0.25 + rng() * 0.5) * plankH;
    const knotR = 26 + rng() * 38;

    // Fine wood grain lines
    const lines = 220;
    for (let i = 0; i < lines; i++) {
      const ly = y0 + (i / lines) * plankH;
      const dark = rng() > 0.45;
      const alpha = 0.08 + rng() * 0.22;
      aCtx.strokeStyle = dark
        ? `rgba(18, 9, 4, ${alpha})`
        : `rgba(108, 66, 36, ${alpha * 0.72})`;
      aCtx.lineWidth = 0.8 + rng() * 2.2;

      rCtx.strokeStyle = dark
        ? `rgba(130, 130, 130, ${alpha * 0.9})`
        : `rgba(60, 60, 60, ${alpha * 0.7})`;
      rCtx.lineWidth = aCtx.lineWidth;

      bCtx.strokeStyle = dark
        ? `rgba(92, 92, 92, ${alpha * 1.1})`
        : `rgba(155, 155, 155, ${alpha * 0.8})`;
      bCtx.lineWidth = aCtx.lineWidth;

      const phase = rng() * Math.PI * 2;
      const amp = 2 + rng() * 6;
      const freq = 0.008 + rng() * 0.014;

      const drawWave = (ctx) => {
        ctx.beginPath();
        for (let x = 0; x <= size; x += 16) {
          const dx = x - knotX;
          const dy = ly - knotY;
          const dist = Math.sqrt(dx * dx + dy * dy * 2.5);
          const deflect = Math.exp(-(dist * dist) / (knotR * knotR * 3.0)) * Math.sign(dy || 1) * 18;
          const y = ly + Math.sin(x * freq + phase) * amp + deflect;
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      };
      drawWave(aCtx);
      drawWave(rCtx);
      drawWave(bCtx);
    }

    // Subtle dark knot oval
    const kg = aCtx.createRadialGradient(knotX, knotY, 2, knotX, knotY, knotR * 0.85);
    kg.addColorStop(0, 'rgba(14, 7, 4, 0.75)');
    kg.addColorStop(0.55, 'rgba(30, 16, 8, 0.35)');
    kg.addColorStop(1, 'rgba(30, 16, 8, 0)');
    aCtx.fillStyle = kg;
    aCtx.beginPath();
    aCtx.ellipse(knotX, knotY, knotR * 0.9, knotR * 0.42, 0, 0, Math.PI * 2);
    aCtx.fill();

    // Fine wood pores
    for (let k = 0; k < 420; k++) {
      const px = rng() * size;
      const py = y0 + rng() * plankH;
      const pw = 6 + rng() * 20;
      aCtx.fillStyle = 'rgba(10, 5, 2, 0.16)';
      aCtx.fillRect(px, py, pw, 1);
      rCtx.fillStyle = 'rgba(190, 190, 190, 0.35)';
      rCtx.fillRect(px, py, pw, 1.2);
      bCtx.fillStyle = 'rgba(65, 65, 65, 0.45)';
      bCtx.fillRect(px, py, pw, 1.2);
    }

    // Plank seam
    aCtx.fillStyle = 'rgba(8, 4, 2, 0.75)';
    aCtx.fillRect(0, y0, size, 2.5);
    bCtx.fillStyle = 'rgba(20, 20, 20, 0.95)';
    bCtx.fillRect(0, y0, size, 3);
    rCtx.fillStyle = 'rgba(220, 220, 220, 0.8)';
    rCtx.fillRect(0, y0, size, 3);
  }

  // Subtle satin varnish sheen streaks
  for (let i = 0; i < 65; i++) {
    const sy = rng() * size;
    const sh = 10 + rng() * 40;
    const g = rCtx.createLinearGradient(0, sy, 0, sy + sh);
    g.addColorStop(0, 'rgba(38, 38, 38, 0)');
    g.addColorStop(0.5, 'rgba(38, 38, 38, 0.18)');
    g.addColorStop(1, 'rgba(38, 38, 38, 0)');
    rCtx.fillStyle = g;
    rCtx.fillRect(0, sy, size, sh);
  }

  return {
    map: configureTex(albedoC, 3, 2, true),
    roughnessMap: configureTex(roughC, 3, 2, false),
    bumpMap: configureTex(bumpC, 3, 2, false),
  };
}

export function createCobblestoneTextures() {
  const size = 512;
  const rng = mulberry32(202);
  const { c: mapC, ctx: mCtx } = makeCanvas(size, size);
  const { c: bumpC, ctx: bCtx } = makeCanvas(size, size);
  const { c: roughC, ctx: rCtx } = makeCanvas(size, size);

  mCtx.fillStyle = '#252c38';
  mCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#242424';
  bCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = '#cfcfcf';
  rCtx.fillRect(0, 0, size, size);

  const rows = 20;
  const rowH = size / rows;
  for (let r = 0; r < rows; r++) {
    const cols = 12 + (r % 2);
    const colW = size / cols;
    const offset = (r % 2) * (colW * 0.5);
    for (let c = -1; c <= cols; c++) {
      const x = c * colW + offset + 2.2;
      const y = r * rowH + 2.2;
      const w = colW - 4.4 + (rng() - 0.5) * 2.5;
      const h = rowH - 4.4 + (rng() - 0.5) * 2;
      const v = 54 + Math.floor(rng() * 34);
      const warm = rng() > 0.65 ? 10 : 0;
      const cool = rng() > 0.5 ? 12 : 4;
      const snowDust = rng() > 0.72;

      mCtx.fillStyle = snowDust
        ? `rgb(${155 + Math.floor(rng() * 45)},${165 + Math.floor(rng() * 45)},${185 + Math.floor(rng() * 40)})`
        : `rgb(${v + warm},${v + 4},${v + cool + 8})`;
      mCtx.beginPath();
      mCtx.roundRect(x, y, w, h, 4.5);
      mCtx.fill();

      const bv = snowDust ? 215 : 155 + Math.floor(rng() * 55);
      bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bCtx.beginPath();
      bCtx.roundRect(x, y, w, h, 4.5);
      bCtx.fill();

      // Wet thawed winter cobbles: dark glossy stone + glistening puddles contrasting powdery snow!
      const rv = snowDust ? 205 : 22 + Math.floor(rng() * 44);
      rCtx.fillStyle = `rgb(${rv},${rv},${rv})`;
      rCtx.beginPath();
      rCtx.roundRect(x, y, w, h, 4.5);
      rCtx.fill();
    }
  }

  // Glistening dark wet-ice meltwater puddle patches reflecting warm lamps & tram glow!
  for (let i = 0; i < 28; i++) {
    const px = rng() * size;
    const py = rng() * size;
    const pr = 22 + rng() * 68;
    const pg = rCtx.createRadialGradient(px, py, 0, px, py, pr);
    pg.addColorStop(0, 'rgba(6, 6, 6, 0.92)');
    pg.addColorStop(0.65, 'rgba(18, 18, 18, 0.65)');
    pg.addColorStop(1, 'rgba(80, 80, 80, 0)');
    rCtx.fillStyle = pg;
    rCtx.beginPath();
    rCtx.arc(px, py, pr, 0, Math.PI * 2);
    rCtx.fill();

    const mg = mCtx.createRadialGradient(px, py, 0, px, py, pr);
    mg.addColorStop(0, 'rgba(18, 24, 34, 0.42)');
    mg.addColorStop(1, 'rgba(18, 24, 34, 0)');
    mCtx.fillStyle = mg;
    mCtx.beginPath();
    mCtx.arc(px, py, pr, 0, Math.PI * 2);
    mCtx.fill();
  }

  // Snow patches in mortar crevices
  for (let i = 0; i < 480; i++) {
    const sx = rng() * size;
    const sy = rng() * size;
    const sr = 3 + rng() * 14;
    const g = mCtx.createRadialGradient(sx, sy, 0, sx, sy, sr);
    g.addColorStop(0, 'rgba(220,234,252,0.55)');
    g.addColorStop(1, 'rgba(220,234,252,0)');
    mCtx.fillStyle = g;
    mCtx.beginPath();
    mCtx.arc(sx, sy, sr, 0, Math.PI * 2);
    mCtx.fill();
  }

  return {
    map: configureTex(mapC, 12, 12, true),
    bumpMap: configureTex(bumpC, 12, 12, false),
    roughnessMap: configureTex(roughC, 12, 12, false),
  };
}

export function createSnowGroundTextures() {
  const size = 512;
  const rng = mulberry32(303);
  const { c: mapC, ctx: mCtx } = makeCanvas(size, size);
  const { c: roughC, ctx: rCtx } = makeCanvas(size, size);
  const { c: bumpC, ctx: bCtx } = makeCanvas(size, size);

  mCtx.fillStyle = '#dce8f8';
  mCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = '#d4d4d4';
  rCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#808080';
  bCtx.fillRect(0, 0, size, size);

  for (let i = 0; i < 320; i++) {
    const x = rng() * size;
    const y = rng() * size;
    const r = 18 + rng() * 58;
    const bright = rng() > 0.45;
    const mg = mCtx.createRadialGradient(x, y, 0, x, y, r);
    mg.addColorStop(0, bright ? 'rgba(248,252,255,0.22)' : 'rgba(166,192,226,0.20)');
    mg.addColorStop(1, 'rgba(220,232,248,0)');
    mCtx.fillStyle = mg;
    mCtx.beginPath();
    mCtx.arc(x, y, r, 0, Math.PI * 2);
    mCtx.fill();

    const bg = bCtx.createRadialGradient(x, y, 0, x, y, r);
    bg.addColorStop(0, bright ? 'rgba(200,200,200,0.25)' : 'rgba(80,80,80,0.22)');
    bg.addColorStop(1, 'rgba(128,128,128,0)');
    bCtx.fillStyle = bg;
    bCtx.beginPath();
    bCtx.arc(x, y, r, 0, Math.PI * 2);
    bCtx.fill();
  }

  // Micro ice crystal glints in roughness
  for (let i = 0; i < 2400; i++) {
    const x = rng() * size;
    const y = rng() * size;
    const s = 1 + rng() * 1.8;
    rCtx.fillStyle = rng() > 0.3 ? 'rgba(28,28,28,0.8)' : 'rgba(70,70,70,0.5)';
    rCtx.fillRect(x, y, s, s);
  }

  return {
    map: configureTex(mapC, 4, 4, true),
    roughnessMap: configureTex(roughC, 4, 4, false),
    bumpMap: configureTex(bumpC, 4, 4, false),
  };
}

export function createIceTextures() {
  const size = 512;
  const rng = mulberry32(404);
  const { c: mapC, ctx: mCtx } = makeCanvas(size, size);
  const { c: roughC, ctx: rCtx } = makeCanvas(size, size);
  const { c: bumpC, ctx: bCtx } = makeCanvas(size, size);

  const g = mCtx.createLinearGradient(0, 0, size, size);
  g.addColorStop(0, '#1e4266');
  g.addColorStop(0.5, '#2b5e86');
  g.addColorStop(1, '#1a3859');
  mCtx.fillStyle = g;
  mCtx.fillRect(0, 0, size, size);

  rCtx.fillStyle = '#202020';
  rCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#808080';
  bCtx.fillRect(0, 0, size, size);

  // Sub-surface cloudy frozen patches
  for (let i = 0; i < 120; i++) {
    const x = rng() * size;
    const y = rng() * size;
    const r = 16 + rng() * 70;
    const cg = mCtx.createRadialGradient(x, y, 0, x, y, r);
    cg.addColorStop(0, 'rgba(130, 192, 232, 0.24)');
    cg.addColorStop(1, 'rgba(40, 90, 130, 0)');
    mCtx.fillStyle = cg;
    mCtx.beginPath();
    mCtx.arc(x, y, r, 0, Math.PI * 2);
    mCtx.fill();

    const rg = rCtx.createRadialGradient(x, y, 0, x, y, r);
    rg.addColorStop(0, 'rgba(110, 110, 110, 0.4)');
    rg.addColorStop(1, 'rgba(30, 30, 30, 0)');
    rCtx.fillStyle = rg;
    rCtx.beginPath();
    rCtx.arc(x, y, r, 0, Math.PI * 2);
    rCtx.fill();
  }

  // Deep ice fracture veins
  for (let i = 0; i < 24; i++) {
    let x = rng() * size;
    let y = rng() * size;
    let ang = rng() * Math.PI * 2;
    mCtx.strokeStyle = 'rgba(205, 235, 255, 0.36)';
    mCtx.lineWidth = 0.7 + rng() * 1.2;
    bCtx.strokeStyle = 'rgba(35,35,35,0.6)';
    bCtx.lineWidth = 1.1;
    mCtx.beginPath();
    bCtx.beginPath();
    mCtx.moveTo(x, y);
    bCtx.moveTo(x, y);
    const segs = 5 + Math.floor(rng() * 8);
    for (let s = 0; s < segs; s++) {
      ang += (rng() - 0.5) * 0.9;
      x += Math.cos(ang) * (16 + rng() * 34);
      y += Math.sin(ang) * (16 + rng() * 34);
      mCtx.lineTo(x, y);
      bCtx.lineTo(x, y);
    }
    mCtx.stroke();
    bCtx.stroke();
  }

  // Skate blade curved etchings!
  for (let i = 0; i < 160; i++) {
    const cx = rng() * size;
    const cy = rng() * size;
    const rad = 25 + rng() * 110;
    const a0 = rng() * Math.PI * 2;
    const sweep = 0.4 + rng() * 1.2;
    mCtx.strokeStyle = 'rgba(235, 248, 255, 0.25)';
    mCtx.lineWidth = 0.65;
    mCtx.beginPath();
    mCtx.arc(cx, cy, rad, a0, a0 + sweep);
    mCtx.stroke();

    rCtx.strokeStyle = 'rgba(180, 180, 180, 0.55)';
    rCtx.lineWidth = 0.9;
    rCtx.beginPath();
    rCtx.arc(cx, cy, rad, a0, a0 + sweep);
    rCtx.stroke();
  }

  return {
    map: configureTex(mapC, 5, 2, true),
    roughnessMap: configureTex(roughC, 5, 2, false),
    bumpMap: configureTex(bumpC, 5, 2, false),
  };
}

export function createFacadeSet(styleIndex) {
  const palettes = [
    { wall: '#7c3f34', trim: '#c7b89f', mortar: '#562922', timber: false, brick: true },  // warm brick
    { wall: '#b89468', trim: '#e0d3be', mortar: '#997a54', timber: true, brick: false },  // ochre half-timber
    { wall: '#556b78', trim: '#cbd2d6', mortar: '#3f515c', timber: false, brick: false }, // slate blue-grey plaster
    { wall: '#9f6a4f', trim: '#ddd2c1', mortar: '#7b4f3a', timber: false, brick: false }, // terracotta stucco
    { wall: '#52685a', trim: '#d5cfb9', mortar: '#3b4e42', timber: true, brick: false },  // heritage sage
    { wall: '#8f8479', trim: '#dad4cb', mortar: '#6b6258', timber: false, brick: true },  // limestone townhouse
  ];
  const pal = palettes[styleIndex % palettes.length];
  const rng = mulberry32(500 + styleIndex * 37);
  const W = 512;
  const H = 512;

  const { c: mapC, ctx: mCtx } = makeCanvas(W, H);
  const { c: emC, ctx: eCtx } = makeCanvas(W, H);
  const { c: bumpC, ctx: bCtx } = makeCanvas(W, H);

  mCtx.fillStyle = pal.wall;
  mCtx.fillRect(0, 0, W, H);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, W, H);
  bCtx.fillStyle = '#909090';
  bCtx.fillRect(0, 0, W, H);

  // Subtle plaster / brick surface variation
  if (pal.brick) {
    const bh = 16;
    const bw = 38;
    for (let y = 0; y < H; y += bh) {
      const off = ((y / bh) % 2) * (bw * 0.5);
      for (let x = -bw; x < W + bw; x += bw) {
        const shade = (rng() - 0.5) * 26;
        mCtx.fillStyle = `rgba(${shade > 0 ? 255 : 0},${shade > 0 ? 230 : 0},${shade > 0 ? 210 : 0},${Math.abs(shade) / 255})`;
        mCtx.fillRect(x + off + 1, y + 1, bw - 2, bh - 2);
        mCtx.strokeStyle = pal.mortar;
        mCtx.lineWidth = 1.5;
        mCtx.strokeRect(x + off, y, bw, bh);
        bCtx.strokeStyle = '#555';
        bCtx.lineWidth = 1.5;
        bCtx.strokeRect(x + off, y, bw, bh);
      }
    }
  } else {
    for (let i = 0; i < 650; i++) {
      const x = rng() * W;
      const y = rng() * H;
      const r = 8 + rng() * 34;
      mCtx.fillStyle = rng() > 0.5 ? 'rgba(255,245,230,0.035)' : 'rgba(15,18,26,0.055)';
      mCtx.beginPath();
      mCtx.arc(x, y, r, 0, Math.PI * 2);
      mCtx.fill();
    }
  }

  // Dark weathered plinth along ground floor bottom
  mCtx.fillStyle = 'rgba(28, 30, 38, 0.42)';
  mCtx.fillRect(0, H - 54, W, 54);

  // Horizontal cornice bands
  const floors = 4;
  const floorH = H / floors;
  for (let f = 1; f < floors; f++) {
    const fy = f * floorH;
    mCtx.fillStyle = pal.trim;
    mCtx.fillRect(0, fy - 4, W, 8);
    bCtx.fillStyle = '#ddd';
    bCtx.fillRect(0, fy - 4, W, 8);
  }

  // Optional half-timber framing
  if (pal.timber) {
    mCtx.strokeStyle = '#332219';
    mCtx.lineWidth = 9;
    bCtx.strokeStyle = '#ccc';
    bCtx.lineWidth = 9;
    for (let f = 0; f < floors - 1; f++) {
      const y0 = f * floorH;
      const y1 = y0 + floorH;
      mCtx.strokeRect(4, y0 + 4, W - 8, floorH - 8);
      for (let x = 128; x < W; x += 128) {
        mCtx.beginPath();
        mCtx.moveTo(x, y0);
        mCtx.lineTo(x, y1);
        mCtx.stroke();
      }
    }
  }

  // Windows (4 cols x 3 upper floors + ground floor shopfronts/arched windows!)
  const cols = 4;
  const colW = W / cols;
  const glowColors = ['#ffd38a', '#ffbe66', '#ffe4b5', '#ffa952', '#ffcf7d', '#c5e0ff'];
  for (let f = 0; f < floors; f++) {
    const isGround = f === floors - 1;
    for (let c = 0; c < cols; c++) {
      const cx = c * colW + colW * 0.5;
      const ww = isGround ? colW * 0.62 : colW * 0.44;
      const wh = isGround ? floorH * 0.72 : floorH * 0.56;
      const wx = cx - ww * 0.5;
      const wy = f * floorH + (isGround ? floorH * 0.2 : floorH * 0.22);

      // Stone trim frame
      mCtx.fillStyle = pal.trim;
      mCtx.fillRect(wx - 7, wy - 8, ww + 14, wh + 14);
      bCtx.fillStyle = '#e0e0e0';
      bCtx.fillRect(wx - 7, wy - 8, ww + 14, wh + 14);

      // Snowy sill ledge
      mCtx.fillStyle = '#e7f0fb';
      mCtx.fillRect(wx - 10, wy + wh + 2, ww + 20, 7);

      // Window lit probability (higher on ground floor shops!)
      const litProb = isGround ? 0.88 : 0.68;
      const lit = rng() < litProb;

      if (lit) {
        const gCol = isGround
          ? glowColors[Math.floor(rng() * 4)]
          : glowColors[Math.floor(rng() * glowColors.length)];
        const wg = eCtx.createLinearGradient(wx, wy, wx, wy + wh);
        wg.addColorStop(0, gCol);
        wg.addColorStop(1, '#ff9c3f');
        eCtx.fillStyle = wg;
        eCtx.fillRect(wx, wy, ww, wh);

        // Warm interior gradient also in albedo
        mCtx.fillStyle = gCol;
        mCtx.fillRect(wx, wy, ww, wh);

        // Subtle curtain / cozy interior shadows
        if (rng() > 0.35 && !isGround) {
          eCtx.fillStyle = 'rgba(20, 12, 6, 0.48)';
          eCtx.fillRect(wx, wy, ww * 0.24, wh * 0.65);
          eCtx.fillRect(wx + ww * 0.76, wy, ww * 0.24, wh * 0.65);
        }
      } else {
        // Dark reflective midnight glass
        const dg = mCtx.createLinearGradient(wx, wy, wx + ww, wy + wh);
        dg.addColorStop(0, '#131d2d');
        dg.addColorStop(0.5, '#1e2f49');
        dg.addColorStop(1, '#0e1624');
        mCtx.fillStyle = dg;
        mCtx.fillRect(wx, wy, ww, wh);
      }

      // Mullions / windowpanes
      const mCol = '#2a201b';
      mCtx.strokeStyle = mCol;
      eCtx.strokeStyle = '#000000';
      mCtx.lineWidth = isGround ? 4 : 3.5;
      eCtx.lineWidth = isGround ? 4.5 : 4;
      mCtx.beginPath();
      eCtx.beginPath();
      mCtx.moveTo(cx, wy);
      mCtx.lineTo(cx, wy + wh);
      eCtx.moveTo(cx, wy);
      eCtx.lineTo(cx, wy + wh);
      const hy = wy + wh * (isGround ? 0.34 : 0.45);
      mCtx.moveTo(wx, hy);
      mCtx.lineTo(wx + ww, hy);
      eCtx.moveTo(wx, hy);
      eCtx.lineTo(wx + ww, hy);
      mCtx.stroke();
      eCtx.stroke();

      bCtx.fillStyle = '#303030';
      bCtx.fillRect(wx, wy, ww, wh);
    }
  }

  // Soft snow dust near eaves top edge
  const sg = mCtx.createLinearGradient(0, 0, 0, 26);
  sg.addColorStop(0, 'rgba(232,242,255,0.62)');
  sg.addColorStop(1, 'rgba(232,242,255,0)');
  mCtx.fillStyle = sg;
  mCtx.fillRect(0, 0, W, 26);

  return {
    map: configureTex(mapC, 1, 1, true),
    emissiveMap: configureTex(emC, 1, 1, true),
    bumpMap: configureTex(bumpC, 1, 1, false),
  };
}

export function createClockFaceTexture() {
  const size = 512;
  const { c, ctx } = makeCanvas(size, size);
  const cx = size / 2;
  const cy = size / 2;
  const r = size * 0.47;

  // Warm backlit alabaster dial
  const g = ctx.createRadialGradient(cx, cy, r * 0.08, cx, cy, r);
  g.addColorStop(0, '#fff7dc');
  g.addColorStop(0.75, '#ffe0a0');
  g.addColorStop(1, '#d99848');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fill();

  // Outer antique gold bezel ring
  ctx.strokeStyle = '#3a2712';
  ctx.lineWidth = 22;
  ctx.stroke();
  ctx.strokeStyle = '#f2c15f';
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.arc(cx, cy, r - 18, 0, Math.PI * 2);
  ctx.stroke();

  // Inner minute ticks
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * Math.PI * 2 - Math.PI / 2;
    const isHour = i % 5 === 0;
    const r0 = r - (isHour ? 42 : 30);
    const r1 = r - 20;
    ctx.strokeStyle = '#1f160c';
    ctx.lineWidth = isHour ? 7 : 2.5;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
    ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
    ctx.stroke();
  }

  // Roman numerals
  const numerals = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
  ctx.fillStyle = '#1a1209';
  ctx.font = 'bold 46px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
    const nr = r - 76;
    ctx.save();
    ctx.translate(cx + Math.cos(a) * nr, cy + Math.sin(a) * nr);
    ctx.rotate(a + Math.PI / 2);
    ctx.fillText(numerals[i], 0, 0);
    ctx.restore();
  }

  // Ornate inner filigree circle
  ctx.strokeStyle = 'rgba(58,39,18,0.6)';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.45, 0, Math.PI * 2);
  ctx.stroke();

  // Center rosette
  ctx.fillStyle = '#24180c';
  ctx.beginPath();
  ctx.arc(cx, cy, 16, 0, Math.PI * 2);
  ctx.fill();

  return configureTex(c, 1, 1, true);
}

export function createPlaqueTexture() {
  const { c, ctx } = makeCanvas(512, 128);
  const g = ctx.createLinearGradient(0, 0, 512, 128);
  g.addColorStop(0, '#8f6c2f');
  g.addColorStop(0.5, '#d6b064');
  g.addColorStop(1, '#7a5922');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 128);

  ctx.strokeStyle = '#3b2810';
  ctx.lineWidth = 6;
  ctx.strokeRect(10, 10, 492, 108);
  ctx.strokeStyle = '#ffe5a3';
  ctx.lineWidth = 2;
  ctx.strokeRect(18, 18, 476, 92);

  // Corner rivets
  for (const [rx, ry] of [[30, 30], [482, 30], [30, 98], [482, 98]]) {
    ctx.fillStyle = '#3e2912';
    ctx.beginPath();
    ctx.arc(rx, ry, 6, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.fillStyle = '#261708';
  ctx.font = 'bold 42px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('KLEINBRÜCK', 256, 54);
  ctx.font = 'italic 20px Georgia, serif';
  ctx.fillText('WINTER · 1926', 256, 90);

  return configureTex(c, 1, 1, true);
}

export function createStripedAwningTexture(colorA = '#8c2329', colorB = '#ece4d3') {
  const { c, ctx } = makeCanvas(256, 256);
  const stripes = 8;
  const sw = 256 / stripes;
  for (let i = 0; i < stripes; i++) {
    ctx.fillStyle = i % 2 === 0 ? colorA : colorB;
    ctx.fillRect(i * sw, 0, sw, 256);
  }
  // Dust of snow on top
  const sg = ctx.createLinearGradient(0, 0, 0, 130);
  sg.addColorStop(0, 'rgba(235, 244, 255, 0.85)');
  sg.addColorStop(0.55, 'rgba(235, 244, 255, 0.35)');
  sg.addColorStop(1, 'rgba(235, 244, 255, 0)');
  ctx.fillStyle = sg;
  ctx.fillRect(0, 0, 256, 130);
  return configureTex(c, 1, 1, true);
}

export function createSnowflakeSprite() {
  const size = 128;
  const { c, ctx } = makeCanvas(size, size);
  const cx = size / 2;
  const cy = size / 2;
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 0.48);
  g.addColorStop(0, 'rgba(255,255,255,1.0)');
  g.addColorStop(0.28, 'rgba(240,248,255,0.92)');
  g.addColorStop(0.62, 'rgba(210,232,255,0.32)');
  g.addColorStop(1, 'rgba(200,225,255,0.0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, size * 0.48, 0, Math.PI * 2);
  ctx.fill();
  return new THREE.CanvasTexture(c);
}

export function createGlowSprite() {
  const size = 128;
  const { c, ctx } = makeCanvas(size, size);
  const cx = size / 2;
  const cy = size / 2;
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 0.5);
  g.addColorStop(0, 'rgba(255, 246, 214, 1.0)');
  g.addColorStop(0.18, 'rgba(255, 210, 128, 0.72)');
  g.addColorStop(0.45, 'rgba(255, 160, 64, 0.22)');
  g.addColorStop(1, 'rgba(255, 130, 32, 0.0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, size * 0.5, 0, Math.PI * 2);
  ctx.fill();
  return new THREE.CanvasTexture(c);
}

export function createLeatherBlotterTexture() {
  const size = 512;
  const rng = mulberry32(606);
  const { c, ctx } = makeCanvas(size, size);
  ctx.fillStyle = '#111b19';
  ctx.fillRect(0, 0, size, size);
  for (let i = 0; i < 6000; i++) {
    const x = rng() * size;
    const y = rng() * size;
    ctx.fillStyle = rng() > 0.5 ? 'rgba(34,54,48,0.22)' : 'rgba(6,10,9,0.28)';
    ctx.fillRect(x, y, 2, 2);
  }
  ctx.strokeStyle = 'rgba(202, 160, 74, 0.65)';
  ctx.lineWidth = 4;
  ctx.strokeRect(20, 20, size - 40, size - 40);
  ctx.lineWidth = 1.5;
  ctx.strokeRect(28, 28, size - 56, size - 56);
  return configureTex(c, 1, 1, true);
}

export function createBookCoverTexture(title, color = '#4f1b1d') {
  const { c, ctx } = makeCanvas(512, 128);
  ctx.fillStyle = color;
  ctx.fillRect(0, 0, 512, 128);
  // Gold foil spine bands
  ctx.fillStyle = '#c8a256';
  for (const x of [36, 46, 120, 392, 466, 476]) {
    ctx.fillRect(x, 0, 4, 128);
  }
  ctx.fillStyle = '#e8cb88';
  ctx.font = 'bold 28px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(title, 256, 64);
  return configureTex(c, 1, 1, true);
}

export function createWallPanelTexture() {
  const size = 512;
  const rng = mulberry32(707);
  const { c, ctx } = makeCanvas(size, size);
  ctx.fillStyle = '#111622';
  ctx.fillRect(0, 0, size, size);
  // Subtle wainscoting rectangles
  ctx.strokeStyle = '#1c2436';
  ctx.lineWidth = 10;
  for (let x = 24; x < size; x += 256) {
    ctx.strokeRect(x, 40, 208, 432);
    ctx.strokeStyle = '#0c101a';
    ctx.lineWidth = 4;
    ctx.strokeRect(x + 12, 52, 184, 408);
    ctx.strokeStyle = '#1c2436';
    ctx.lineWidth = 10;
  }
  for (let i = 0; i < 800; i++) {
    ctx.fillStyle = rng() > 0.5 ? 'rgba(255,255,255,0.01)' : 'rgba(0,0,0,0.03)';
    ctx.fillRect(rng() * size, rng() * size, 3 + rng() * 14, 1 + rng() * 3);
  }
  return configureTex(c, 4, 1, true);
}

export function createAshlarStoneTextures() {
  const size = 512;
  const rng = mulberry32(808);
  const { c: mapC, ctx: mCtx } = makeCanvas(size, size);
  const { c: bumpC, ctx: bCtx } = makeCanvas(size, size);

  mCtx.fillStyle = '#5e564d';
  mCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#383838';
  bCtx.fillRect(0, 0, size, size);

  const rows = 14;
  const rh = size / rows;
  for (let r = 0; r < rows; r++) {
    const cols = 6;
    const cw = size / cols;
    const off = (r % 2) * (cw * 0.5);
    for (let c = -1; c <= cols; c++) {
      const x = c * cw + off + 2;
      const y = r * rh + 2;
      const w = cw - 4;
      const h = rh - 4;
      const v = 104 + Math.floor((rng() - 0.5) * 34);
      mCtx.fillStyle = `rgb(${v + 10},${v + 2},${v - 8})`;
      mCtx.fillRect(x, y, w, h);
      // Slight chisel texture
      for (let i = 0; i < 20; i++) {
        mCtx.fillStyle = rng() > 0.5 ? 'rgba(255,244,225,0.05)' : 'rgba(20,16,12,0.08)';
        mCtx.fillRect(x + rng() * w, y + rng() * h, 4 + rng() * 10, 2);
      }
      const bv = 165 + Math.floor((rng() - 0.5) * 45);
      bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bCtx.fillRect(x, y, w, h);
    }
  }
  // Faint frosted lichen / snow dust streaks along joints
  for (let i = 0; i < 160; i++) {
    const x = rng() * size;
    const y = Math.floor(rng() * rows) * rh;
    mCtx.fillStyle = 'rgba(218,228,244,0.16)';
    mCtx.fillRect(x, y - 1, 8 + rng() * 24, 3);
  }
  return {
    map: configureTex(mapC, 1, 2, true),
    bumpMap: configureTex(bumpC, 1, 2, false),
  };
}

export function createWatchFaceTexture() {
  const size = 256;
  const { c, ctx } = makeCanvas(size, size);
  const cx = size / 2;
  const cy = size / 2;
  const r = size * 0.46;

  const g = ctx.createRadialGradient(cx, cy, 4, cx, cy, r);
  g.addColorStop(0, '#f4ebd4');
  g.addColorStop(0.85, '#dfd0ad');
  g.addColorStop(1, '#b8a072');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = '#2d2112';
  ctx.lineWidth = 4;
  ctx.stroke();

  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * Math.PI * 2 - Math.PI / 2;
    const maj = i % 5 === 0;
    ctx.strokeStyle = '#1f160c';
    ctx.lineWidth = maj ? 3.2 : 1.2;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * (r - (maj ? 16 : 9)), cy + Math.sin(a) * (r - (maj ? 16 : 9)));
    ctx.lineTo(cx + Math.cos(a) * (r - 4), cy + Math.sin(a) * (r - 4));
    ctx.stroke();
  }
  const nums = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
  ctx.fillStyle = '#1d140b';
  ctx.font = 'bold 20px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
    ctx.fillText(nums[i], cx + Math.cos(a) * (r - 30), cy + Math.sin(a) * (r - 30));
  }
  return configureTex(c, 1, 1, true);
}

export function createTramSignTexture() {
  const { c, ctx } = makeCanvas(256, 64);
  ctx.fillStyle = '#1e160e';
  ctx.fillRect(0, 0, 256, 64);
  ctx.strokeStyle = '#e6bd64';
  ctx.lineWidth = 4;
  ctx.strokeRect(4, 4, 248, 56);
  ctx.fillStyle = '#ffe29c';
  ctx.font = 'bold 28px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('7 · MARKTPLATZ', 128, 33);
  return configureTex(c, 1, 1, true);
}

export function createShopSignTexture(label, bg = '#2b1b14') {
  const { c, ctx } = makeCanvas(256, 96);
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 256, 96);
  ctx.strokeStyle = '#dfb55c';
  ctx.lineWidth = 6;
  ctx.strokeRect(5, 5, 246, 86);
  ctx.strokeStyle = '#6f5020';
  ctx.lineWidth = 2;
  ctx.strokeRect(12, 12, 232, 72);
  ctx.fillStyle = '#ffe4a8';
  ctx.font = 'bold 34px Georgia, serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(label, 128, 49);
  return configureTex(c, 1, 1, true);
}
