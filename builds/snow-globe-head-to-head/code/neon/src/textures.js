import * as THREE from 'three';
import { createRng } from './constants.js';

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return { canvas: c, ctx: c.getContext('2d') };
}

function finalizeTex(canvas, { srgb = true, repeat = [1, 1], anisotropy = 8 } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat[0], repeat[1]);
  tex.anisotropy = anisotropy;
  if (srgb) tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Simple 2D value noise for organic procedural textures
function createNoise2D(seed) {
  const rng = createRng(seed);
  const size = 128;
  const grid = new Float32Array(size * size);
  for (let i = 0; i < grid.length; i++) grid[i] = rng();
  const sample = (x, y) => {
    const xi = ((Math.floor(x) % size) + size) % size;
    const yi = ((Math.floor(y) % size) + size) % size;
    const x1 = (xi + 1) % size;
    const y1 = (yi + 1) % size;
    const fx = x - Math.floor(x);
    const fy = y - Math.floor(y);
    const sx = fx * fx * (3 - 2 * fx);
    const sy = fy * fy * (3 - 2 * fy);
    const n00 = grid[yi * size + xi];
    const n10 = grid[yi * size + x1];
    const n01 = grid[y1 * size + xi];
    const n11 = grid[y1 * size + x1];
    const nx0 = n00 + (n10 - n00) * sx;
    const nx1 = n01 + (n11 - n01) * sx;
    return nx0 + (nx1 - nx0) * sy;
  };
  return function fbm(x, y, octaves = 4) {
    let val = 0, amp = 0.5, freq = 1.0, norm = 0;
    for (let o = 0; o < octaves; o++) {
      val += sample(x * freq, y * freq) * amp;
      norm += amp;
      amp *= 0.5;
      freq *= 2.02;
    }
    return val / norm;
  };
}

// 1. Rich Dark Walnut Desk PBR maps (color + roughness + bump)
export function createWalnutWoodTextures() {
  const W = 1024, H = 1024;
  const fbm = createNoise2D(101);
  const col = makeCanvas(W, H);
  const rough = makeCanvas(W, H);
  const bump = makeCanvas(W, H);

  const cData = col.ctx.createImageData(W, H);
  const rData = rough.ctx.createImageData(W, H);
  const bData = bump.ctx.createImageData(W, H);

  // Subtle plank seams across desk width
  const plankCount = 5;
  for (let y = 0; y < H; y++) {
    const v = y / H;
    const plankIdx = Math.floor(v * plankCount);
    const plankLocalV = (v * plankCount) % 1;
    const seamDist = Math.min(plankLocalV, 1 - plankLocalV);
    const seamMask = seamDist < 0.006 ? seamDist / 0.006 : 1.0;
    const plankOffset = plankIdx * 17.3;

    for (let x = 0; x < W; x++) {
      const u = x / W;
      const warp = fbm(u * 3.0 + plankOffset, v * 12.0 + plankOffset, 4) * 2.2;
      const grainPhase = (v * 38.0 + warp * 4.5 + Math.sin(u * 4.0 + plankOffset) * 1.4);
      const ring = 0.5 + 0.5 * Math.sin(grainPhase * Math.PI);
      const fine = fbm(u * 40.0, v * 180.0, 3);
      const pore = Math.pow(fine, 3.0);

      // Rich deep roasted walnut palette
      const plankShade = 0.88 + 0.22 * ((plankIdx * 37) % 5) / 4;
      const tone = (0.34 + ring * 0.44 + fine * 0.16 - pore * 0.22) * plankShade * (0.45 + 0.55 * seamMask);

      const r = Math.min(255, Math.max(0, Math.round(tone * 92)));
      const g = Math.min(255, Math.max(0, Math.round(tone * 53)));
      const b = Math.min(255, Math.max(0, Math.round(tone * 33)));

      // Satin varnished wood roughness: smoother on high grain, rougher in pores & seams
      const roughVal = Math.min(255, Math.max(0, Math.round((0.22 + (1 - ring) * 0.14 + pore * 0.25 + (1 - seamMask) * 0.45) * 255)));
      const bumpVal = Math.min(255, Math.max(0, Math.round((0.5 + ring * 0.22 - pore * 0.35 - (1 - seamMask) * 0.45) * 255)));

      const i = (y * W + x) * 4;
      cData.data[i] = r; cData.data[i + 1] = g; cData.data[i + 2] = b; cData.data[i + 3] = 255;
      rData.data[i] = roughVal; rData.data[i + 1] = roughVal; rData.data[i + 2] = roughVal; rData.data[i + 3] = 255;
      bData.data[i] = bumpVal; bData.data[i + 1] = bumpVal; bData.data[i + 2] = bumpVal; bData.data[i + 3] = 255;
    }
  }
  col.ctx.putImageData(cData, 0, 0);
  rough.ctx.putImageData(rData, 0, 0);
  bump.ctx.putImageData(bData, 0, 0);

  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [2.5, 2.0] }),
    roughnessMap: finalizeTex(rough.canvas, { srgb: false, repeat: [2.5, 2.0] }),
    bumpMap: finalizeTex(bump.canvas, { srgb: false, repeat: [2.5, 2.0] }),
  };
}

