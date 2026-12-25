import * as THREE from 'three';
import {
  createWalnutTextures,
  createLeatherBlotterTexture,
  createBookCoverTexture,
  createPlaqueTexture,
  createWallPanelTexture,
  createWatchFaceTexture,
  createGlowSprite,
  createSnowflakeSprite,
} from './textures.js';

export const GLOBE_RADIUS = 8.0;
export const GLOBE_CENTER_Y = 8.61;
export const CITY_GROUND_Y = 4.65;
export const PEDESTAL_TOP_Y = 3.1;
export const CANAL_WATER_Y = 4.49;

export function canalCenterZ(x) {
  return 1.85 + 0.42 * Math.sin(x * 0.52 + 0.35);
}
export const CANAL_HALF_WIDTH = 0.76;

export function createDeskAndStudy(scene) {
  const deskGroup = new THREE.Group();
  scene.add(deskGroup);

  const walnut = createWalnutTextures();
  const deskMat = new THREE.MeshStandardMaterial({
    map: walnut.map,
    roughnessMap: walnut.roughnessMap,
    bumpMap: walnut.bumpMap,
    bumpScale: 0.045,
    roughness: 0.52,
    metalness: 0.04,
  });

  // Expansive dark walnut desk surface (y = 0)
  const deskGeo = new THREE.BoxGeometry(74, 1.4, 48);
  const desk = new THREE.Mesh(deskGeo, deskMat);
  desk.position.set(0, -0.7, 2);
  desk.receiveShadow = true;
  deskGroup.add(desk);

  // Molded front desk lip
  const lipGeo = new THREE.BoxGeometry(74, 0.55, 0.7);
  const lip = new THREE.Mesh(lipGeo, deskMat);
  lip.position.set(0, -0.32, 26.2);
  deskGroup.add(lip);

  // Dark forest-green leather desk blotter with gold tooling under the globe
  const blotterTex = createLeatherBlotterTexture();
  const blotterMat = new THREE.MeshStandardMaterial({
    map: blotterTex,
    roughness: 0.78,
    metalness: 0.08,
  });
  const blotter = new THREE.Mesh(new THREE.BoxGeometry(27, 0.07, 19.5), blotterMat);
  blotter.position.set(0.3, 0.035, 0.4);
  blotter.receiveShadow = true;
  deskGroup.add(blotter);

  // Study back wall (deep wainscoting far behind desk so moonlight reads)
  const wallTex = createWallPanelTexture();
  const wallMat = new THREE.MeshStandardMaterial({
    map: wallTex,
    roughness: 0.88,
    metalness: 0.05,
    color: 0x263248,
  });
  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(110, 56), wallMat);
  backWall.position.set(0, 24, -22);
  backWall.receiveShadow = true;
  deskGroup.add(backWall);

  // Wainscot chair rail molding
  const railMat = new THREE.MeshStandardMaterial({
    color: 0x231710,
    roughness: 0.65,
    metalness: 0.05,
  });
  const rail = new THREE.Mesh(new THREE.BoxGeometry(110, 0.8, 0.7), railMat);
  rail.position.set(0, 9.5, -21.7);
  deskGroup.add(rail);

  // Tall frosted night windowpane on back-right wall (casts moonlight mood & bokeh reflection)
  const windowGroup = new THREE.Group();
  windowGroup.position.set(17.5, 19, -21.5);
  const winGlowMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      uniform float uTime;
      void main() {
        vec3 bot = vec3(0.03, 0.07, 0.16);
        vec3 top = vec3(0.08, 0.17, 0.34);
        vec3 col = mix(bot, top, vUv.y);
        // Subtle moon glow orb upper-left of pane
        float moon = exp(-length((vUv - vec2(0.32, 0.74)) * vec2(1.4, 1.0)) * 5.2);
        col += vec3(0.34, 0.50, 0.76) * moon * 0.78;
        // Soft frost border
        float edge = min(min(vUv.x, 1.0 - vUv.x), min(vUv.y, 1.0 - vUv.y));
        float frost = smoothstep(0.16, 0.0, edge);
        col = mix(col, vec3(0.24, 0.38, 0.58), frost * 0.32);
        // Mullion crossbars
        float mx = smoothstep(0.015, 0.025, abs(vUv.x - 0.5));
        float my1 = smoothstep(0.012, 0.020, abs(vUv.y - 0.34));
        float my2 = smoothstep(0.012, 0.020, abs(vUv.y - 0.67));
        float frame = mx * my1 * my2;
        col *= mix(0.06, 1.0, frame);
        // Gentle exterior snowfall drift hints
        float flake = 0.0;
        for (float i = 0.0; i < 6.0; i++) {
          vec2 fp = vec2(fract(sin(i * 19.3) * 437.5 + uTime * 0.015 * (0.6 + i * 0.1)), fract(cos(i * 7.1) * 123.4 - uTime * (0.04 + i * 0.008)));
          flake += smoothstep(0.04, 0.0, length((vUv - fp) * vec2(1.0, 1.5))) * 0.25;
        }
        col += vec3(0.45, 0.64, 0.90) * flake * frame;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
    side: THREE.FrontSide,
  });
  const winPane = new THREE.Mesh(new THREE.PlaneGeometry(16, 26), winGlowMat);
  windowGroup.add(winPane);
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x161214, roughness: 0.7 });
  for (const [w, h, x, y] of [
    [17.4, 1.0, 0, 13.2], [17.4, 1.0, 0, -13.2],
    [1.0, 27.4, -8.3, 0], [1.0, 27.4, 8.3, 0],
  ]) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.9), frameMat);
    m.position.set(x, y, 0.25);
    windowGroup.add(m);
  }
  deskGroup.add(windowGroup);

  // Out-of-focus distant warm bookshelf silhouette on back-left
  const shelfMat = new THREE.MeshStandardMaterial({ color: 0x1b120e, roughness: 0.82 });
  const shelfBack = new THREE.Mesh(new THREE.BoxGeometry(18, 22, 1.2), shelfMat);
  shelfBack.position.set(-19, 12, -21.1);
  deskGroup.add(shelfBack);
  const bookColors = [0x4c1d1f, 0x1e352d, 0x222c44, 0x5c3e1e, 0x3a202c, 0x6c4c24];
  for (let row = 0; row < 4; row++) {
    const sy = 4.5 + row * 4.5;
    const plank = new THREE.Mesh(new THREE.BoxGeometry(17.5, 0.45, 2.2), shelfMat);
    plank.position.set(-19, sy, -20.6);
    deskGroup.add(plank);
    let bx = -26.8;
    for (let b = 0; b < 18 && bx < -11.5; b++) {
      const bw = 0.48 + ((b * 17 + row * 7) % 5) * 0.12;
      const bh = 2.6 + ((b * 13 + row * 11) % 6) * 0.18;
      const bm = new THREE.MeshStandardMaterial({
        color: bookColors[(b + row * 2) % bookColors.length],
        roughness: 0.85,
      });
      const bk = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 1.6), bm);
      bk.position.set(bx + bw * 0.5, sy + 0.22 + bh * 0.5, -20.4);
      deskGroup.add(bk);
      bx += bw + 0.08;
    }
  }

  // --- Cold Blue Diagonal Moonlight Shafts slanting from the tall frosted window across desk & globe ---
  const beamMat = new THREE.ShaderMaterial({
    uniforms: { uOpacity: { value: 1.0 } },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mv.xyz;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform float uOpacity;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        float edge = pow(abs(dot(normalize(vNormal), normalize(vViewPos))), 3.4);
        float along = smoothstep(0.0, 0.30, vUv.y) * smoothstep(1.0, 0.25, vUv.y);
        float alpha = edge * along * 0.038 * uOpacity;
        gl_FragColor = vec4(vec3(0.42, 0.66, 1.0), alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const moonShaft = new THREE.Mesh(new THREE.CylinderGeometry(5.5, 11.5, 34, 24, 1, true), beamMat);
  moonShaft.position.set(11.5, 13.5, -10.5);
  moonShaft.rotation.set(0.42, 0.15, 0.52);
  deskGroup.add(moonShaft);

  // --- Vintage Brass & Emerald-Glass Banker's Lamp (left-back) ---
  const lampGroup = new THREE.Group();
  lampGroup.position.set(-14.6, 0, -4.6);
  lampGroup.rotation.y = 0.42;

  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xc8a052,
    roughness: 0.26,
    metalness: 0.9,
  });
  const darkBrassMat = new THREE.MeshStandardMaterial({
    color: 0x7e5f2b,
    roughness: 0.38,
    metalness: 0.85,
  });

  const lBasePts = [
    new THREE.Vector2(0, 0),
    new THREE.Vector2(3.6, 0),
    new THREE.Vector2(3.6, 0.35),
    new THREE.Vector2(3.2, 0.65),
    new THREE.Vector2(2.6, 1.05),
    new THREE.Vector2(1.4, 1.45),
    new THREE.Vector2(0.8, 1.9),
    new THREE.Vector2(0.55, 2.2),
    new THREE.Vector2(0, 2.2),
  ];
  const lBase = new THREE.Mesh(new THREE.LatheGeometry(lBasePts, 36), brassMat);
  lBase.castShadow = true;
  lBase.receiveShadow = true;
  lampGroup.add(lBase);

  const lStem = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.42, 11.2, 24), darkBrassMat);
  lStem.position.set(0, 7.6, 0);
  lStem.castShadow = true;
  lampGroup.add(lStem);

  const lCollar = new THREE.Mesh(new THREE.SphereGeometry(0.62, 20, 14), brassMat);
  lCollar.position.set(0, 13.1, 0);
  lampGroup.add(lCollar);

  // Curved brass fork arms holding emerald glass shade
  for (const sx of [-1, 1]) {
    const armCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 13.1, 0),
      new THREE.Vector3(sx * 1.8, 13.6, 0.8),
      new THREE.Vector3(sx * 3.1, 13.0, 2.0),
    ]);
    const arm = new THREE.Mesh(new THREE.TubeGeometry(armCurve, 18, 0.16, 12, false), brassMat);
    lampGroup.add(arm);
  }

  // Iconic curved emerald glass banker's shade glowing richly from warm bulb inside!
  const shadeGeo = new THREE.CylinderGeometry(2.0, 2.0, 6.2, 32, 1, true, -Math.PI * 0.15, Math.PI * 1.3);
  shadeGeo.rotateZ(Math.PI / 2);
  const emeraldMat = new THREE.ShaderMaterial({
    uniforms: {},
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mv.xyz;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        vec3 N = normalize(vNormal);
        vec3 V = normalize(vViewPos);
        // Classic antique dark emerald banker glass: rich deep jade edges, warm tungsten core bounce
        float body = smoothstep(0.0, 0.65, 1.0 - abs(vUv.x - 0.5) * 2.0);
        vec3 deepJade = vec3(0.008, 0.065, 0.032);
        vec3 litEmerald = vec3(0.028, 0.24, 0.115);
        vec3 warmCore = vec3(0.45, 0.52, 0.14);
        vec3 col = mix(deepJade, litEmerald, 0.35 + 0.65 * body);
        col += warmCore * pow(body, 3.2) * 0.28;
        // Subtle vertical glass rib sheen
        float rib = 0.02 * sin(vUv.x * 62.0);
        vec3 H = normalize(normalize(vec3(-0.3, 0.85, 0.6)) + V);
        float spec = pow(max(dot(H, N), 0.0), 68.0);
        col += vec3(0.55, 0.88, 0.68) * (spec * 0.26 + max(rib, 0.0));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
    side: THREE.DoubleSide,
  });
  const shade = new THREE.Mesh(shadeGeo, emeraldMat);
  shade.position.set(0, 12.6, 2.1);
  shade.rotation.x = 0.55;
  lampGroup.add(shade);

  // Inner bright tungsten bulb cylinder
  const bulbMat = new THREE.MeshBasicMaterial({ color: 0xffdf99 });
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.68, 16, 12), bulbMat);
  bulb.position.set(0, 12.3, 2.0);
  lampGroup.add(bulb);

  // Soft warm glow sprite under shade
  const glowSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: createGlowSprite(),
      color: 0xffcc70,
      transparent: true,
      opacity: 0.72,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  glowSprite.scale.set(9.5, 9.5, 1);
  glowSprite.position.set(0, 11.7, 2.1);
  lampGroup.add(glowSprite);

  // Pull-chain with brass acorn
  const chain = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 3.6, 8), brassMat);
  chain.position.set(1.2, 10.7, 1.3);
  lampGroup.add(chain);
  const acorn = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 10), brassMat);
  acorn.position.set(1.2, 8.85, 1.3);
  lampGroup.add(acorn);

  // Real warm pool light from banker's lamp!
  const lampLight = new THREE.PointLight(0xffb45c, 58, 42, 1.6);
  lampLight.position.set(0.4, 11.2, 2.4);
  lampLight.castShadow = true;
  lampLight.shadow.mapSize.set(1024, 1024);
  lampLight.shadow.bias = -0.0005;
  lampLight.shadow.radius = 3;
  lampGroup.add(lampLight);

  deskGroup.add(lampGroup);

  // --- Stack of Leather-Bound Antique Books (right-back) ---
  const booksGroup = new THREE.Group();
  booksGroup.position.set(14.8, 0, -5.2);

  const makeBook = (w, h, d, title, color, y, rotY) => {
    const g = new THREE.Group();
    const coverMat = new THREE.MeshStandardMaterial({ color, roughness: 0.78, metalness: 0.05 });
    const spineMat = new THREE.MeshStandardMaterial({
      map: createBookCoverTexture(title, color),
      roughness: 0.72,
      metalness: 0.14,
    });
    const pageMat = new THREE.MeshStandardMaterial({ color: 0xd8cdb2, roughness: 0.92 });
    // [right, left, top, bottom, front(spine!), back]
    const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [
      pageMat, coverMat, coverMat, coverMat, spineMat, pageMat,
    ]);
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);
    // Gold corner trim strip
    const band = new THREE.Mesh(new THREE.BoxGeometry(w + 0.06, 0.08, d + 0.06), darkBrassMat);
    band.position.y = h * 0.42;
    g.add(band);
    g.position.y = y + h * 0.5;
    g.rotation.y = rotY;
    return g;
  };
  booksGroup.add(makeBook(9.4, 1.55, 6.4, 'ATLAS BOREALIS', '#4d1e1d', 0, -0.32));
  booksGroup.add(makeBook(8.4, 1.25, 5.6, 'CLOCKWORK TALES', '#1e352f', 1.55, -0.14));
  booksGroup.add(makeBook(7.0, 1.0, 4.9, 'WINTER CHRONICLE', '#232e47', 2.80, -0.45));
  deskGroup.add(booksGroup);

  // --- Brass Fountain Pen on blotter front-left ---
  const penGroup = new THREE.Group();
  penGroup.position.set(-10.2, 0.24, 6.2);
  penGroup.rotation.y = 0.62;
  const barrelMat = new THREE.MeshStandardMaterial({ color: 0x161210, roughness: 0.25, metalness: 0.35 });
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.14, 5.6, 16), barrelMat);
  barrel.rotation.z = Math.PI / 2;
  barrel.castShadow = true;
  penGroup.add(barrel);
  const nib = new THREE.Mesh(new THREE.ConeGeometry(0.14, 0.72, 12), brassMat);
  nib.rotation.z = -Math.PI / 2;
  nib.position.x = 3.1;
  penGroup.add(nib);
  const capRing = new THREE.Mesh(new THREE.CylinderGeometry(0.195, 0.195, 0.35, 16), brassMat);
  capRing.rotation.z = Math.PI / 2;
  capRing.position.x = -0.8;
  penGroup.add(capRing);
  deskGroup.add(penGroup);

  // --- Brass Pocket Watch resting right-front (framed cleanly in desk & outro shots!) ---
  const watchGroup = new THREE.Group();
  watchGroup.position.set(7.4, 0.34, 6.8);
  watchGroup.rotation.y = -0.52;
  const wCase = new THREE.Mesh(new THREE.CylinderGeometry(1.45, 1.45, 0.44, 32), brassMat);
  wCase.castShadow = true;
  wCase.receiveShadow = true;
  watchGroup.add(wCase);
  const wFace = new THREE.Mesh(
    new THREE.CircleGeometry(1.24, 32),
    new THREE.MeshStandardMaterial({
      map: createWatchFaceTexture(),
      roughness: 0.28,
      metalness: 0.06,
    })
  );
  wFace.rotation.x = -Math.PI / 2;
  wFace.position.y = 0.23;
  watchGroup.add(wFace);
  // Watch hands
  const whMat = new THREE.MeshBasicMaterial({ color: 0x1b1510 });
  const hHand = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.02, 0.65), whMat);
  hHand.position.set(-0.18, 0.245, -0.15);
  hHand.rotation.y = 0.52;
  watchGroup.add(hHand);
  const mHand = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.02, 0.92), whMat);
  mHand.position.set(0.12, 0.25, -0.34);
  mHand.rotation.y = -0.34;
  watchGroup.add(mHand);
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.46, 14), brassMat);
  crown.rotation.x = Math.PI / 2;
  crown.position.set(0, 0, -1.62);
  watchGroup.add(crown);
  deskGroup.add(watchGroup);

  // --- Beeswax Candle in Brass Saucer (right side, flickering shader flame!) ---
  const candleGroup = new THREE.Group();
  candleGroup.position.set(13.2, 0, 0.6);

  const saucerPts = [
    new THREE.Vector2(0, 0),
    new THREE.Vector2(2.35, 0),
    new THREE.Vector2(2.75, 0.48),
    new THREE.Vector2(2.55, 0.55),
    new THREE.Vector2(1.9, 0.22),
    new THREE.Vector2(0, 0.22),
  ];
  const saucer = new THREE.Mesh(new THREE.LatheGeometry(saucerPts, 32), brassMat);
  saucer.castShadow = true;
  saucer.receiveShadow = true;
  candleGroup.add(saucer);

  const waxMat = new THREE.ShaderMaterial({
    uniforms: {},
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      void main() {
        vUv = uv;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      void main() {
        float h = vUv.y;
        // Translucent honey-amber subsurface beeswax glow strongest near top flame rim!
        vec3 baseWax = vec3(0.28, 0.22, 0.14);
        vec3 midWax = vec3(0.62, 0.44, 0.24);
        vec3 topGlow = vec3(1.0, 0.68, 0.28);
        vec3 col = mix(baseWax, midWax, smoothstep(0.0, 0.72, h));
        col = mix(col, topGlow, pow(h, 3.0) * 0.92);
        float shade = 0.75 + 0.25 * clamp(dot(normalize(vNormal), normalize(vec3(-0.3, 0.8, 0.5))), 0.0, 1.0);
        gl_FragColor = vec4(col * shade, 1.0);
      }
    `,
  });
  const wax = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.24, 4.1, 24), waxMat);
  wax.position.y = 2.25;
  wax.castShadow = true;
  candleGroup.add(wax);

  // Wax drips
  for (let i = 0; i < 6; i++) {
    const ang = i * 1.05 + 0.3;
    const dh = 0.6 + (i % 3) * 0.48;
    const drip = new THREE.Mesh(new THREE.CapsuleGeometry(0.14, dh, 6, 10), waxMat);
    drip.position.set(Math.cos(ang) * 1.16, 4.05 - dh * 0.45, Math.sin(ang) * 1.16);
    candleGroup.add(drip);
  }

  const wick = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.42, 8), new THREE.MeshBasicMaterial({ color: 0x1a1410 }));
  wick.position.y = 4.46;
  candleGroup.add(wick);

  const flameMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uDraft: { value: 0 } },
    vertexShader: `
      uniform float uTime;
      uniform float uDraft;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec3 p = position;
        float h = clamp((p.y + 0.6) / 1.4, 0.0, 1.0);
        float sway = sin(uTime * 8.5) * 0.10 + sin(uTime * 19.0) * 0.04;
        p.x += (sway + uDraft * 0.52 * sin(uTime * 22.0)) * h * h;
        p.z += cos(uTime * 7.2) * 0.05 * h * h;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      void main() {
        float t = vUv.y;
        vec3 baseCol = vec3(0.28, 0.46, 1.0);
        vec3 midCol = vec3(1.0, 0.88, 0.42);
        vec3 tipCol = vec3(1.0, 0.42, 0.06);
        vec3 col = mix(baseCol, midCol, smoothstep(0.0, 0.28, t));
        col = mix(col, tipCol, smoothstep(0.45, 0.98, t));
        float alpha = smoothstep(0.0, 0.18, t) * smoothstep(1.0, 0.72, t) * 0.95;
        gl_FragColor = vec4(col * 1.9, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const flameGeo = new THREE.SphereGeometry(0.32, 16, 16);
  flameGeo.scale(0.68, 2.25, 0.68);
  const flame = new THREE.Mesh(flameGeo, flameMat);
  flame.position.y = 5.0;
  candleGroup.add(flame);

  const candleGlow = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: createGlowSprite(),
      color: 0xffa840,
      transparent: true,
      opacity: 0.75,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  candleGlow.scale.set(5.2, 5.2, 1);
  candleGlow.position.y = 5.0;
  candleGroup.add(candleGlow);

  const candleLight = new THREE.PointLight(0xff9b38, 24, 24, 1.8);
  candleLight.position.set(0, 5.4, 0);
  candleGroup.add(candleLight);

  deskGroup.add(candleGroup);

  // --- Decorative Evergreens / Pine Sprig on left-front corner of blotter ---
  const sprigGroup = new THREE.Group();
  sprigGroup.position.set(-11.2, 0.18, 2.0);
  const pineMat = new THREE.MeshStandardMaterial({ color: 0x1e4028, roughness: 0.85 });
  const berryMat = new THREE.MeshStandardMaterial({ color: 0x9c1e24, roughness: 0.35 });
  for (let i = 0; i < 16; i++) {
    const t = i / 15;
    const side = i % 2 === 0 ? 1 : -1;
    const needle = new THREE.Mesh(new THREE.ConeGeometry(0.24, 1.35, 6), pineMat);
    needle.position.set(-t * 4.2, 0.14, t * 2.1 + side * 0.48);
    needle.rotation.z = Math.PI / 2 - 0.14;
    needle.rotation.y = side * 0.65 - 0.45;
    sprigGroup.add(needle);
  }
  for (const [bx, bz] of [[-1.3, 0.6], [-1.6, 0.9], [-1.1, 0.95]]) {
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.18, 10, 8), berryMat);
    b.position.set(bx, 0.28, bz);
    sprigGroup.add(b);
  }
  deskGroup.add(sprigGroup);

  // --- Ambient Floating Desk Dust Motes (catching lamp & moonlight!) ---
  const moteCount = 340;
  const motePos = new Float32Array(moteCount * 3);
  const moteSeed = new Float32Array(moteCount);
  for (let i = 0; i < moteCount; i++) {
    motePos[i * 3 + 0] = (Math.random() - 0.5) * 44;
    motePos[i * 3 + 1] = 1.0 + Math.random() * 22;
    motePos[i * 3 + 2] = -14 + Math.random() * 34;
    moteSeed[i] = Math.random() * 100;
  }
  const moteGeo = new THREE.BufferGeometry();
  moteGeo.setAttribute('position', new THREE.BufferAttribute(motePos, 3));
  moteGeo.setAttribute('aSeed', new THREE.BufferAttribute(moteSeed, 1));
  const moteMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uTex: { value: createSnowflakeSprite() },
      uOpacity: { value: 1.0 },
    },
    vertexShader: `
      attribute float aSeed;
      uniform float uTime;
      varying float vAlpha;
      void main() {
        vec3 p = position;
        p.x += sin(uTime * 0.28 + aSeed) * 0.65;
        p.y += sin(uTime * 0.19 + aSeed * 1.7) * 0.5;
        p.z += cos(uTime * 0.23 + aSeed * 0.9) * 0.5;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp(85.0 / -mv.z, 1.5, 9.0);
        vAlpha = (0.14 + 0.18 * sin(uTime * 1.4 + aSeed * 3.1)) * smoothstep(2.0, 9.0, -mv.z);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      uniform float uOpacity;
      varying float vAlpha;
      void main() {
        vec4 t = texture2D(uTex, gl_PointCoord);
        vec3 col = vec3(1.0, 0.87, 0.66);
        gl_FragColor = vec4(col, t.a * vAlpha * uOpacity);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const motes = new THREE.Points(moteGeo, moteMat);
  deskGroup.add(motes);

  return {
    deskGroup,
    lampLight,
    candleLight,
    candleGlow,
    flameMat,
    winGlowMat,
    moteMat,
    moonShaftMat: beamMat,
  };
}

export function createSnowGlobePedestalAndGlass(scene) {
  // Pivot group at center of mass so shake tilts/lifts cleanly as one unit
  const globePivot = new THREE.Group();
  globePivot.position.set(0, 4.6, 0);
  scene.add(globePivot);

  const globeContent = new THREE.Group();
  globeContent.position.set(0, -4.6, 0);
  globePivot.add(globeContent);

  // Dark walnut turned pedestal base (y = 0 to 3.1)
  const walnut = createWalnutTextures();
  const baseWoodMat = new THREE.MeshStandardMaterial({
    map: walnut.map,
    roughnessMap: walnut.roughnessMap,
    bumpMap: walnut.bumpMap,
    bumpScale: 0.03,
    color: 0x623b26,
    roughness: 0.44,
    metalness: 0.05,
  });
  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xd1a956,
    roughness: 0.22,
    metalness: 0.92,
  });

  // Soft dark felt pad under base so it seats solidly on blotter
  const felt = new THREE.Mesh(
    new THREE.CylinderGeometry(6.55, 6.62, 0.14, 64),
    new THREE.MeshStandardMaterial({ color: 0x0b100e, roughness: 0.98 })
  );
  felt.position.y = 0.07;
  felt.receiveShadow = true;
  globeContent.add(felt);

  // Stepped classical ogee turned wood profile
  const woodPts = [
    new THREE.Vector2(0, 0.14),
    new THREE.Vector2(6.65, 0.14),
    new THREE.Vector2(6.65, 0.48),
    new THREE.Vector2(6.48, 0.62),
    new THREE.Vector2(6.22, 0.72),
    new THREE.Vector2(5.98, 1.05),
    new THREE.Vector2(5.86, 1.55),
    new THREE.Vector2(6.08, 1.88),
    new THREE.Vector2(6.14, 2.15),
    new THREE.Vector2(5.92, 2.48),
    new THREE.Vector2(5.78, 2.86),
    new THREE.Vector2(5.78, 3.05),
    new THREE.Vector2(0, 3.05),
  ];
  const pedestal = new THREE.Mesh(new THREE.LatheGeometry(woodPts, 72), baseWoodMat);
  pedestal.castShadow = true;
  pedestal.receiveShadow = true;
  globeContent.add(pedestal);

  // Brushed brass trim rings & top glass-holding collar
  const bottomRing = new THREE.Mesh(new THREE.TorusGeometry(6.46, 0.11, 16, 72), brassMat);
  bottomRing.rotation.x = Math.PI / 2;
  bottomRing.position.y = 0.56;
  globeContent.add(bottomRing);

  const midRing = new THREE.Mesh(new THREE.TorusGeometry(6.11, 0.12, 16, 72), brassMat);
  midRing.rotation.x = Math.PI / 2;
  midRing.position.y = 2.08;
  globeContent.add(midRing);

  const collarPts = [
    new THREE.Vector2(5.65, 2.86),
    new THREE.Vector2(5.96, 2.92),
    new THREE.Vector2(6.02, 3.16),
    new THREE.Vector2(5.84, 3.30),
    new THREE.Vector2(5.60, 3.18),
  ];
  const collar = new THREE.Mesh(new THREE.LatheGeometry(collarPts, 72), brassMat);
  collar.castShadow = true;
  globeContent.add(collar);

  // Curved engraved brass nameplate facing camera (+Z)
  const plaqueGeo = new THREE.CylinderGeometry(6.06, 6.06, 0.92, 36, 1, true, -0.34, 0.68);
  const plaqueMat = new THREE.MeshStandardMaterial({
    map: createPlaqueTexture(),
    roughness: 0.28,
    metalness: 0.85,
  });
  const plaque = new THREE.Mesh(plaqueGeo, plaqueMat);
  plaque.position.y = 1.38;
  globeContent.add(plaque);

  // Inner dark shadow cap sealing bottom hemisphere under city plinth (sits cleanly tucked inside brass collar!)
  const bowlGeo = new THREE.SphereGeometry(
    GLOBE_RADIUS - 0.12,
    64,
    24,
    0,
    Math.PI * 2,
    Math.PI * 0.695,
    Math.PI * 0.305
  );
  const bowlMat = new THREE.MeshStandardMaterial({
    color: 0x9fb5cf,
    roughness: 0.88,
    side: THREE.DoubleSide,
  });
  const innerBowl = new THREE.Mesh(bowlGeo, bowlMat);
  innerBowl.position.y = GLOBE_CENTER_Y;
  globeContent.add(innerBowl);

  // --- Custom Crystal Glass Shell Shader (Outer + Subtle Inner Rim) ---
  const glassUniforms = {
    uTime: { value: 0 },
    uOpacity: { value: 1.0 },
    uInsideMix: { value: 0.0 },
    uRippleStrength: { value: 0.0 },
    uRippleCenter1: { value: new THREE.Vector3(5.8, 12.2, 4.0).normalize() },
    uRippleCenter2: { value: new THREE.Vector3(6.8, 9.8, 4.0).normalize() },
    uLightWarmPos: { value: new THREE.Vector3(-15.0, 12.5, -1.0) },
    uLightCoolPos: { value: new THREE.Vector3(16.0, 19.0, -14.0) },
  };

  const glassVertexShader = `
    varying vec3 vWorldPos;
    varying vec3 vWorldNormal;
    varying vec3 vLocalDir;
    void main() {
      vLocalDir = normalize(position);
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      vWorldNormal = normalize(mat3(modelMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `;

  const glassOuterFrag = `
    uniform float uTime;
    uniform float uOpacity;
    uniform float uInsideMix;
    uniform float uRippleStrength;
    uniform vec3 uRippleCenter1;
    uniform vec3 uRippleCenter2;
    uniform vec3 uLightWarmPos;
    uniform vec3 uLightCoolPos;

    varying vec3 vWorldPos;
    varying vec3 vWorldNormal;
    varying vec3 vLocalDir;

    void main() {
      vec3 N = normalize(vWorldNormal);
      vec3 V = normalize(cameraPosition - vWorldPos);
      float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);

      // Thick optical crystal Fresnel
      float fresnel = pow(1.0 - ndv, 2.8);
      float edgeBand = pow(1.0 - ndv, 5.5);

      // Warm banker lamp reflection on left side
      vec3 L1 = normalize(uLightWarmPos - vWorldPos);
      vec3 H1 = normalize(L1 + V);
      float spec1 = pow(max(dot(N, H1), 0.0), 92.0) * 1.45;
      float soft1 = pow(max(dot(N, H1), 0.0), 14.0) * 0.25;

      // Cool moonlight / tall window reflection on right side
      vec3 L2 = normalize(uLightCoolPos - vWorldPos);
      vec3 H2 = normalize(L2 + V);
      float spec2 = pow(max(dot(N, H2), 0.0), 140.0) * 1.55;

      // Curved windowpane softbox reflection along upper-right front arc
      vec3 R = reflect(-V, N);
      float winU = smoothstep(0.18, 0.24, R.x) * smoothstep(0.68, 0.62, R.x);
      float winV = smoothstep(0.24, 0.30, R.y) * smoothstep(0.82, 0.76, R.y);
      float winBarX = smoothstep(0.015, 0.032, abs(R.x - 0.43));
      float winBarY = smoothstep(0.015, 0.032, abs(R.y - 0.53));
      float windowRefl = winU * winV * winBarX * winBarY * (0.28 + 0.55 * fresnel);

      // Curved emerald glass banker's lamp shade reflection arc on lower-left crystal!
      float lampArc = smoothstep(-0.84, -0.66, R.x) * smoothstep(-0.34, -0.52, R.x)
                    * smoothstep(0.02, 0.16, R.y) * smoothstep(0.46, 0.28, R.y);
      float lampBulbSpot = exp(-length((R.xy - vec2(-0.56, 0.10)) * vec2(2.6, 1.8)) * 7.5);

      // Visible flickering beeswax candle flame teardrop reflection on lower-right crystal!
      float flick = sin(uTime * 9.5) * 0.008 + sin(uTime * 19.0) * 0.004;
      vec2 candleUV = (R.xy - vec2(0.56 + flick, -0.22)) * vec2(3.8, 1.65);
      float candleCore = exp(-length(candleUV) * 8.2);
      float candleHalo = exp(-length(candleUV) * 2.8) * 0.35;

      // Subtle thick-crystal razor-sharp rim meniscus highlight + chromatic dispersion
      float thinRim = pow(1.0 - ndv, 9.5) * 1.45;
      vec3 rimCol = mix(vec3(0.42, 0.72, 1.0), vec3(1.0, 0.82, 0.52), clamp(-N.x * 0.55 + 0.5, 0.0, 1.0));
      vec3 chromaShift = vec3(
        pow(1.0 - ndv, 4.2),
        pow(1.0 - ndv, 4.9),
        pow(1.0 - ndv, 5.8)
      ) * vec3(0.24, 0.34, 0.62);

      // Subtle frosted mist near bottom brass collar
      float collarMist = smoothstep(-0.30, -0.56, vLocalDir.y) * 0.26;

      // Contact energy ripples when hand-shaped force grips the glass!
      float d1 = acos(clamp(dot(vLocalDir, normalize(uRippleCenter1)), -1.0, 1.0));
      float d2 = acos(clamp(dot(vLocalDir, normalize(uRippleCenter2)), -1.0, 1.0));
      float r1 = sin(d1 * 28.0 - uTime * 14.0) * 0.5 + 0.5;
      float r2 = sin(d2 * 24.0 - uTime * 12.0 + 1.1) * 0.5 + 0.5;
      float ripple = (r1 * exp(-d1 * 4.2) + r2 * exp(-d2 * 3.8)) * uRippleStrength;

      // Tiny sparkling dust specks on outer glass catching grazing light
      float sparkHash = fract(sin(dot(floor(vLocalDir * 130.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
      float speck = smoothstep(0.9965, 1.0, sparkHash) * (0.25 + fresnel * 1.4);

      vec3 col = rimCol * (fresnel * 0.62 + edgeBand * 0.72 + thinRim * 0.95)
               + chromaShift
               + vec3(1.0, 0.84, 0.54) * (spec1 + soft1 + lampBulbSpot * 0.62)
               + vec3(0.14, 0.78, 0.42) * lampArc * 0.48
               + vec3(1.0, 0.78, 0.36) * (candleCore * 1.35 + candleHalo * 0.55)
               + vec3(0.72, 0.88, 1.0) * (spec2 + windowRefl * 0.92)
               + vec3(0.62, 0.80, 1.0) * collarMist
               + vec3(0.58, 0.90, 1.0) * ripple * 1.45
               + vec3(1.0, 0.96, 0.88) * speck * 0.65;

      float alpha = clamp(
        0.04 + fresnel * 0.48 + edgeBand * 0.46 + thinRim * 0.65 + spec1 * 0.58 + spec2 * 0.6
        + windowRefl * 0.44 + lampArc * 0.28 + lampBulbSpot * 0.35 + candleCore * 0.55
        + collarMist * 0.40 + ripple * 0.65 + speck * 0.42,
        0.0,
        0.94
      );

      // Fade down cleanly when passing inside
      alpha *= uOpacity * mix(1.0, 0.16, uInsideMix);
      gl_FragColor = vec4(col, alpha);
    }
  `;

  const glassGeo = new THREE.SphereGeometry(GLOBE_RADIUS, 72, 48);
  const glassMat = new THREE.ShaderMaterial({
    uniforms: glassUniforms,
    vertexShader: glassVertexShader,
    fragmentShader: glassOuterFrag,
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
    blending: THREE.AdditiveBlending,
  });
  const glassOuter = new THREE.Mesh(glassGeo, glassMat);
  glassOuter.position.y = GLOBE_CENTER_Y;
  glassOuter.renderOrder = 30;
  globeContent.add(glassOuter);

  // Inner starry midnight winter dome (hides outside desk window seamlessly when flying through the streets!)
  const glassInnerMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: glassUniforms.uTime,
      uInsideMix: glassUniforms.uInsideMix,
      uRippleStrength: glassUniforms.uRippleStrength,
    },
    vertexShader: glassVertexShader,
    fragmentShader: `
      uniform float uTime;
      uniform float uInsideMix;
      uniform float uRippleStrength;
      varying vec3 vWorldPos;
      varying vec3 vWorldNormal;
      varying vec3 vLocalDir;
      float hash3(vec3 p) {
        return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
      }
      void main() {
        float h = clamp(vLocalDir.y, 0.0, 1.0);
        vec3 zenith = vec3(0.008, 0.018, 0.052);
        vec3 midSky = vec3(0.018, 0.038, 0.098);
        vec3 horizon = vec3(0.048, 0.075, 0.145);
        vec3 sky = mix(horizon, midSky, smoothstep(0.0, 0.28, h));
        sky = mix(sky, zenith, smoothstep(0.24, 0.88, h));

        // Subtle warm golden city light bounce along lower horizon rim inside globe
        float warmBounce = exp(-abs(vLocalDir.y + 0.02) * 7.5) * 0.22;
        sky += vec3(1.0, 0.62, 0.26) * warmBounce;

        // Crisp twinkling winter stars overhead inside the snow globe sky!
        vec3 starCell = floor(vLocalDir * 95.0);
        float sh = hash3(starCell);
        if (sh > 0.992 && vLocalDir.y > 0.06) {
          float twinkle = 0.55 + 0.45 * sin(uTime * 3.2 + sh * 400.0);
          float s = smoothstep(0.992, 1.0, sh) * twinkle * smoothstep(0.06, 0.35, vLocalDir.y);
          sky += vec3(0.85, 0.92, 1.0) * s * 1.15;
        }

        // Soft glowing winter moon upper-left
        float moonDist = length(normalize(vLocalDir) - normalize(vec3(-0.38, 0.52, -0.76)));
        float moonDisc = smoothstep(0.055, 0.045, moonDist);
        float moonHalo = exp(-moonDist * 4.5) * 0.22;
        sky += vec3(0.75, 0.88, 1.0) * (moonDisc * 0.95 + moonHalo);

        // Opaque starry sky once fully inside so desk window never breaks the illusion!
        float alpha = smoothstep(0.05, 0.92, uInsideMix) * 0.985 + uRippleStrength * 0.05;
        gl_FragColor = vec4(sky, clamp(alpha, 0.0, 1.0));
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
  });
  const glassInner = new THREE.Mesh(new THREE.SphereGeometry(GLOBE_RADIUS - 0.04, 64, 40), glassInnerMat);
  glassInner.position.y = GLOBE_CENTER_Y;
  glassInner.renderOrder = 2;
  globeContent.add(glassInner);

  // Outer soft halo glow behind the globe (makes the whole globe glow like a jewel on the desk!)
  const globeHaloMat = new THREE.SpriteMaterial({
    map: createGlowSprite(),
    color: 0xffb866,
    transparent: true,
    opacity: 0.36,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const globeHalo = new THREE.Sprite(globeHaloMat);
  globeHalo.scale.set(27, 27, 1);
  globeHalo.position.set(0, GLOBE_CENTER_Y - 0.5, -1.2);
  globeHalo.renderOrder = 0;
  globeContent.add(globeHalo);

  return {
    globePivot,
    globeContent,
    glassUniforms,
    glassOuter,
    glassInner,
    globeHaloMat,
  };
}

// Sculptural Luminous Hand-Shaped Force gripping the globe from upper-right!
export function createHandForce(scene) {
  const handGroup = new THREE.Group();
  handGroup.visible = false;
  scene.add(handGroup);

  const forceUniforms = {
    uTime: { value: 0 },
    uIntensity: { value: 0 },
  };

  const forceMat = new THREE.ShaderMaterial({
    uniforms: forceUniforms,
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldPos;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mv.xyz;
        vNormal = normalize(normalMatrix * normal);
        vWorldPos = (modelMatrix * vec4(position, 1.0)).xyz;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uIntensity;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldPos;
      varying vec2 vUv;

      void main() {
        vec3 N = normalize(vNormal);
        vec3 V = normalize(vViewPos);
        float fresnel = pow(1.0 - abs(dot(N, V)), 2.0);

        // Swirling energy flow lines along fingers/palm
        float w1 = sin(vWorldPos.y * 5.2 - uTime * 7.0 + sin(vWorldPos.x * 3.5) * 1.6);
        float w2 = cos(vWorldPos.z * 6.0 - uTime * 5.5 + vWorldPos.y * 2.2);
        float flow = smoothstep(-0.2, 0.85, w1 * 0.5 + w2 * 0.5);

        vec3 cyan = vec3(0.16, 0.62, 1.0);
        vec3 iceWhite = vec3(0.76, 0.92, 1.0);
        vec3 goldHint = vec3(0.88, 0.72, 0.42);

        vec3 col = mix(cyan, iceWhite, fresnel * 0.65 + flow * 0.25);
        col = mix(col, goldHint, pow(fresnel, 3.5) * 0.28);

        float alpha = (0.14 + fresnel * 0.68 + flow * 0.22) * uIntensity;
        gl_FragColor = vec4(col * 0.92, clamp(alpha, 0.0, 0.88));
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

  // Core translucent hand silhouette (deep sapphire body so fingers read razor-crisp against window & globe!)
  const innerMat = new THREE.ShaderMaterial({
    uniforms: forceUniforms,
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mv.xyz;
        vNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform float uIntensity;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        float rim = pow(1.0 - abs(dot(normalize(vNormal), normalize(vViewPos))), 1.35);
        vec3 col = mix(vec3(0.05, 0.20, 0.48), vec3(0.32, 0.72, 1.0), rim);
        gl_FragColor = vec4(col, (0.28 + rim * 0.30) * uIntensity);
      }
    `,
    transparent: true,
    depthWrite: false,
  });

  // Build anatomical sculpted hand in local space oriented to cradle the RIGHT-UPPER side of the globe
  // Palm sits around (8.6, 1.8, 0.6) relative to globe center, fingers curving smoothly inward/forward
  const handMeshGroup = new THREE.Group();
  handGroup.add(handMeshGroup);

  const addDualMesh = (geo, pos, rot, scale) => {
    const m1 = new THREE.Mesh(geo, innerMat);
    const m2 = new THREE.Mesh(geo, forceMat);
    for (const m of [m1, m2]) {
      if (pos) m.position.set(pos[0], pos[1], pos[2]);
      if (rot) m.rotation.set(rot[0], rot[1], rot[2]);
      if (scale) m.scale.set(scale[0], scale[1], scale[2]);
      m.renderOrder = 35;
      handMeshGroup.add(m);
    }
  };

  // Sculpted cupped palm
  addDualMesh(new THREE.SphereGeometry(1.0, 28, 20), [0, 0, 0], [0.05, 0.12, 0.08], [1.15, 2.35, 2.15]);
  // Wrist / heel of palm tapering out into swirling arm vapor
  const wristCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.55, -0.55, -0.35),
    new THREE.Vector3(2.8, -0.25, -1.35),
    new THREE.Vector3(5.9, 0.75, -2.55),
    new THREE.Vector3(9.6, 2.25, -3.9),
  ]);
  const wristGeo = new THREE.TubeGeometry(wristCurve, 26, 1.25, 16, false);
  // Taper wrist toward tail end
  const wPos = wristGeo.attributes.position;
  const wVec = new THREE.Vector3();
  for (let i = 0; i < wPos.count; i++) {
    wVec.fromBufferAttribute(wPos, i);
    const t = THREE.MathUtils.clamp((wVec.x - 0.5) / 9.2, 0, 1);
    const c = wristCurve.getPoint(t);
    const shrink = 1.0 - t * 0.62;
    wVec.sub(c).multiplyScalar(shrink).add(c);
    wPos.setXYZ(i, wVec.x, wVec.y, wVec.z);
  }
  wristGeo.computeVertexNormals();
  addDualMesh(wristGeo);

  // Build 5 curved articulated fingers wrapping around the glass curvature!
  const addFinger = (pts, radii) => {
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)));
    const segs = 22;
    const radSegs = 12;
    const geo = new THREE.TubeGeometry(curve, segs, 1.0, radSegs, false);
    const pos = geo.attributes.position;
    const v = new THREE.Vector3();
    for (let i = 0; i <= segs; i++) {
      const t = i / segs;
      const center = curve.getPointAt(t);
      const rIdx = t * (radii.length - 1);
      const r0 = Math.floor(rIdx);
      const r1 = Math.min(radii.length - 1, r0 + 1);
      const r = THREE.MathUtils.lerp(radii[r0], radii[r1], rIdx - r0);
      for (let j = 0; j <= radSegs; j++) {
        const idx = i * (radSegs + 1) + j;
        v.fromBufferAttribute(pos, idx).sub(center).multiplyScalar(r).add(center);
        pos.setXYZ(idx, v.x, v.y, v.z);
      }
    }
    geo.computeVertexNormals();
    addDualMesh(geo);

    // Seamless tapered fingertip integrated directly into curve (zero ball-cap seam!)
    const tip = pts[pts.length - 1];
    const tipSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: createGlowSprite(),
        color: 0x8be0ff,
        transparent: true,
        opacity: 0.36,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    tipSprite.position.set(tip[0], tip[1], tip[2]);
    tipSprite.scale.set(1.15, 1.15, 1);
    tipSprite.renderOrder = 36;
    handMeshGroup.add(tipSprite);
  };

  // Tapered graceful articulated fingers curving seamlessly around the glass!
  addFinger(
    [[-0.35, 1.85, 1.35], [-1.35, 3.05, 1.55], [-2.95, 3.88, 1.45], [-4.55, 4.18, 1.15]],
    [0.50, 0.40, 0.30, 0.14]
  );
  addFinger(
    [[-0.45, 2.05, 0.25], [-1.75, 3.35, 0.20], [-3.55, 4.22, 0.05], [-5.25, 4.46, -0.15]],
    [0.54, 0.44, 0.33, 0.15]
  );
  addFinger(
    [[-0.35, 1.85, -0.95], [-1.45, 3.05, -1.08], [-3.05, 3.85, -1.15], [-4.55, 4.05, -1.20]],
    [0.48, 0.39, 0.29, 0.13]
  );
  addFinger(
    [[-0.15, 1.25, -1.92], [-0.95, 2.25, -2.02], [-2.05, 2.85, -2.05], [-3.25, 3.02, -2.02]],
    [0.40, 0.32, 0.24, 0.11]
  );
  // Thumb cupping lower-front right glass curve!
  addFinger(
    [[-0.25, -0.65, 1.85], [-1.35, -0.35, 2.95], [-2.55, 0.35, 3.65], [-3.65, 1.05, 4.05]],
    [0.58, 0.46, 0.34, 0.16]
  );

  // Feathery silky frost-wind ribbons trailing softly backward (never harsh uniform spirals!)
  const ribbonMat = new THREE.ShaderMaterial({
    uniforms: forceUniforms,
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform float uIntensity;
      varying vec2 vUv;
      void main() {
        float trail = smoothstep(0.0, 0.28, vUv.x) * smoothstep(1.0, 0.25, vUv.x);
        float pulse = 0.45 + 0.55 * sin(vUv.x * 12.0 - uTime * 9.0);
        vec3 col = mix(vec3(0.32, 0.78, 1.0), vec3(0.95, 0.88, 0.68), vUv.x * 0.45);
        gl_FragColor = vec4(col * 0.85, trail * pulse * 0.28 * uIntensity);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });

  for (let r = 0; r < 4; r++) {
    const rPts = [];
    for (let i = 0; i <= 24; i++) {
      const s = i / 24;
      const ang = r * 1.55 + s * Math.PI * 1.3;
      rPts.push(
        new THREE.Vector3(
          -0.6 + s * 10.5,
          0.35 + Math.sin(ang) * (1.85 - s * 0.5) + s * 1.5,
          Math.cos(ang) * (2.25 - s * 0.6) - s * 2.4
        )
      );
    }
    const rGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(rPts), 36, 0.045 + r * 0.008, 6, false);
    const rMesh = new THREE.Mesh(rGeo, ribbonMat);
    rMesh.renderOrder = 36;
    handMeshGroup.add(rMesh);
  }

  // Sparkling frost/wind motes bursting off the force hand!
  const fCount = 420;
  const fPos = new Float32Array(fCount * 3);
  const fSeed = new Float32Array(fCount);
  for (let i = 0; i < fCount; i++) {
    fPos[i * 3 + 0] = -4.2 + Math.random() * 12.5;
    fPos[i * 3 + 1] = -1.5 + Math.random() * 6.5;
    fPos[i * 3 + 2] = -3.2 + Math.random() * 7.2;
    fSeed[i] = Math.random() * Math.PI * 2;
  }
  const fGeo = new THREE.BufferGeometry();
  fGeo.setAttribute('position', new THREE.BufferAttribute(fPos, 3));
  fGeo.setAttribute('aSeed', new THREE.BufferAttribute(fSeed, 1));
  const fMoteMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: forceUniforms.uTime,
      uIntensity: forceUniforms.uIntensity,
      uTex: { value: createSnowflakeSprite() },
    },
    vertexShader: `
      attribute float aSeed;
      uniform float uTime;
      varying float vA;
      void main() {
        vec3 p = position;
        p.x += sin(uTime * 3.0 + aSeed) * 0.45;
        p.y += cos(uTime * 2.6 + aSeed * 1.5) * 0.45;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp(120.0 / -mv.z, 2.0, 14.0);
        vA = (0.35 + 0.65 * sin(uTime * 5.0 + aSeed * 2.0));
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      uniform float uIntensity;
      varying float vA;
      void main() {
        vec4 t = texture2D(uTex, gl_PointCoord);
        vec3 col = mix(vec3(0.55, 0.90, 1.0), vec3(1.0, 0.92, 0.72), 0.28);
        gl_FragColor = vec4(col, t.a * vA * uIntensity * 0.85);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const fPoints = new THREE.Points(fGeo, fMoteMat);
  fPoints.renderOrder = 37;
  handMeshGroup.add(fPoints);

  return { handGroup, handMeshGroup, forceUniforms };
}