// 2. Mahogany pedestal wood texture (deep red-brown satin grain)
export function createMahoganyTexture() {
  const W = 512, H = 512;
  const fbm = createNoise2D(202);
  const { canvas, ctx } = makeCanvas(W, H);
  const img = ctx.createImageData(W, H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const u = x / W, v = y / H;
      const w = fbm(u * 6, v * 4, 4);
      const streak = 0.5 + 0.5 * Math.sin((u * 26 + w * 4.0) * Math.PI);
      const fine = fbm(u * 60, v * 15, 2);
      const t = 0.4 + streak * 0.42 + fine * 0.18;
      const i = (y * W + x) * 4;
      img.data[i] = Math.round(t * 98);
      img.data[i + 1] = Math.round(t * 36);
      img.data[i + 2] = Math.round(t * 24);
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return finalizeTex(canvas, { srgb: true, repeat: [3, 1] });
}

// 3. Engraved Antique Brass Plaque ("WINTERSTADT · 1894")
export function createBrassPlaqueTextures() {
  const W = 1024, H = 320;
  const col = makeCanvas(W, H);
  const bump = makeCanvas(W, H);
  const c = col.ctx, b = bump.ctx;

  // Brushed gold-brass gradient
  const grad = c.createLinearGradient(0, 0, W, H);
  grad.addColorStop(0, '#c89e4b');
  grad.addColorStop(0.35, '#e8c775');
  grad.addColorStop(0.55, '#b68936');
  grad.addColorStop(0.8, '#e3be68');
  grad.addColorStop(1, '#9d7229');
  c.fillStyle = grad;
  c.fillRect(0, 0, W, H);

  // Subtle horizontal brushed scratches
  const rng = createRng(303);
  for (let i = 0; i < 900; i++) {
    const y = rng() * H;
    c.strokeStyle = rng() > 0.5 ? 'rgba(255,240,195,0.08)' : 'rgba(60,38,10,0.09)';
    c.lineWidth = 1;
    c.beginPath();
    c.moveTo(0, y);
    c.lineTo(W, y + (rng() - 0.5) * 2);
    c.stroke();
  }

  // Bump base neutral
  b.fillStyle = '#c8c8c8';
  b.fillRect(0, 0, W, H);

  // Double engraved decorative border + corner rivets
  const drawFrame = (ctx, strokeCol, lw) => {
    ctx.strokeStyle = strokeCol;
    ctx.lineWidth = lw;
    ctx.strokeRect(18, 18, W - 36, H - 36);
    ctx.lineWidth = lw * 0.55;
    ctx.strokeRect(30, 30, W - 60, H - 60);
  };
  drawFrame(c, '#4b330f', 5);
  drawFrame(b, '#303030', 6);

  // Corner brass rivets
  const corners = [[52, 52], [W - 52, 52], [52, H - 52], [W - 52, H - 52]];
  for (const [rx, ry] of corners) {
    c.fillStyle = '#5e4014';
    c.beginPath(); c.arc(rx, ry, 11, 0, Math.PI * 2); c.fill();
    c.fillStyle = '#f2d98e';
    c.beginPath(); c.arc(rx - 2, ry - 2, 7, 0, Math.PI * 2); c.fill();
    b.fillStyle = '#ffffff';
    b.beginPath(); b.arc(rx, ry, 10, 0, Math.PI * 2); b.fill();
  }

  // Engraved Serif Typography
  c.textAlign = 'center';
  c.textBaseline = 'middle';
  b.textAlign = 'center';
  b.textBaseline = 'middle';

  c.font = 'bold 78px Georgia, "Times New Roman", serif';
  c.fillStyle = '#38240a';
  c.fillText('WINTERSTADT', W / 2, H * 0.44);
  b.font = 'bold 78px Georgia, "Times New Roman", serif';
  b.fillStyle = '#252525';
  b.fillText('WINTERSTADT', W / 2, H * 0.44);

  c.font = '600 36px Georgia, "Times New Roman", serif';
  c.fillStyle = '#4a310e';
  c.fillText('·  ANNO  MDCCCXCIV  ·', W / 2, H * 0.72);
  b.font = '600 36px Georgia, "Times New Roman", serif';
  b.fillStyle = '#303030';
  b.fillText('·  ANNO  MDCCCXCIV  ·', W / 2, H * 0.72);

  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [1, 1] }),
    bumpMap: finalizeTex(bump.canvas, { srgb: false, repeat: [1, 1] }),
  };
}

// 4. Snow-dusted Cobblestone Street PBR maps (color + bump + roughness)
export function createCobblestoneTextures() {
  const W = 512, H = 512;
  const rng = createRng(404);
  const fbm = createNoise2D(405);
  const col = makeCanvas(W, H);
  const bump = makeCanvas(W, H);
  const rough = makeCanvas(W, H);

  // Damp icy sheen on exposed cobbles, snow-packed frosty mortar
  col.ctx.fillStyle = '#5a667c';
  col.ctx.fillRect(0, 0, W, H);
  bump.ctx.fillStyle = '#181818';
  bump.ctx.fillRect(0, 0, W, H);
  rough.ctx.fillStyle = '#909090';
  rough.ctx.fillRect(0, 0, W, H);

  const rows = 20;
  const cols = 12;
  const rowH = H / rows;
  const colW = W / cols;

  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * (colW * 0.5);
    for (let k = -1; k <= cols; k++) {
      const cx = k * colW + offset + (rng() - 0.5) * 3;
      const cy = r * rowH + (rng() - 0.5) * 2;
      const sw = colW * (0.76 + rng() * 0.14);
      const sh = rowH * (0.72 + rng() * 0.16);
      const shade = 78 + Math.floor(rng() * 58);
      const warmTint = rng() > 0.6 ? 12 : 0;
      const snowDust = fbm(cx / W * 5, cy / H * 5, 3);
      const snowy = snowDust > 0.54 ? (snowDust - 0.54) * 2.2 : 0;

      const cr = Math.min(242, Math.round(shade + warmTint + snowy * 135));
      const cg = Math.min(246, Math.round(shade + 6 + snowy * 140));
      const cb = Math.min(255, Math.round(shade + 18 + snowy * 150));

      const drawStone = (ctx, fillStyle) => {
        ctx.fillStyle = fillStyle;
        ctx.beginPath();
        ctx.roundRect(cx + 2.5, cy + 2.5, sw - 1, sh - 1, 5);
        ctx.fill();
      };
      drawStone(col.ctx, `rgb(${cr},${cg},${cb})`);
      const bv = Math.round(170 + rng() * 75);
      drawStone(bump.ctx, `rgb(${bv},${bv},${bv})`);
      // Wet glistening cobbles reflect warm lamp light!
      const rv = Math.round(snowy > 0.22 ? 185 : 55 + rng() * 45);
      drawStone(rough.ctx, `rgb(${rv},${rv},${rv})`);
    }
  }

  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [15, 15] }),
    bumpMap: finalizeTex(bump.canvas, { srgb: false, repeat: [15, 15] }),
    roughnessMap: finalizeTex(rough.canvas, { srgb: false, repeat: [15, 15] }),
  };
}

// 5. Scratched Frozen Canal Ice PBR maps (color + roughness + bump)
export function createFrozenIceTextures() {
  const W = 1024, H = 1024;
  const fbm = createNoise2D(505);
  const rng = createRng(506);
  const col = makeCanvas(W, H);
  const rough = makeCanvas(W, H);
  const bump = makeCanvas(W, H);

  const cData = col.ctx.createImageData(W, H);
  const rData = rough.ctx.createImageData(W, H);
  const bData = bump.ctx.createImageData(W, H);

  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const u = x / W, v = y / H;
      const n1 = fbm(u * 5, v * 5, 4);
      const n2 = fbm(u * 16 + 7, v * 16 + 3, 3);
      const frost = Math.max(0, n1 - 0.52) * 1.9;
      const i = (y * W + x) * 4;
      // Deep midnight teal-blue ice with milky frozen clouds underneath
      cData.data[i]     = Math.min(255, Math.round(28 + n1 * 48 + frost * 120));
      cData.data[i + 1] = Math.min(255, Math.round(58 + n1 * 72 + frost * 125));
      cData.data[i + 2] = Math.min(255, Math.round(92 + n1 * 88 + frost * 110));
      cData.data[i + 3] = 255;

      // Mirror-glossy dark ice (low roughness) with frosty patches
      const rv = Math.min(255, Math.round((0.06 + n2 * 0.14 + frost * 0.42) * 255));
      rData.data[i] = rv; rData.data[i + 1] = rv; rData.data[i + 2] = rv; rData.data[i + 3] = 255;

      const bv = Math.min(255, Math.round((0.5 + (n2 - 0.5) * 0.18) * 255));
      bData.data[i] = bv; bData.data[i + 1] = bv; bData.data[i + 2] = bv; bData.data[i + 3] = 255;
    }
  }
  col.ctx.putImageData(cData, 0, 0);
  rough.ctx.putImageData(rData, 0, 0);
  bump.ctx.putImageData(bData, 0, 0);

  // Etched sweeping ice-skate blade arcs across the frozen canal (crisp frosted white-cyan scratches!)
  for (let s = 0; s < 240; s++) {
    const cx = rng() * W;
    const cy = rng() * H;
    const rad = 38 + rng() * 195;
    const a0 = rng() * Math.PI * 2;
    const a1 = a0 + (0.45 + rng() * 1.55) * (rng() > 0.5 ? 1 : -1);
    const alpha = 0.14 + rng() * 0.34;

    col.ctx.strokeStyle = `rgba(225, 244, 255, ${alpha})`;
    col.ctx.lineWidth = 1.0 + rng() * 1.6;
    col.ctx.beginPath();
    col.ctx.arc(cx, cy, rad, Math.min(a0, a1), Math.max(a0, a1));
    col.ctx.stroke();

    rough.ctx.strokeStyle = `rgba(235, 235, 235, ${alpha * 1.5})`;
    rough.ctx.lineWidth = 1.8;
    rough.ctx.beginPath();
    rough.ctx.arc(cx, cy, rad, Math.min(a0, a1), Math.max(a0, a1));
    rough.ctx.stroke();

    bump.ctx.strokeStyle = `rgba(250, 250, 250, ${alpha})`;
    bump.ctx.lineWidth = 1.2;
    bump.ctx.beginPath();
    bump.ctx.arc(cx, cy, rad, Math.min(a0, a1), Math.max(a0, a1));
    bump.ctx.stroke();
  }

  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [3.5, 1.2] }),
    roughnessMap: finalizeTex(rough.canvas, { srgb: false, repeat: [3.5, 1.2] }),
    bumpMap: finalizeTex(bump.canvas, { srgb: false, repeat: [3.5, 1.2] }),
  };
}

// 6. European Building Facade Set (albedo + warm glowing window emissive + bump)
// Generates several richly detailed architectural palettes (brick, warm ochre stucco,
// slate blue canal house, terracotta plaster, cream Viennese limestone)
export function createBuildingFacadeSet() {
  const styles = [
    { name: 'dutchBrick',  wall: '#5a2b25', trim: '#c7b8a3', shutter: '#1d332c', floors: 4, cols: 3, arched: false, shop: true },
    { name: 'ochreStucco', wall: '#8f6942', trim: '#d9ccb8', shutter: '#3b241c', floors: 3, cols: 3, arched: true,  shop: true },
    { name: 'canalBlue',   wall: '#2f4556', trim: '#cfd4d8', shutter: '#4f2222', floors: 4, cols: 3, arched: false, shop: true },
    { name: 'viennaCream', wall: '#9a8c79', trim: '#dcd2c0', shutter: '#2d3b32', floors: 4, cols: 4, arched: true,  shop: true },
    { name: 'terracotta',  wall: '#7b4333', trim: '#d4c3aa', shutter: '#222b38', floors: 3, cols: 3, arched: false, shop: false },
    { name: 'sageTimber',  wall: '#46584b', trim: '#cbbda7', shutter: '#4d2b20', floors: 3, cols: 3, arched: false, shop: true },
  ];

  const rng = createRng(606);
  const fbm = createNoise2D(607);

  return styles.map((st, idx) => {
    const W = 512, H = 512;
    const col = makeCanvas(W, H);
    const emi = makeCanvas(W, H);
    const bmp = makeCanvas(W, H);

    // Wall base + subtle aged masonry / stucco texture
    col.ctx.fillStyle = st.wall;
    col.ctx.fillRect(0, 0, W, H);
    emi.ctx.fillStyle = '#000000';
    emi.ctx.fillRect(0, 0, W, H);
    bmp.ctx.fillStyle = '#808080';
    bmp.ctx.fillRect(0, 0, W, H);

    // Subtle stone / plaster mottled weathering
    for (let y = 0; y < H; y += 8) {
      for (let x = 0; x < W; x += 8) {
        const n = fbm(x / 70 + idx * 5, y / 70, 3);
        const alpha = (n - 0.5) * 0.24;
        col.ctx.fillStyle = alpha > 0 ? `rgba(255,245,230,${alpha})` : `rgba(10,12,20,${-alpha})`;
        col.ctx.fillRect(x, y, 8, 8);
      }
    }

    // Brick courses for brick/canal styles
    if (st.name === 'dutchBrick' || st.name === 'terracotta') {
      col.ctx.strokeStyle = 'rgba(20,10,8,0.22)';
      col.ctx.lineWidth = 1.5;
      bmp.ctx.strokeStyle = 'rgba(40,40,40,0.45)';
      for (let y = 0; y < H; y += 14) {
        col.ctx.beginPath(); col.ctx.moveTo(0, y); col.ctx.lineTo(W, y); col.ctx.stroke();
        bmp.ctx.beginPath(); bmp.ctx.moveTo(0, y); bmp.ctx.lineTo(W, y); bmp.ctx.stroke();
      }
    }

    // Horizontal stone string courses between floors
    const floorH = H / st.floors;
    for (let f = 1; f < st.floors; f++) {
      const y = Math.round(f * floorH);
      col.ctx.fillStyle = st.trim;
      col.ctx.fillRect(0, y - 5, W, 9);
      col.ctx.fillStyle = 'rgba(220,234,250,0.65)'; // snow dusting on ledge!
      col.ctx.fillRect(0, y - 7, W, 3);
      bmp.ctx.fillStyle = '#dedede';
      bmp.ctx.fillRect(0, y - 5, W, 9);
    }

    // Ground floor stone plinth
    col.ctx.fillStyle = '#2d2d34';
    col.ctx.fillRect(0, H - 22, W, 22);

    // Draw windows per floor
    const colW = W / st.cols;
    for (let f = 0; f < st.floors; f++) {
      const isGround = f === st.floors - 1;
      const fy = f * floorH;
      for (let c = 0; c < st.cols; c++) {
        const cx = (c + 0.5) * colW;
        const ww = isGround && st.shop ? colW * 0.68 : colW * 0.44;
        const wh = isGround && st.shop ? floorH * 0.66 : floorH * 0.54;
        const wx = cx - ww / 2;
        const wy = isGround && st.shop ? fy + floorH * 0.2 : fy + floorH * 0.22;

        // 78% of windows warmly lit at night, with varied tungsten warmth & cozy curtains!
        const litRoll = rng();
        const isLit = isGround && st.shop ? litRoll < 0.92 : litRoll < 0.78;
        const warmth = rng(); // 0 = deep candle amber, 1 = bright warm cream-gold

        // Shutters on upper floors
        if (!isGround) {
          const shW = ww * 0.24;
          col.ctx.fillStyle = st.shutter;
          col.ctx.fillRect(wx - shW - 3, wy, shW, wh);
          col.ctx.fillRect(wx + ww + 3, wy, shW, wh);
          bmp.ctx.fillStyle = '#b4b4b4';
          bmp.ctx.fillRect(wx - shW - 3, wy, shW, wh);
          bmp.ctx.fillRect(wx + ww + 3, wy, shW, wh);
        }

        // Stone frame surround & snow-dusted windowsill
        col.ctx.fillStyle = st.trim;
        col.ctx.fillRect(wx - 6, wy - 6, ww + 12, wh + 12);
        col.ctx.fillStyle = '#dde9f8'; // tiny snow drift on window sill!
        col.ctx.fillRect(wx - 8, wy + wh + 3, ww + 16, 6);

        // Recessed window interior
        bmp.ctx.fillStyle = '#222222';
        bmp.ctx.fillRect(wx, wy, ww, wh);

        if (isLit) {
          const g = col.ctx.createLinearGradient(wx, wy, wx, wy + wh);
          const ge = emi.ctx.createLinearGradient(wx, wy, wx, wy + wh);
          if (warmth < 0.35) {
            g.addColorStop(0, '#ffae47');
            g.addColorStop(0.6, '#ff8f28');
            g.addColorStop(1, '#c95c14');
            ge.addColorStop(0, '#ffba59');
            ge.addColorStop(0.65, '#ff8c26');
            ge.addColorStop(1, '#a8470e');
          } else if (warmth < 0.78) {
            g.addColorStop(0, '#ffe19e');
            g.addColorStop(0.55, '#ffc25e');
            g.addColorStop(1, '#e68c2e');
            ge.addColorStop(0, '#ffe29c');
            ge.addColorStop(0.6, '#ffbd52');
            ge.addColorStop(1, '#cf761d');
          } else {
            g.addColorStop(0, '#fff2cb');
            g.addColorStop(0.6, '#ffd884');
            g.addColorStop(1, '#e8a245');
            ge.addColorStop(0, '#fff0c2');
            ge.addColorStop(0.65, '#ffd478');
            ge.addColorStop(1, '#c98229');
          }
          col.ctx.fillStyle = g;
          col.ctx.fillRect(wx, wy, ww, wh);
          emi.ctx.fillStyle = ge;
          emi.ctx.fillRect(wx, wy, ww, wh);

          // Cozy draped interior curtain silhouette on upper corners
          if (!isGround && rng() > 0.35) {
            const drawCurtain = (ctx, fill) => {
              ctx.fillStyle = fill;
              ctx.beginPath();
              ctx.moveTo(wx, wy);
              ctx.lineTo(wx + ww * 0.32, wy);
              ctx.quadraticCurveTo(wx + ww * 0.16, wy + wh * 0.45, wx, wy + wh * 0.72);
              ctx.closePath();
              ctx.fill();
              ctx.beginPath();
              ctx.moveTo(wx + ww, wy);
              ctx.lineTo(wx + ww * 0.68, wy);
              ctx.quadraticCurveTo(wx + ww * 0.84, wy + wh * 0.45, wx + ww, wy + wh * 0.72);
              ctx.closePath();
              ctx.fill();
            };
            drawCurtain(col.ctx, 'rgba(70, 32, 16, 0.45)');
            drawCurtain(emi.ctx, 'rgba(30, 10, 4, 0.55)');
          }
        } else {
          // Dark indigo-reflected unlit glass
          const dg = col.ctx.createLinearGradient(wx, wy, wx, wy + wh);
          dg.addColorStop(0, '#18263b');
          dg.addColorStop(1, '#0c1320');
          col.ctx.fillStyle = dg;
          col.ctx.fillRect(wx, wy, ww, wh);
        }

        // Crisp dark window mullions (cross panes)
        const drawMullions = (ctx, color) => {
          ctx.fillStyle = color;
          ctx.fillRect(wx + ww * 0.5 - 2, wy, 4, wh);
          ctx.fillRect(wx, wy + wh * 0.42 - 2, ww, 4);
          if (isGround && st.shop) {
            ctx.fillRect(wx + ww * 0.25 - 1.5, wy, 3, wh);
            ctx.fillRect(wx + ww * 0.75 - 1.5, wy, 3, wh);
          }
        };
        drawMullions(col.ctx, '#261e1a');
        drawMullions(emi.ctx, '#000000');

        // Arched top trim detail
        if (st.arched && !isGround) {
          col.ctx.strokeStyle = st.trim;
          col.ctx.lineWidth = 6;
          col.ctx.beginPath();
          col.ctx.arc(cx, wy + 4, ww * 0.52, Math.PI, 0);
          col.ctx.stroke();
        }
      }
    }

    return {
      name: st.name,
      map: finalizeTex(col.canvas, { srgb: true }),
      emissiveMap: finalizeTex(emi.canvas, { srgb: true }),
      bumpMap: finalizeTex(bmp.canvas, { srgb: false }),
    };
  });
}

// 7. Gothic Stone Masonry for Clock Tower & Stone Canal Bridges
export function createStoneMasonryTextures() {
  const W = 512, H = 512;
  const rng = createRng(707);
  const col = makeCanvas(W, H);
  const bmp = makeCanvas(W, H);

  col.ctx.fillStyle = '#3b3e47';
  col.ctx.fillRect(0, 0, W, H);
  bmp.ctx.fillStyle = '#303030';
  bmp.ctx.fillRect(0, 0, W, H);

  const rows = 14;
  const rowH = H / rows;
  for (let r = 0; r < rows; r++) {
    let x = -(rng() * 40);
    while (x < W) {
      const bw = 48 + rng() * 58;
      const base = 95 + Math.floor(rng() * 38);
      const warm = Math.floor(rng() * 14);
      col.ctx.fillStyle = `rgb(${base + warm},${base + warm - 3},${base - 4})`;
      col.ctx.fillRect(x + 2, r * rowH + 2, bw - 3, rowH - 3);
      const bv = 155 + Math.floor(rng() * 65);
      bmp.ctx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bmp.ctx.fillRect(x + 2, r * rowH + 2, bw - 3, rowH - 3);
      x += bw;
    }
  }
  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [2, 3] }),
    bumpMap: finalizeTex(bmp.canvas, { srgb: false, repeat: [2, 3] }),
  };
}

// 8. Illuminated Astronomical Clock Face (Roman numerals, gold filigree, glowing milk glass)
export function createClockFaceTextures() {
  const S = 512;
  const col = makeCanvas(S, S);
  const emi = makeCanvas(S, S);
  const cx = S / 2, cy = S / 2, R = S * 0.46;

  const drawFace = (ctx, isEmissive) => {
    ctx.clearRect(0, 0, S, S);
    const g = ctx.createRadialGradient(cx, cy, R * 0.05, cx, cy, R);
    if (isEmissive) {
      g.addColorStop(0, '#fff7d6');
      g.addColorStop(0.65, '#ffd77d');
      g.addColorStop(0.92, '#e39b36');
      g.addColorStop(1, '#542c08');
    } else {
      g.addColorStop(0, '#fff8e0');
      g.addColorStop(0.7, '#f5d996');
      g.addColorStop(0.94, '#c78c3a');
      g.addColorStop(1, '#3d2810');
    }
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.fill();

    // Inner astronomical blue-gold star ring
    ctx.strokeStyle = isEmissive ? '#4a3110' : '#2a2016';
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(cx, cy, R * 0.94, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(cx, cy, R * 0.66, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(cx, cy, R * 0.56, 0, Math.PI * 2); ctx.stroke();

    // Minute ticks
    for (let i = 0; i < 60; i++) {
      const a = (i / 60) * Math.PI * 2 - Math.PI / 2;
      const major = i % 5 === 0;
      const r0 = R * (major ? 0.85 : 0.89);
      const r1 = R * 0.93;
      ctx.strokeStyle = '#24180c';
      ctx.lineWidth = major ? 4 : 2;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
      ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
      ctx.stroke();
    }

    // Center sunburst filigree
    ctx.fillStyle = isEmissive ? '#ffca5c' : '#b8832c';
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a - 0.12) * R * 0.15, cy + Math.sin(a - 0.12) * R * 0.15);
      ctx.lineTo(cx + Math.cos(a) * R * 0.52, cy + Math.sin(a) * R * 0.52);
      ctx.lineTo(cx + Math.cos(a + 0.12) * R * 0.15, cy + Math.sin(a + 0.12) * R * 0.15);
      ctx.closePath();
      ctx.fill();
    }

    // Crisp Roman numerals
    const numerals = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'];
    ctx.fillStyle = '#1b1208';
    ctx.font = 'bold 34px Georgia, serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
      const nr = R * 0.76;
      ctx.save();
      ctx.translate(cx + Math.cos(a) * nr, cy + Math.sin(a) * nr);
      ctx.rotate(a + Math.PI / 2);
      ctx.fillText(numerals[i], 0, 0);
      ctx.restore();
    }
  };

  drawFace(col.ctx, false);
  drawFace(emi.ctx, true);

  return {
    map: finalizeTex(col.canvas, { srgb: true }),
    emissiveMap: finalizeTex(emi.canvas, { srgb: true }),
  };
}

// 9. Snow-covered Slate Roof Tiles
export function createRoofTextures() {
  const W = 512, H = 512;
  const rng = createRng(808);
  const col = makeCanvas(W, H);
  const bmp = makeCanvas(W, H);

  col.ctx.fillStyle = '#242b38';
  col.ctx.fillRect(0, 0, W, H);
  bmp.ctx.fillStyle = '#404040';
  bmp.ctx.fillRect(0, 0, W, H);

  const rows = 18, cols = 16;
  const rh = H / rows, cw = W / cols;
  for (let r = 0; r < rows; r++) {
    const off = (r % 2) * (cw * 0.5);
    // Top of roof has heavy snow blanket, gradually thinning toward eaves with fluffy overhangs
    const snowProb = 1.0 - (r / rows) * 0.45;
    for (let c = -1; c <= cols; c++) {
      const x = c * cw + off;
      const y = r * rh;
      const sh = 42 + Math.floor(rng() * 24);
      col.ctx.fillStyle = `rgb(${sh},${sh + 7},${sh + 18})`;
      col.ctx.fillRect(x + 1, y + 1, cw - 2, rh - 2);

      // Snow sitting on tile edge
      if (rng() < snowProb + 0.35) {
        const sH = rh * (0.55 + rng() * 0.45);
        col.ctx.fillStyle = `rgba(222, 234, 250, ${0.75 + rng() * 0.25})`;
        col.ctx.fillRect(x, y, cw, sH);
      }
      const bv = 140 + Math.floor(rng() * 60);
      bmp.ctx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bmp.ctx.fillRect(x + 1, y + 1, cw - 2, rh - 2);
    }
  }
  return {
    map: finalizeTex(col.canvas, { srgb: true, repeat: [1.5, 1.5] }),
    bumpMap: finalizeTex(bmp.canvas, { srgb: false, repeat: [1.5, 1.5] }),
  };
}

// 10. Antique Pocket Watch Dial (for dark study desk prop!)
export function createPocketWatchDialTexture() {
  const S = 256;
  const { canvas, ctx } = makeCanvas(S, S);
  const cx = S / 2, cy = S / 2, R = S * 0.46;
  const g = ctx.createRadialGradient(cx, cy, 4, cx, cy, R);
  g.addColorStop(0, '#f5ecd4');
  g.addColorStop(0.85, '#e2d2ae');
  g.addColorStop(1, '#a9936a');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.fill();

  ctx.strokeStyle = '#1e1914';
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(cx, cy, R * 0.92, 0, Math.PI * 2); ctx.stroke();

  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
    ctx.strokeStyle = '#1d1712';
    ctx.lineWidth = i % 3 === 0 ? 4 : 2;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * R * 0.72, cy + Math.sin(a) * R * 0.72);
    ctx.lineTo(cx + Math.cos(a) * R * 0.88, cy + Math.sin(a) * R * 0.88);
    ctx.stroke();
  }
  // Hands pointing near 11:55
  ctx.strokeStyle = '#16141a';
  ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx - 8, cy - R * 0.45); ctx.stroke();
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx - R * 0.25, cy - R * 0.65); ctx.stroke();
  ctx.fillStyle = '#a37b2c';
  ctx.beginPath(); ctx.arc(cx, cy, 6, 0, Math.PI * 2); ctx.fill();

  return finalizeTex(canvas, { srgb: true });
}

// 11. Soft glowing circular bokeh / lamp halo sprite
export function createGlowSpriteTexture() {
  const S = 128;
  const { canvas, ctx } = makeCanvas(S, S);
  const cx = S / 2;
  const g = ctx.createRadialGradient(cx, cx, 0, cx, cx, cx);
  g.addColorStop(0.0, 'rgba(255, 255, 255, 1.0)');
  g.addColorStop(0.18, 'rgba(255, 244, 215, 0.85)');
  g.addColorStop(0.45, 'rgba(255, 200, 120, 0.28)');
  g.addColorStop(0.75, 'rgba(255, 165, 70, 0.06)');
  g.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, S, S);
  return finalizeTex(canvas, { srgb: true, anisotropy: 1 });
}

// 12. Soft translucent smoke puff sprite (for chimneys!)
export function createSmokeSpriteTexture() {
  const S = 128;
  const { canvas, ctx } = makeCanvas(S, S);
  const cx = S / 2;
  const g = ctx.createRadialGradient(cx, cx, 4, cx, cx, cx);
  g.addColorStop(0.0, 'rgba(215, 224, 240, 0.42)');
  g.addColorStop(0.45, 'rgba(180, 194, 220, 0.18)');
  g.addColorStop(1.0, 'rgba(140, 155, 185, 0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, S, S);
  return finalizeTex(canvas, { srgb: true, anisotropy: 1 });
}

// 12b. Moonlit Frosted Winter Study Windowpane Texture (for background depth!)
export function createFrostedWindowTexture() {
  const W = 512, H = 640;
  const { canvas, ctx } = makeCanvas(W, H);
  const rng = createRng(909);

  // Deep starry winter night sky gradient outside the study window
  const sky = ctx.createLinearGradient(0, 0, 0, H);
  sky.addColorStop(0.0, '#0a1428');
  sky.addColorStop(0.55, '#162848');
  sky.addColorStop(1.0, '#223a60');
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, W, H);

  // Soft glowing winter moon halo behind frosted glass
  const mg = ctx.createRadialGradient(W * 0.68, H * 0.28, 12, W * 0.68, H * 0.28, 210);
  mg.addColorStop(0.0, 'rgba(220, 238, 255, 0.85)');
  mg.addColorStop(0.16, 'rgba(165, 205, 250, 0.45)');
  mg.addColorStop(0.55, 'rgba(90, 138, 210, 0.14)');
  mg.addColorStop(1.0, 'rgba(20, 40, 80, 0.0)');
  ctx.fillStyle = mg;
  ctx.fillRect(0, 0, W, H);

  // Soft out-of-focus distant horizon & organic winter pine tree boughs outside the frosted glass!
  ctx.save();
  ctx.filter = 'blur(8px)';
  ctx.fillStyle = 'rgba(6, 12, 24, 0.72)';
  // Rolling distant snowy ridge
  ctx.beginPath();
  ctx.moveTo(0, H);
  ctx.quadraticCurveTo(W * 0.25, H - 140, W * 0.55, H - 95);
  ctx.quadraticCurveTo(W * 0.82, H - 65, W, H - 135);
  ctx.lineTo(W, H);
  ctx.closePath();
  ctx.fill();
  // Soft irregular overlapping spruce silhouettes (organic tiers, NOT sharp geometric triangles!)
  for (let i = 0; i < 8; i++) {
    const bx = W * (0.04 + i * 0.135) + (rng() - 0.5) * 28;
    const bh = 120 + rng() * 165;
    for (let t = 0; t < 4; t++) {
      const f = t / 4;
      const w = (48 - f * 26) * (0.85 + rng() * 0.3);
      const y = H - 55 - f * bh * 0.72;
      ctx.beginPath();
      ctx.ellipse(bx, y, w, 28, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  ctx.restore();

  // Soft blurred falling snow dots outside
  for (let i = 0; i < 85; i++) {
    const sx = rng() * W, sy = rng() * H, sr = 1.5 + rng() * 4.0;
    ctx.fillStyle = `rgba(215, 234, 255, ${0.08 + rng() * 0.18})`;
    ctx.beginPath(); ctx.arc(sx, sy, sr, 0, Math.PI * 2); ctx.fill();
  }

  // Delicate frost rim creeping along windowpane edges
  const fg = ctx.createRadialGradient(W * 0.5, H * 0.5, W * 0.22, W * 0.5, H * 0.5, W * 0.78);
  fg.addColorStop(0.0, 'rgba(200, 225, 255, 0.0)');
  fg.addColorStop(0.7, 'rgba(185, 218, 255, 0.10)');
  fg.addColorStop(1.0, 'rgba(215, 236, 255, 0.36)');
  ctx.fillStyle = fg;
  ctx.fillRect(0, 0, W, H);

  return finalizeTex(canvas, { srgb: true });
}

// 12c. Gold-tooled antique leather book cover texture
export function createLeatherBookTexture(baseHex = '#2f1318') {
  const W = 512, H = 512;
  const { canvas, ctx } = makeCanvas(W, H);
  const fbm = createNoise2D(912);
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, W, H);

  for (let y = 0; y < H; y += 6) {
    for (let x = 0; x < W; x += 6) {
      const n = fbm(x / 32, y / 32, 3);
      const a = (n - 0.5) * 0.2;
      ctx.fillStyle = a > 0 ? `rgba(255,230,200,${a})` : `rgba(0,0,0,${-a})`;
      ctx.fillRect(x, y, 6, 6);
    }
  }
  // Gold-leaf embossed corner filigree & double rectangle border
  ctx.strokeStyle = 'rgba(212, 168, 78, 0.72)';
  ctx.lineWidth = 4;
  ctx.strokeRect(26, 26, W - 52, H - 52);
  ctx.lineWidth = 2;
  ctx.strokeRect(40, 40, W - 80, H - 80);
  // Center medallion
  ctx.beginPath();
  ctx.arc(W / 2, H / 2, 54, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(W / 2, H / 2, 42, 0, Math.PI * 2);
  ctx.stroke();
  return finalizeTex(canvas, { srgb: true });
}

// 13. Procedural Night Study HDR-like Environment Map (PMREM)
// Gives glass, brass, walnut, and canal ice genuine warm-lamp + cool-moonlight reflections!
export function createStudyEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color('#050814');

  // Deep midnight room dome
  const roomGeo = new THREE.SphereGeometry(50, 32, 16);
  const roomMat = new THREE.MeshBasicMaterial({ color: '#070b18', side: THREE.BackSide });
  envScene.add(new THREE.Mesh(roomGeo, roomMat));

  // Warm banker's lamp bright reflection panel (left-front-upper)
  const lampGeo = new THREE.CircleGeometry(7.5, 32);
  const lampMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(4.2, 2.5, 1.05) });
  const lampPanel = new THREE.Mesh(lampGeo, lampMat);
  lampPanel.position.set(-24, 14, 16);
  lampPanel.lookAt(0, 0, 0);
  envScene.add(lampPanel);

  // Soft warm amber bounce on lower left desk side
  const bounceMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.4, 0.72, 0.28) });
  const bouncePanel = new THREE.Mesh(new THREE.PlaneGeometry(24, 10), bounceMat);
  bouncePanel.position.set(-14, -8, 12);
  bouncePanel.lookAt(0, 0, 0);
  envScene.add(bouncePanel);

  // Mullioned Moonlit Window Pane on upper right-front (creates iconic window reflections on glass & brass!)
  const winGroup = new THREE.Group();
  const paneMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.45, 2.05, 3.3) });
  for (let ix = -1; ix <= 1; ix += 2) {
    for (let iy = -1; iy <= 1; iy += 2) {
      const pane = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 7.2), paneMat);
      pane.position.set(ix * 3.1, iy * 4.2, 0);
      winGroup.add(pane);
    }
  }
  winGroup.position.set(22, 17, 15);
  winGroup.lookAt(0, 0, 0);
  envScene.add(winGroup);

  // Overhead dim cool night skylight strip
  const skyMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.32, 0.48, 0.9) });
  const skyPanel = new THREE.Mesh(new THREE.PlaneGeometry(28, 14), skyMat);
  skyPanel.position.set(2, 34, -10);
  skyPanel.lookAt(0, 0, 0);
  envScene.add(skyPanel);

  // Warm golden micro-cluster in center-bottom for city glow bounce
  const cityBounce = new THREE.Mesh(
    new THREE.CircleGeometry(9, 24),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.05, 0.45) })
  );
  cityBounce.position.set(0, -18, 0);
  cityBounce.lookAt(0, 0, 0);
  envScene.add(cityBounce);

  const rt = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return rt.texture;
}
