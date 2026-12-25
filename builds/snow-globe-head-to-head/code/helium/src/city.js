import * as THREE from 'three';
import {
  GLOBE_RADIUS,
  GLOBE_CENTER_Y,
  CITY_GROUND_Y,
  CANAL_WATER_Y,
  CANAL_HALF_WIDTH,
  canalCenterZ,
} from './world.js';
import {
  createCobblestoneTextures,
  createSnowGroundTextures,
  createIceTextures,
  createFacadeSet,
  createClockFaceTexture,
  createStripedAwningTexture,
  createAshlarStoneTextures,
  createTramSignTexture,
  createShopSignTexture,
  createSnowflakeSprite,
  createGlowSprite,
} from './textures.js';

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

export function buildTramCurve() {
  // Smooth closed European tram loop: front avenue at z = 0.42 (West->East), sweeping behind clock tower
  const pts = [
    new THREE.Vector3(-4.5, CITY_GROUND_Y, 0.25),
    new THREE.Vector3(-3.0, CITY_GROUND_Y, 0.42),
    new THREE.Vector3(-0.8, CITY_GROUND_Y, 0.42),
    new THREE.Vector3(1.6, CITY_GROUND_Y, 0.42),
    new THREE.Vector3(3.4, CITY_GROUND_Y, 0.35),
    new THREE.Vector3(4.65, CITY_GROUND_Y, -0.45),
    new THREE.Vector3(4.85, CITY_GROUND_Y, -1.75),
    new THREE.Vector3(4.15, CITY_GROUND_Y, -3.15),
    new THREE.Vector3(2.4, CITY_GROUND_Y, -3.72),
    new THREE.Vector3(0.0, CITY_GROUND_Y, -3.82),
    new THREE.Vector3(-2.4, CITY_GROUND_Y, -3.70),
    new THREE.Vector3(-4.1, CITY_GROUND_Y, -3.10),
    new THREE.Vector3(-4.82, CITY_GROUND_Y, -1.72),
    new THREE.Vector3(-4.72, CITY_GROUND_Y, -0.48),
  ];
  return new THREE.CatmullRomCurve3(pts, true, 'centripetal', 0.5);
}

function getTerrainHeight(x, z) {
  const r = Math.hypot(x, z);
  // Carve canal depression deeply so polar terrain triangles never poke through stone walls or frozen ice!
  const cz = canalCenterZ(x);
  const dc = Math.abs(z - cz);
  if (dc < CANAL_HALF_WIDTH + 0.32) {
    return CANAL_WATER_Y - 0.62;
  }
  // Flat city core
  let h = CITY_GROUND_Y;
  // Gentle terraced hills near glass rim so outer houses rise like a cozy alpine amphitheater
  if (r > 4.65 && dc > CANAL_HALF_WIDTH + 0.55) {
    const t = THREE.MathUtils.clamp((r - 4.65) / 2.25, 0, 1);
    h += t * t * 0.92 + Math.sin(x * 1.3 + z * 1.1) * t * 0.14;
  }
  // Keep front camera entry valley low so approaching shot sees right down the street!
  if (z > 0.0 && Math.abs(x) < 3.6 && r > 4.5) {
    const valley = Math.exp(-Math.pow(x / 2.8, 2));
    h = THREE.MathUtils.lerp(h, CITY_GROUND_Y + 0.08, valley * 0.85);
  }
  return h;
}

export function createMiniatureCity(globeContent) {
  const rng = mulberry32(1926);
  const cityGroup = new THREE.Group();
  globeContent.add(cityGroup);

  const colliders = []; // { cx, cz, hx, hz, topY, name }
  const registerCollider = (cx, cz, hx, hz, topY, name) => {
    colliders.push({ cx, cz, hx, hz, topY, name });
  };

  const snowTex = createSnowGroundTextures();
  const cobbleTex = createCobblestoneTextures();
  const iceTex = createIceTextures();
  const ashlarTex = createAshlarStoneTextures();
  const tramSignTex = createTramSignTexture();
  const glowSpriteTex = createGlowSprite();
  const flakeSpriteTex = createSnowflakeSprite();

  const snowMat = new THREE.MeshStandardMaterial({
    map: snowTex.map,
    roughnessMap: snowTex.roughnessMap,
    bumpMap: snowTex.bumpMap,
    bumpScale: 0.032,
    color: 0xdde7f7,
    roughness: 0.72,
    metalness: 0.04,
  });

  // Wet glistening winter cobblestones with meltwater puddle clearcoat reflections!
  const cobbleMat = new THREE.MeshPhysicalMaterial({
    map: cobbleTex.map,
    roughnessMap: cobbleTex.roughnessMap,
    bumpMap: cobbleTex.bumpMap,
    bumpScale: 0.055,
    roughness: 0.34,
    metalness: 0.16,
    clearcoat: 0.85,
    clearcoatRoughness: 0.16,
    reflectivity: 0.9,
  });

  const stoneMat = new THREE.MeshStandardMaterial({
    map: ashlarTex.map,
    bumpMap: ashlarTex.bumpMap,
    bumpScale: 0.048,
    color: 0x7a756f,
    roughness: 0.86,
    metalness: 0.05,
  });

  const darkIronMat = new THREE.MeshStandardMaterial({
    color: 0x1c2026,
    roughness: 0.42,
    metalness: 0.78,
  });

  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xd9b15e,
    roughness: 0.28,
    metalness: 0.88,
  });

  const roofSlateColors = [0x263142, 0x3b2a29, 0x2c3b36, 0x342c36, 0x453129];
  const roofMats = roofSlateColors.map(
    (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.78, metalness: 0.08 })
  );

  const facadeSets = [];
  for (let i = 0; i < 6; i++) {
    const f = createFacadeSet(i);
    facadeSets.push(
      new THREE.MeshStandardMaterial({
        map: f.map,
        emissive: new THREE.Color(0xffbe64),
        emissiveMap: f.emissiveMap,
        emissiveIntensity: 0.72,
        bumpMap: f.bumpMap,
        bumpScale: 0.03,
        roughness: 0.78,
        metalness: 0.04,
      })
    );
  }
  const plainAtticMat = new THREE.MeshStandardMaterial({ color: 0x3b3532, roughness: 0.92 });

  const awningRedMat = new THREE.MeshStandardMaterial({
    map: createStripedAwningTexture('#8c2329', '#efe7d6'),
    roughness: 0.82,
  });
  const awningGreenMat = new THREE.MeshStandardMaterial({
    map: createStripedAwningTexture('#1f563e', '#efe7d6'),
    roughness: 0.82,
  });

  // Vintage Hanging Illuminated Shop Signs (`BÄCKEREI`, `CAFÉ`, `BUCH`, `UHREN`, `BLUMEN`, `TEA`)
  const shopLabels = [
    ['BÄCKEREI', '#4b2318'],
    ['CAFÉ', '#1b3530'],
    ['BÜCHER', '#232844'],
    ['UHREN', '#3d2a16'],
    ['BLUMEN', '#382235'],
    ['THEE', '#2c3d22'],
  ];
  const shopSignMats = shopLabels.map(
    ([lbl, bg]) => {
      const tex = createShopSignTexture(lbl, bg);
      return new THREE.MeshStandardMaterial({
        map: tex,
        emissive: 0xffd088,
        emissiveMap: tex,
        emissiveIntensity: 0.55,
        roughness: 0.35,
        side: THREE.DoubleSide,
      });
    }
  );

  // --- 1. Circular Snowy Terrain Base (exact sphere radius at CITY_GROUND_Y) ---
  const discRadius = Math.sqrt(GLOBE_RADIUS * GLOBE_RADIUS - Math.pow(GLOBE_CENTER_Y - CITY_GROUND_Y, 2)) - 0.06;
  const terrainGeo = new THREE.CylinderGeometry(discRadius, discRadius * 0.82, 0.9, 96, 1);
  // Actually build a radial displaced grid disc so the canal carves cleanly!
  terrainGeo.dispose();
  const radialSegs = 96;
  const ringSegs = 40;
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let rIdx = 0; rIdx <= ringSegs; rIdx++) {
    const rad = (rIdx / ringSegs) * discRadius;
    for (let aIdx = 0; aIdx <= radialSegs; aIdx++) {
      const ang = (aIdx / radialSegs) * Math.PI * 2;
      const x = Math.cos(ang) * rad;
      const z = Math.sin(ang) * rad;
      const y = getTerrainHeight(x, z);
      positions.push(x, y, z);
      uvs.push(x * 0.14 + 0.5, z * 0.14 + 0.5);
    }
  }
  const stride = radialSegs + 1;
  for (let rIdx = 0; rIdx < ringSegs; rIdx++) {
    for (let aIdx = 0; aIdx < radialSegs; aIdx++) {
      const a = rIdx * stride + aIdx;
      const b = a + 1;
      const c = a + stride;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }
  const tGeo = new THREE.BufferGeometry();
  tGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  tGeo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  tGeo.setIndex(indices);
  tGeo.computeVertexNormals();
  const terrain = new THREE.Mesh(tGeo, snowMat);
  terrain.receiveShadow = true;
  cityGroup.add(terrain);

  // Subtle snowy embankment skirt closing rim right down into pedestal bowl
  const skirt = new THREE.Mesh(
    new THREE.CylinderGeometry(discRadius, discRadius * 0.72, 2.2, 64, 1, true),
    new THREE.MeshStandardMaterial({ color: 0xb9cce6, roughness: 0.9, side: THREE.DoubleSide })
  );
  skirt.position.y = CITY_GROUND_Y - 1.1;
  cityGroup.add(skirt);

  // --- 2. Cobblestone Main Square & Avenue Pavement ---
  const squareShape = new THREE.Shape();
  squareShape.moveTo(-4.1, -0.85);
  squareShape.quadraticCurveTo(0.0, -0.98, 4.1, -0.82);
  squareShape.lineTo(4.3, 0.72);
  squareShape.lineTo(1.9, 2.45);
  squareShape.lineTo(-2.1, 2.45);
  squareShape.lineTo(-4.3, 0.65);
  squareShape.closePath();
  // Note Shape lies in XY; rotateX(-PI/2) puts Shape.y -> -Z
  const sqGeo = new THREE.ShapeGeometry(squareShape, 24);
  sqGeo.rotateX(-Math.PI / 2);
  const squareMesh = new THREE.Mesh(sqGeo, cobbleMat);
  squareMesh.position.y = CITY_GROUND_Y + 0.015;
  squareMesh.receiveShadow = true;
  cityGroup.add(squareMesh);

  // Stone canal retaining walls & snow-trimmed quay ledges on BOTH banks!
  const canalStoneMat = new THREE.MeshStandardMaterial({
    map: cobbleTex.map,
    bumpMap: cobbleTex.bumpMap,
    bumpScale: 0.05,
    color: 0x454e5d,
    roughness: 0.86,
    metalness: 0.06,
  });
  const buildBankWall = (side) => {
    // Solid ribbon wall panel from water bed (CANAL_WATER_Y - 0.14) cleanly up to quay rim (CITY_GROUND_Y + 0.06)
    const wallPos = [];
    const wallUv = [];
    const wallIdx = [];
    const segs = 56;
    const yBot = CANAL_WATER_Y - 0.35;
    const yTop = CITY_GROUND_Y + 0.05;
    for (let i = 0; i <= segs; i++) {
      const x = -6.15 + (i / segs) * 12.3;
      const z = canalCenterZ(x) + side * (CANAL_HALF_WIDTH + 0.02);
      wallPos.push(x, yBot, z, x, yTop, z);
      wallUv.push(i / segs * 6.0, 0, i / segs * 6.0, 0.45);
      if (i < segs) {
        const k = i * 2;
        if (side < 0) wallIdx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
        else wallIdx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    const wg = new THREE.BufferGeometry();
    wg.setAttribute('position', new THREE.Float32BufferAttribute(wallPos, 3));
    wg.setAttribute('uv', new THREE.Float32BufferAttribute(wallUv, 2));
    wg.setIndex(wallIdx);
    wg.computeVertexNormals();
    const wallMesh = new THREE.Mesh(wg, canalStoneMat);
    wallMesh.receiveShadow = true;
    cityGroup.add(wallMesh);

    // Flat snow-covered quay promenade deck sealing the gap between terrain edge and stone retaining wall!
    const deckPos = [];
    const deckUv = [];
    const deckIdx = [];
    for (let i = 0; i <= segs; i++) {
      const x = -6.2 + (i / segs) * 12.4;
      const cz = canalCenterZ(x);
      const zInner = cz + side * (CANAL_HALF_WIDTH + 0.01);
      const zOuter = cz + side * (CANAL_HALF_WIDTH + 0.72);
      deckPos.push(x, CITY_GROUND_Y + 0.004, zInner, x, CITY_GROUND_Y + 0.004, zOuter);
      deckUv.push(i / segs * 4.0, 0, i / segs * 4.0, 0.4);
      if (i < segs) {
        const k = i * 2;
        deckIdx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    const dg = new THREE.BufferGeometry();
    dg.setAttribute('position', new THREE.Float32BufferAttribute(deckPos, 3));
    dg.setAttribute('uv', new THREE.Float32BufferAttribute(deckUv, 2));
    dg.setIndex(deckIdx);
    dg.computeVertexNormals();
    const deckMat = snowMat.clone();
    deckMat.side = THREE.DoubleSide;
    const deckMesh = new THREE.Mesh(dg, deckMat);
    deckMesh.receiveShadow = true;
    cityGroup.add(deckMesh);

    const pts = [];
    for (let i = 0; i <= 44; i++) {
      const x = -6.15 + (i / 44) * 12.3;
      const cz = canalCenterZ(x);
      pts.push(new THREE.Vector3(x, CITY_GROUND_Y + 0.055, cz + side * (CANAL_HALF_WIDTH + 0.06)));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const lipGeo = new THREE.TubeGeometry(curve, 64, 0.055, 6, false);
    const lip = new THREE.Mesh(lipGeo, snowMat);
    cityGroup.add(lip);

    // Wrought-iron railings along quays (gap at bridge crossings x=-0.35 and x=3.15!)
    for (let i = 0; i < 42; i++) {
      const x = -5.4 + (i / 41) * 10.8;
      if (Math.abs(x - (-0.35)) < 0.44 || Math.abs(x - 3.15) < 0.44) continue;
      if (Math.hypot(x, canalCenterZ(x) + side * CANAL_HALF_WIDTH) > 6.25) continue;
      const z = canalCenterZ(x) + side * (CANAL_HALF_WIDTH + 0.12);
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.02, 0.19, 6), darkIronMat);
      post.position.set(x, CITY_GROUND_Y + 0.10, z);
      cityGroup.add(post);

      if (i % 4 === 0 && Math.abs(x) < 4.8) {
        // Tiny glowing brass bollard cap
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.026, 8, 6), brassMat);
        cap.position.set(x, CITY_GROUND_Y + 0.21, z);
        cityGroup.add(cap);
      }
    }
    // Top iron handrail curve segments skipping bridges + festive evergreen pine garlands & warm fairy lights!
    const garPineMat = new THREE.MeshStandardMaterial({ color: 0x163824, roughness: 0.92 });
    const garlandBulbs = [];
    for (const [x0, x1] of [[-5.4, -0.78], [0.08, 2.72], [3.58, 5.2]]) {
      const rPts = [];
      const gPts = [];
      for (let k = 0; k <= 16; k++) {
        const t = k / 16;
        const x = THREE.MathUtils.lerp(x0, x1, t);
        const cz = canalCenterZ(x) + side * (CANAL_HALF_WIDTH + 0.12);
        rPts.push(new THREE.Vector3(x, CITY_GROUND_Y + 0.18, cz));
        // Gentle festive swag curves between every 4th post!
        const swag = Math.abs(Math.sin(t * Math.PI * 3.0)) * 0.055;
        gPts.push(new THREE.Vector3(x, CITY_GROUND_Y + 0.165 - swag, cz + side * -0.015));
        if (k % 2 === 1 && Math.abs(x) < 4.5) {
          garlandBulbs.push(x, CITY_GROUND_Y + 0.16 - swag, cz + side * -0.025);
        }
      }
      const rail = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(rPts), 16, 0.012, 6, false),
        darkIronMat
      );
      cityGroup.add(rail);
      const garland = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(gPts), 22, 0.026, 6, false),
        garPineMat
      );
      cityGroup.add(garland);
    }
    if (garlandBulbs.length > 0) {
      const gbGeo = new THREE.BufferGeometry();
      gbGeo.setAttribute('position', new THREE.Float32BufferAttribute(garlandBulbs, 3));
      const gbPts = new THREE.Points(
        gbGeo,
        new THREE.PointsMaterial({
          size: 0.095,
          map: glowSpriteTex,
          color: 0xffd27a,
          transparent: true,
          opacity: 0.92,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      gbPts.renderOrder = 22;
      cityGroup.add(gbPts);
    }
  };
  buildBankWall(-1);
  buildBankWall(1);

  // --- 3. Frozen Reflective Canal Ice Plane (correct +Y upward normals & DoubleSide!) ---
  const icePos = [];
  const iceUvs = [];
  const iceIdx = [];
  const iceSegs = 60;
  for (let i = 0; i <= iceSegs; i++) {
    const x = -6.6 + (i / iceSegs) * 13.2;
    const cz = canalCenterZ(x);
    icePos.push(x, CANAL_WATER_Y, cz - CANAL_HALF_WIDTH - 0.14);
    iceUvs.push(i / iceSegs * 4.5, 0);
    icePos.push(x, CANAL_WATER_Y, cz + CANAL_HALF_WIDTH + 0.14);
    iceUvs.push(i / iceSegs * 4.5, 1);
    if (i < iceSegs) {
      const k = i * 2;
      iceIdx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
    }
  }
  const iceGeo = new THREE.BufferGeometry();
  iceGeo.setAttribute('position', new THREE.Float32BufferAttribute(icePos, 3));
  iceGeo.setAttribute('uv', new THREE.Float32BufferAttribute(iceUvs, 2));
  iceGeo.setIndex(iceIdx);
  iceGeo.computeVertexNormals();
  const iceMat = new THREE.MeshPhysicalMaterial({
    map: iceTex.map,
    roughnessMap: iceTex.roughnessMap,
    bumpMap: iceTex.bumpMap,
    bumpScale: 0.025,
    color: 0x3376a8,
    emissive: 0x081e34,
    emissiveIntensity: 0.42,
    roughness: 0.18,
    metalness: 0.36,
    clearcoat: 0.55,
    clearcoatRoughness: 0.22,
    reflectivity: 0.85,
    side: THREE.DoubleSide,
  });
  const iceSurface = new THREE.Mesh(iceGeo, iceMat);
  iceSurface.receiveShadow = true;
  cityGroup.add(iceSurface);

  // Subtle reflected lamp streaks on dark blue canal ice (no glaring foreground white blotch!)
  for (let i = 0; i < 16; i++) {
    const x = -4.2 + i * 0.56;
    const z = canalCenterZ(x) + (i % 2 === 0 ? -0.32 : 0.32);
    const pool = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowSpriteTex,
        color: i % 3 === 0 ? 0x56a8ee : 0xffae42,
        transparent: true,
        opacity: 0.14,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    pool.position.set(x, CANAL_WATER_Y + 0.022, z);
    pool.scale.set(0.48, 0.78, 1);
    cityGroup.add(pool);
  }

  // Helper: Soft warm golden light pool spilling directly onto cobblestones/snow!
  const addWarmGroundSpill = (x, y, z, radius = 0.85, opacity = 0.22, color = 0xffb34e) => {
    const decal = new THREE.Mesh(
      new THREE.PlaneGeometry(radius * 2, radius * 2),
      new THREE.MeshBasicMaterial({
        map: glowSpriteTex,
        color,
        transparent: true,
        opacity,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    decal.rotation.x = -Math.PI / 2;
    decal.position.set(x, y + 0.022, z);
    decal.renderOrder = 4;
    cityGroup.add(decal);
  };

  // --- Helper: Lamp & Glowing Halo ---
  const lampHalos = [];
  const lampMatGlass = new THREE.MeshBasicMaterial({ color: 0xffe4a8 });

  const addStreetLamp = (x, y, z, height = 0.56, addHalo = true, color = 0xffca72) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.028, height, 6), darkIronMat);
    pole.position.y = height * 0.5;
    g.add(pole);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.045, 0.08, 6), darkIronMat);
    base.position.y = 0.04;
    g.add(base);
    const lantern = new THREE.Mesh(
      new THREE.BoxGeometry(0.068, 0.095, 0.068),
      lampMatGlass
    );
    lantern.position.y = height + 0.045;
    g.add(lantern);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(0.065, 0.06, 4), darkIronMat);
    cap.position.y = height + 0.12;
    cap.rotation.y = Math.PI / 4;
    g.add(cap);

    if (addHalo) {
      const sp = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glowSpriteTex,
          color,
          transparent: true,
          opacity: 0.72,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      sp.position.y = height + 0.05;
      sp.scale.set(0.62, 0.62, 1);
      sp.renderOrder = 22;
      g.add(sp);
      lampHalos.push(sp);
      // Real warm golden pool spilling onto snow/wet cobblestones beneath every lamp!
      if (y >= CITY_GROUND_Y - 0.02) {
        addWarmGroundSpill(x, y, z, 0.72, 0.24, color);
      }
    }
    cityGroup.add(g);
    return new THREE.Vector3(x, y + height + 0.05, z);
  };

  // --- 4. Two Solid Arched Stone Humpback Bridges ---
  const buildBridge = (bx) => {
    const cz = canalCenterZ(bx);
    const halfSpan = CANAL_HALF_WIDTH + 0.24; // along Z
    const width = 0.78; // along X
    const bGroup = new THREE.Group();
    bGroup.position.set(bx, CITY_GROUND_Y, cz);

    // Solid stone humpback bridge built with explicit clean masonry deck & side spandrels!
    const bShape = new THREE.Shape();
    bShape.moveTo(-halfSpan, -0.32);
    bShape.lineTo(-halfSpan, 0.06);
    bShape.quadraticCurveTo(0, 0.46, halfSpan, 0.06);
    bShape.lineTo(halfSpan, -0.32);
    bShape.lineTo(halfSpan - 0.14, -0.32);
    bShape.quadraticCurveTo(0, 0.28, -halfSpan + 0.14, -0.32);
    bShape.closePath();

    const bridgeMat = new THREE.MeshStandardMaterial({
      map: ashlarTex.map,
      bumpMap: ashlarTex.bumpMap,
      bumpScale: 0.05,
      color: 0x6f6c68,
      roughness: 0.85,
      metalness: 0.05,
      side: THREE.DoubleSide,
    });
    // Build only solid curved stone spandrel plates above canal water + clean deck slabs (no intersecting underwater lip!)
    const spandrelShape = new THREE.Shape();
    spandrelShape.moveTo(-halfSpan, -0.18);
    spandrelShape.lineTo(-halfSpan, 0.06);
    spandrelShape.quadraticCurveTo(0, 0.44, halfSpan, 0.06);
    spandrelShape.lineTo(halfSpan, -0.18);
    spandrelShape.lineTo(halfSpan - 0.14, -0.18);
    spandrelShape.quadraticCurveTo(0, 0.28, -halfSpan + 0.14, -0.18);
    spandrelShape.closePath();
    const spGeo = new THREE.ShapeGeometry(spandrelShape, 24);
    for (const sx of [-width / 2, width / 2]) {
      const sp = new THREE.Mesh(spGeo, bridgeMat);
      sp.rotation.y = Math.PI / 2;
      sp.position.x = sx;
      sp.castShadow = true;
      sp.receiveShadow = true;
      bGroup.add(sp);
    }

    // Cozy hanging brass lantern suspended beneath the central bridge keystone!
    const kLantern = new THREE.Mesh(
      new THREE.BoxGeometry(0.08, 0.11, 0.08),
      new THREE.MeshBasicMaterial({ color: 0xffd788 })
    );
    kLantern.position.set(0, 0.10, 0);
    bGroup.add(kLantern);
    const kGlow = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowSpriteTex,
        color: 0xffba54,
        transparent: true,
        opacity: 0.42,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    kGlow.position.set(0, 0.10, 0);
    kGlow.scale.set(0.45, 0.45, 1);
    bGroup.add(kGlow);

    // Explicitly add solid stone arch spandrel side plates & deck ribbon so zero gaps exist from under-arch views!
    const deckSegs = 20;
    for (let i = 0; i < deckSegs; i++) {
      const t0 = i / deckSegs;
      const t1 = (i + 1) / deckSegs;
      const tm = (t0 + t1) * 0.5;
      const z0 = THREE.MathUtils.lerp(-halfSpan, halfSpan, t0);
      const z1 = THREE.MathUtils.lerp(-halfSpan, halfSpan, t1);
      const yTop = (tt) => 0.06 + (1 - Math.pow(tt * 2 - 1, 2)) * 0.22;
      const dz = z1 - z0;
      const dy = yTop(t1) - yTop(t0);
      const len = Math.hypot(dz, dy);
      const slab = new THREE.Mesh(new THREE.BoxGeometry(width + 0.04, 0.12, len + 0.02), bridgeMat);
      slab.position.set(0, (yTop(t0) + yTop(t1)) * 0.5 - 0.01, (z0 + z1) * 0.5);
      slab.rotation.x = -Math.atan2(dy, dz);
      bGroup.add(slab);
      const snowTop = new THREE.Mesh(new THREE.BoxGeometry(width - 0.08, 0.035, len + 0.01), snowMat);
      snowTop.position.set(0, (yTop(t0) + yTop(t1)) * 0.5 + 0.06, (z0 + z1) * 0.5);
      snowTop.rotation.x = -Math.atan2(dy, dz);
      bGroup.add(snowTop);
    }

    // Raised keystone blocks along both outer arch rims
    for (const sx of [-width / 2 - 0.015, width / 2 + 0.015]) {
      const kPts = [];
      for (let i = 0; i <= 16; i++) {
        const t = i / 16;
        const zz = THREE.MathUtils.lerp(-halfSpan, halfSpan, t);
        const yy = 0.06 + (1 - Math.pow(t * 2 - 1, 2)) * 0.22;
        kPts.push(new THREE.Vector3(sx, yy, zz));
      }
      const rim = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(kPts), 22, 0.056, 6, false),
        bridgeMat
      );
      bGroup.add(rim);
      const pSnow = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(kPts), 22, 0.042, 6, false),
        snowMat
      );
      pSnow.position.y = 0.145;
      bGroup.add(pSnow);

      // Low parapet wall matching humpback curve
      const parPts = kPts.map((p) => new THREE.Vector3(p.x, p.y + 0.11, p.z));
      const parapet = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(parPts), 22, 0.046, 6, false),
        stoneMat
      );
      bGroup.add(parapet);

      // Lantern posts at both bridge approaches!
      for (const sz of [-halfSpan + 0.12, halfSpan - 0.12]) {
        addStreetLamp(bx + sx * 0.9, CITY_GROUND_Y + 0.04, cz + sz, 0.44, true);
      }
    }

    cityGroup.add(bGroup);
  };
  buildBridge(-0.35);
  buildBridge(3.15);

  // Small snow-dusted wooden rowboat moored on canal bank near x = -2.3
  const boatGroup = new THREE.Group();
  const boatX = -2.35;
  boatGroup.position.set(boatX, CANAL_WATER_Y + 0.05, canalCenterZ(boatX) - CANAL_HALF_WIDTH + 0.25);
  boatGroup.rotation.y = 0.22;
  const boatMat = new THREE.MeshStandardMaterial({ color: 0x4e2d1b, roughness: 0.85 });
  const hull = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.10, 0.19), boatMat);
  boatGroup.add(hull);
  const boatSnow = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.05, 0.14), snowMat);
  boatSnow.position.y = 0.05;
  boatGroup.add(boatSnow);
  cityGroup.add(boatGroup);

  // --- 5. Hero Clock Tower at (0.55, -1.78) ---
  const towerX = 0.55;
  const towerZ = -1.78;
  const towerGroup = new THREE.Group();
  towerGroup.position.set(towerX, CITY_GROUND_Y, towerZ);
  registerCollider(towerX, towerZ, 0.56, 0.56, CITY_GROUND_Y + 4.85, 'ClockTower');

  const towerStoneMat = new THREE.MeshStandardMaterial({
    map: ashlarTex.map,
    bumpMap: ashlarTex.bumpMap,
    bumpScale: 0.06,
    color: 0xa29688,
    roughness: 0.84,
    metalness: 0.04,
  });
  const towerDarkStone = new THREE.MeshStandardMaterial({
    map: ashlarTex.map,
    bumpMap: ashlarTex.bumpMap,
    bumpScale: 0.07,
    color: 0x625a52,
    roughness: 0.88,
  });
  const darkOakMat = new THREE.MeshStandardMaterial({
    color: 0x362015,
    roughness: 0.86,
  });
  const copperMat = new THREE.MeshStandardMaterial({
    color: 0x2c6d63,
    roughness: 0.36,
    metalness: 0.62,
  });
  const warmWinMat = new THREE.MeshStandardMaterial({
    color: 0xffdea0,
    emissive: 0xffa838,
    emissiveIntensity: 0.92,
    roughness: 0.25,
  });

  // Stepped rusticated stone plinth & snowy base steps
  const tStep = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.14, 1.24), towerDarkStone);
  tStep.position.y = 0.07;
  tStep.receiveShadow = true;
  towerGroup.add(tStep);
  const tStepSnow = new THREE.Mesh(new THREE.BoxGeometry(1.28, 0.04, 1.28), snowMat);
  tStepSnow.position.y = 0.14;
  towerGroup.add(tStepSnow);

  const tBase = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.85, 1.08), towerDarkStone);
  tBase.position.y = 0.45;
  tBase.castShadow = true;
  tBase.receiveShadow = true;
  towerGroup.add(tBase);

  // Carved Gothic arched entrance portal (+Z) with voussoir ring, double oak doors, transom & flanking carriage lanterns!
  const pFrame = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.56, 0.14), towerStoneMat);
  pFrame.position.set(0, 0.38, 0.52);
  towerGroup.add(pFrame);
  const pArch = new THREE.Mesh(new THREE.TorusGeometry(0.19, 0.055, 8, 18, Math.PI), towerStoneMat);
  pArch.position.set(0, 0.48, 0.58);
  towerGroup.add(pArch);
  const pDoor = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.44, 0.08), darkOakMat);
  pDoor.position.set(0, 0.31, 0.55);
  towerGroup.add(pDoor);
  const pTransom = new THREE.Mesh(new THREE.CircleGeometry(0.16, 16, 0, Math.PI), warmWinMat);
  pTransom.position.set(0, 0.50, 0.595);
  towerGroup.add(pTransom);
  // Warm light spilling out of the tower portal onto the snowy plaza!
  addWarmGroundSpill(towerX, CITY_GROUND_Y, towerZ + 0.92, 0.88, 0.34, 0xffb856);
  for (const sx of [-0.28, 0.28]) {
    const lBox = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.09, 0.06), warmWinMat);
    lBox.position.set(sx, 0.48, 0.62);
    towerGroup.add(lBox);
    const lSp = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowSpriteTex,
        color: 0xffc668,
        transparent: true,
        opacity: 0.72,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    lSp.position.set(sx, 0.48, 0.64);
    lSp.scale.set(0.34, 0.34, 1);
    towerGroup.add(lSp);
  }

  // Carved Corner Buttresses with chamfered quoins & sloped snow weathering caps!
  for (const sx of [-0.48, 0.48]) {
    for (const sz of [-0.48, 0.48]) {
      const but = new THREE.Mesh(new THREE.BoxGeometry(0.19, 2.15, 0.19), towerDarkStone);
      but.position.set(sx, 1.10, sz);
      but.castShadow = true;
      towerGroup.add(but);
      // Alternating projecting stone quoins up each corner edge!
      for (let q = 0; q < 9; q++) {
        const qBlock = new THREE.Mesh(
          new THREE.BoxGeometry(q % 2 === 0 ? 0.23 : 0.20, 0.10, q % 2 === 0 ? 0.20 : 0.23),
          towerStoneMat
        );
        qBlock.position.set(sx, 0.28 + q * 0.21, sz);
        towerGroup.add(qBlock);
      }
      // Snow cap on top of buttress step-back
      const bCap = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.045, 0.22), snowMat);
      bCap.position.set(sx, 2.19, sz);
      towerGroup.add(bCap);
    }
  }

  // Main carved ashlar shaft + horizontal string-course moldings!
  const tShaft = new THREE.Mesh(new THREE.BoxGeometry(0.88, 1.98, 0.88), towerStoneMat);
  tShaft.position.y = 1.78;
  tShaft.castShadow = true;
  tShaft.receiveShadow = true;
  towerGroup.add(tShaft);

  for (const my of [0.90, 1.32, 1.88]) {
    const molding = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.065, 0.98), towerDarkStone);
    molding.position.y = my;
    towerGroup.add(molding);
    const mSnow = new THREE.Mesh(new THREE.BoxGeometry(1.01, 0.025, 1.01), snowMat);
    mSnow.position.y = my + 0.04;
    towerGroup.add(mSnow);
  }

  // Recessed Gothic lancet windows with 3D stone arches, mullions, tracery crossbars & snowy sills!
  for (let side = 0; side < 4; side++) {
    const wg = new THREE.Group();
    wg.rotation.y = (side * Math.PI) / 2;
    for (const wx of [-0.17, 0.17]) {
      // Dark recessed stone surround frame
      const frame = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.62, 0.06), towerDarkStone);
      frame.position.set(wx, 1.54, 0.44);
      wg.add(frame);
      // Warm leaded glass pane
      const lw = new THREE.Mesh(new THREE.BoxGeometry(0.105, 0.50, 0.045), warmWinMat);
      lw.position.set(wx, 1.52, 0.455);
      wg.add(lw);
      // Pointed stone arch crown hood
      const hood = new THREE.Mesh(new THREE.TorusGeometry(0.065, 0.022, 6, 12, Math.PI), towerStoneMat);
      hood.position.set(wx, 1.76, 0.47);
      wg.add(hood);
      // Central stone vertical mullion & horizontal transom bars!
      const mul = new THREE.Mesh(new THREE.BoxGeometry(0.015, 0.54, 0.025), towerDarkStone);
      mul.position.set(wx, 1.52, 0.48);
      wg.add(mul);
      for (const ty of [1.40, 1.60]) {
        const bar = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.016, 0.025), towerDarkStone);
        bar.position.set(wx, ty, 0.48);
        wg.add(bar);
      }
      // Snow-dusted sill ledge
      const sill = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.036, 0.09), towerStoneMat);
      sill.position.set(wx, 1.24, 0.465);
      wg.add(sill);
      const sillSnow = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.022, 0.075), snowMat);
      sillSnow.position.set(wx, 1.265, 0.475);
      wg.add(sillSnow);
    }
    towerGroup.add(wg);
  }

  // Corbel dentil brackets supporting the upper clock chamber cornice!
  for (let side = 0; side < 4; side++) {
    const cg = new THREE.Group();
    cg.rotation.y = (side * Math.PI) / 2;
    for (let cx = -0.38; cx <= 0.39; cx += 0.15) {
      const dent = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.09, 0.12), towerDarkStone);
      dent.position.set(cx, 1.98, 0.47);
      cg.add(dent);
    }
    towerGroup.add(cg);
  }

  // Upper clock chamber housing
  const tCornice1 = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.12, 1.06), towerDarkStone);
  tCornice1.position.y = 2.06;
  towerGroup.add(tCornice1);
  const tCorniceSnow1 = new THREE.Mesh(new THREE.BoxGeometry(1.09, 0.042, 1.09), snowMat);
  tCorniceSnow1.position.y = 2.13;
  towerGroup.add(tCorniceSnow1);

  const tClockBox = new THREE.Mesh(new THREE.BoxGeometry(0.94, 0.88, 0.94), towerStoneMat);
  tClockBox.position.y = 2.54;
  tClockBox.castShadow = true;
  towerGroup.add(tClockBox);
  // Corner colonnettes flanking clock chamber!
  for (const sx of [-0.46, 0.46]) {
    for (const sz of [-0.46, 0.46]) {
      const col = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.062, 0.88, 10), towerDarkStone);
      col.position.set(sx, 2.54, sz);
      towerGroup.add(col);
    }
  }

  // 4 Illuminated Roman-numeral Clock Faces + 12 Raised Brass Studs + Animated Hands!
  const clockFaceTex = createClockFaceTexture();
  const clockFaceMat = new THREE.MeshStandardMaterial({
    map: clockFaceTex,
    emissive: 0xffc870,
    emissiveMap: clockFaceTex,
    emissiveIntensity: 0.48,
    roughness: 0.35,
  });
  const clockHands = [];
  for (let side = 0; side < 4; side++) {
    const fg = new THREE.Group();
    fg.position.y = 2.54;
    fg.rotation.y = (side * Math.PI) / 2;

    const bezel = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.030, 12, 32), brassMat);
    bezel.position.z = 0.478;
    fg.add(bezel);
    for (let st = 0; st < 12; st++) {
      const a = (st / 12) * Math.PI * 2;
      const boss = new THREE.Mesh(new THREE.SphereGeometry(0.015, 6, 6), brassMat);
      boss.position.set(Math.cos(a) * 0.32, Math.sin(a) * 0.32, 0.506);
      fg.add(boss);
    }

    const dial = new THREE.Mesh(new THREE.CircleGeometry(0.31, 32), clockFaceMat);
    dial.position.z = 0.474;
    fg.add(dial);

    // Hour + minute hand pivots
    const hPivot = new THREE.Group();
    hPivot.position.z = 0.486;
    const hHand = new THREE.Mesh(new THREE.BoxGeometry(0.028, 0.16, 0.014), darkIronMat);
    hHand.position.y = 0.068;
    hPivot.add(hHand);
    fg.add(hPivot);

    const mPivot = new THREE.Group();
    mPivot.position.z = 0.492;
    const mHand = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.24, 0.014), darkIronMat);
    mHand.position.y = 0.10;
    mPivot.add(mHand);
    fg.add(mPivot);

    clockHands.push({ hPivot, mPivot });
    towerGroup.add(fg);
  }

  // Corbeled observation balcony with REAL turned stone balustrade posts & corner pinnacles!
  const tBalcony = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.12, 1.18), towerDarkStone);
  tBalcony.position.y = 3.00;
  towerGroup.add(tBalcony);
  for (let side = 0; side < 4; side++) {
    const bg = new THREE.Group();
    bg.rotation.y = (side * Math.PI) / 2;
    for (let px = -0.52; px <= 0.53; px += 0.13) {
      const bal = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.022, 0.16, 6), towerStoneMat);
      bal.position.set(px, 3.14, 0.54);
      bg.add(bal);
    }
    const topRail = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.032, 0.055), towerDarkStone);
    topRail.position.set(0, 3.22, 0.54);
    bg.add(topRail);
    // Corner gothic pinnacle spirelet!
    const pinBase = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.22, 0.11), towerStoneMat);
    pinBase.position.set(0.54, 3.17, 0.54);
    bg.add(pinBase);
    const pinTip = new THREE.Mesh(new THREE.ConeGeometry(0.075, 0.24, 4), copperMat);
    pinTip.position.set(0.54, 3.39, 0.54);
    pinTip.rotation.y = Math.PI / 4;
    bg.add(pinTip);
    towerGroup.add(bg);
  }

  // Steep verdigris-copper Gothic spire with standing-seam bronze ribs & snow patches!
  const spireBase = new THREE.Mesh(new THREE.ConeGeometry(0.68, 1.42, 4), copperMat);
  spireBase.position.y = 3.74;
  spireBase.rotation.y = Math.PI / 4;
  spireBase.castShadow = true;
  towerGroup.add(spireBase);

  for (let rib = 0; rib < 4; rib++) {
    const ang = rib * (Math.PI / 2) + Math.PI / 4;
    const rPts = [
      new THREE.Vector3(Math.cos(ang) * 0.48, 3.04, Math.sin(ang) * 0.48),
      new THREE.Vector3(0, 4.46, 0),
    ];
    const seam = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(rPts), 8, 0.018, 6, false), brassMat);
    towerGroup.add(seam);
  }

  const spireSnow = new THREE.Mesh(new THREE.ConeGeometry(0.69, 0.54, 4), snowMat);
  spireSnow.position.y = 3.30;
  spireSnow.rotation.y = Math.PI / 4;
  towerGroup.add(spireSnow);

  // 4 ornate stone-and-copper lucarne dormers on the spire
  for (let side = 0; side < 4; side++) {
    const dg = new THREE.Group();
    dg.rotation.y = (side * Math.PI) / 2;
    const dm = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.26, 0.20), towerStoneMat);
    dm.position.set(0, 3.28, 0.36);
    dg.add(dm);
    const dw = new THREE.Mesh(new THREE.PlaneGeometry(0.10, 0.14), warmWinMat);
    dw.position.set(0, 3.27, 0.465);
    dg.add(dw);
    const dc = new THREE.Mesh(new THREE.ConeGeometry(0.15, 0.26, 4), copperMat);
    dc.position.set(0, 3.53, 0.36);
    dc.rotation.y = Math.PI / 4;
    dg.add(dc);
    const df = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.012, 0.12, 6), brassMat);
    df.position.set(0, 3.70, 0.36);
    dg.add(df);
    towerGroup.add(dg);
  }

  // Ornate brass finial + glowing beacon lantern at very peak!
  const finial = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.032, 0.44, 8), brassMat);
  finial.position.y = 4.62;
  towerGroup.add(finial);
  const fOrb = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 10), brassMat);
  fOrb.position.y = 4.60;
  towerGroup.add(fOrb);
  const spireGlow = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowSpriteTex,
      color: 0xffd380,
      transparent: true,
      opacity: 0.9,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  spireGlow.position.y = 4.72;
  spireGlow.scale.set(0.75, 0.75, 1);
  towerGroup.add(spireGlow);

  // Warm key PointLight inside square illuminating clock tower & facades gently without blowing out highlights!
  const towerLight = new THREE.PointLight(0xffad4a, 4.2, 7.2, 1.9);
  towerLight.position.set(0, 2.25, 1.15);
  towerGroup.add(towerLight);

  cityGroup.add(towerGroup);

  // --- 6. Helper: Snow-Laden Tiered Pine Tree ---
  const pineGreenMat = new THREE.MeshStandardMaterial({ color: 0x1c3c2a, roughness: 0.9 });
  const trunkMat = new THREE.MeshStandardMaterial({ color: 0x3b2618, roughness: 0.92 });
  const buildPineTree = (x, y, z, scale = 1.0, isHero = false) => {
    const tg = new THREE.Group();
    tg.position.set(x, y, z);
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.04 * scale, 0.065 * scale, 0.28 * scale, 7),
      trunkMat
    );
    trunk.position.y = 0.14 * scale;
    tg.add(trunk);

    const tiers = isHero ? 6 : 4;
    for (let t = 0; t < tiers; t++) {
      const f = t / (tiers - 1);
      const rad = THREE.MathUtils.lerp(0.38, 0.10, f) * scale;
      const th = THREE.MathUtils.lerp(0.42, 0.26, f) * scale;
      const ty = (0.28 + t * (isHero ? 0.24 : 0.20)) * scale;
      const foliage = new THREE.Mesh(new THREE.ConeGeometry(rad, th, isHero ? 12 : 8), pineGreenMat);
      foliage.position.y = ty + th * 0.35;
      foliage.castShadow = true;
      foliage.receiveShadow = true;
      tg.add(foliage);

      // Snow blanket resting on upper half of cone boughs
      const cap = new THREE.Mesh(new THREE.ConeGeometry(rad * 0.92, th * 0.48, isHero ? 12 : 8), snowMat);
      cap.position.y = ty + th * 0.56;
      tg.add(cap);
    }
    cityGroup.add(tg);
    return tg;
  };

  // Hero Decorated Square Christmas Tree!
  const treeX = -1.15;
  const treeZ = -0.62;
  const heroTree = buildPineTree(treeX, CITY_GROUND_Y, treeZ, 1.48, true);
  registerCollider(treeX, treeZ, 0.55, 0.55, CITY_GROUND_Y + 2.8, 'ChristmasTree');

  // 140 twinkling golden fairy lights on the hero tree!
  const treeLightsPos = [];
  const treeLightsColors = [];
  const lightPalette = [0xffde88, 0xffaa44, 0xfff3cc, 0xff6b52];
  const colTmp = new THREE.Color();
  for (let i = 0; i < 140; i++) {
    const f = i / 140;
    const h = 0.42 + f * 1.92;
    const rMax = THREE.MathUtils.lerp(0.56, 0.08, f);
    const ang = i * 2.3999 + rng() * 0.2;
    treeLightsPos.push(Math.cos(ang) * rMax, h, Math.sin(ang) * rMax);
    colTmp.setHex(lightPalette[i % lightPalette.length]);
    treeLightsColors.push(colTmp.r, colTmp.g, colTmp.b);
  }
  const tlGeo = new THREE.BufferGeometry();
  tlGeo.setAttribute('position', new THREE.Float32BufferAttribute(treeLightsPos, 3));
  tlGeo.setAttribute('color', new THREE.Float32BufferAttribute(treeLightsColors, 3));
  const tlMat = new THREE.PointsMaterial({
    size: 0.14,
    map: glowSpriteTex,
    vertexColors: true,
    transparent: true,
    opacity: 0.95,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const treeFairyPoints = new THREE.Points(tlGeo, tlMat);
  treeFairyPoints.renderOrder = 22;
  heroTree.add(treeFairyPoints);

  // Star topper glowing bright gold!
  const starTop = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowSpriteTex,
      color: 0xffe99d,
      transparent: true,
      opacity: 1.0,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  starTop.position.set(0, 2.58, 0);
  starTop.scale.set(0.62, 0.62, 1);
  heroTree.add(starTop);

  // Cozy warm pool light radiating around tree & square!
  const squareLight = new THREE.PointLight(0xffa842, 5.2, 7.2, 1.9);
  squareLight.position.set(treeX, CITY_GROUND_Y + 0.95, treeZ + 0.65);
  cityGroup.add(squareLight);
  // Warm golden bounce light spilling across snow & cobbles under the Christmas tree!
  addWarmGroundSpill(treeX, CITY_GROUND_Y, treeZ, 1.15, 0.34, 0xffb850);

  // --- 7. Cozy Christmas Market Stalls around Square ---
  const stallDefs = [
    [-2.35, -0.35, 0.25, awningRedMat],
    [-2.15, -1.35, 0.95, awningGreenMat],
    [-0.25, -1.18, -0.15, awningRedMat],
    [1.82, -0.45, -0.42, awningGreenMat],
  ];
  const timberMat = new THREE.MeshStandardMaterial({ color: 0x4b2f1d, roughness: 0.88 });
  for (const [sx, sz, rot, aMat] of stallDefs) {
    const sg = new THREE.Group();
    sg.position.set(sx, CITY_GROUND_Y, sz);
    sg.rotation.y = rot;
    const counter = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.16, 0.26), timberMat);
    counter.position.y = 0.08;
    sg.add(counter);
    for (const px of [-0.21, 0.21]) {
      for (const pz of [-0.11, 0.11]) {
        const p = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.34, 0.03), timberMat);
        p.position.set(px, 0.17, pz);
        sg.add(p);
      }
    }
    const roof = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.06, 0.36), aMat);
    roof.position.y = 0.36;
    roof.rotation.x = 0.14;
    sg.add(roof);
    const bulb = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowSpriteTex,
        color: 0xffd27a,
        transparent: true,
        opacity: 0.8,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    bulb.position.set(0, 0.26, 0.02);
    bulb.scale.set(0.42, 0.42, 1);
    sg.add(bulb);
    cityGroup.add(sg);
    registerCollider(sx, sz, 0.32, 0.26, CITY_GROUND_Y + 0.48, 'MarketStall');
  }

  // --- 8. Streetlamps & Catenary Festoon String Lights ---
  const sqLampPositions = [
    [-2.8, 0.06], [-1.7, 0.08], [-0.45, 0.08], [0.85, 0.08], [2.15, 0.08], [3.35, -0.02],
    [-3.15, 0.88], [-1.65, 0.86], [0.35, 0.86], [1.95, 0.86], [3.95, 0.82],
    [-0.1, -1.35], [1.32, -1.35], [-1.85, -1.85], [2.45, -1.65],
    [-4.1, 0.05], [-3.85, 0.92],
  ];
  const lampHeads = [];
  for (const [lx, lz] of sqLampPositions) {
    if (Math.hypot(lx, lz) < 6.0) {
      lampHeads.push(addStreetLamp(lx, getTerrainHeight(lx, lz), lz, 0.54, true));
    }
  }

  // Festoon light cords crisscrossing the lit square & avenue!
  const festoonPairs = [
    [[-2.8, 0.06], [-1.7, 0.08]],
    [[-1.7, 0.08], [-0.45, 0.08]],
    [[-0.45, 0.08], [0.85, 0.08]],
    [[0.85, 0.08], [2.15, 0.08]],
    [[-1.7, 0.08], [-0.1, -1.35]],
    [[0.85, 0.08], [1.32, -1.35]],
    [[-0.1, -1.35], [1.32, -1.35]],
  ];
  const festoonPts = [];
  for (const [p0, p1] of festoonPairs) {
    const v0 = new THREE.Vector3(p0[0], CITY_GROUND_Y + 0.58, p0[1]);
    const v1 = new THREE.Vector3(p1[0], CITY_GROUND_Y + 0.58, p1[1]);
    const mid = v0.clone().lerp(v1, 0.5);
    mid.y -= 0.14;
    const curve = new THREE.QuadraticBezierCurve3(v0, mid, v1);
    const wire = new THREE.Mesh(new THREE.TubeGeometry(curve, 12, 0.008, 4, false), darkIronMat);
    cityGroup.add(wire);
    for (let k = 1; k < 8; k++) {
      const pt = curve.getPoint(k / 8);
      festoonPts.push(pt.x, pt.y - 0.025, pt.z);
    }
  }
  const fGeo = new THREE.BufferGeometry();
  fGeo.setAttribute('position', new THREE.Float32BufferAttribute(festoonPts, 3));
  const festoonPoints = new THREE.Points(
    fGeo,
    new THREE.PointsMaterial({
      size: 0.16,
      map: glowSpriteTex,
      color: 0xffd785,
      transparent: true,
      opacity: 0.95,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  festoonPoints.renderOrder = 22;
  cityGroup.add(festoonPoints);

  // --- 9. Curved Steel Tram Loop + Overhead Catenary + 2 Vintage Tramcars ---
  const tramCurve = buildTramCurve();
  const railMat = new THREE.MeshStandardMaterial({ color: 0xaab4c2, roughness: 0.32, metalness: 0.88 });
  const buildOffsetRail = (offset) => {
    const pts = [];
    const samples = 140;
    for (let i = 0; i < samples; i++) {
      const u = i / samples;
      const p = tramCurve.getPointAt(u);
      const t = tramCurve.getTangentAt(u);
      const n = new THREE.Vector3(-t.z, 0, t.x).normalize();
      pts.push(new THREE.Vector3(p.x + n.x * offset, CITY_GROUND_Y + 0.028, p.z + n.z * offset));
    }
    const rCurve = new THREE.CatmullRomCurve3(pts, true);
    const rail = new THREE.Mesh(new THREE.TubeGeometry(rCurve, 180, 0.015, 5, true), railMat);
    cityGroup.add(rail);
  };
  buildOffsetRail(-0.088);
  buildOffsetRail(0.088);

  // Overhead electric wire + delicate poles
  const catPts = [];
  for (let i = 0; i < 120; i++) {
    const p = tramCurve.getPointAt(i / 120);
    catPts.push(new THREE.Vector3(p.x, CITY_GROUND_Y + 0.68, p.z));
  }
  const catWire = new THREE.Mesh(
    new THREE.TubeGeometry(new THREE.CatmullRomCurve3(catPts, true), 120, 0.006, 4, true),
    darkIronMat
  );
  cityGroup.add(catWire);

  // Build Detailed 1920s Vintage European Tramcar
  const buildTram = (routeColor = 0x8e1f27) => {
    const tg = new THREE.Group();
    const bodyRed = new THREE.MeshStandardMaterial({ color: routeColor, roughness: 0.38, metalness: 0.18 });
    const creamMat = new THREE.MeshStandardMaterial({ color: 0xebdcb8, roughness: 0.45 });
    const tramWinMat = new THREE.MeshStandardMaterial({
      color: 0xffe4a0,
      emissive: 0xffaa38,
      emissiveIntensity: 0.95,
      roughness: 0.25,
    });
    const greenRoof = new THREE.MeshStandardMaterial({ color: 0x243b34, roughness: 0.72 });

    // Undercarriage / wheel bogies
    const chassis = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.09, 1.24), darkIronMat);
    chassis.position.y = 0.08;
    tg.add(chassis);
    for (const wz of [-0.42, 0.42]) {
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.34, 12), railMat);
      wheel.rotation.z = Math.PI / 2;
      wheel.position.set(0, 0.06, wz);
      tg.add(wheel);
    }

    // Lower burgundy wooden skirt
    const lower = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.18, 1.28), bodyRed);
    lower.position.y = 0.20;
    lower.castShadow = true;
    tg.add(lower);

    // Cream brass belt trim
    const belt = new THREE.Mesh(new THREE.BoxGeometry(0.365, 0.032, 1.30), brassMat);
    belt.position.y = 0.29;
    tg.add(belt);

    // Glowing passenger window cabin!
    const winCore = new THREE.Mesh(new THREE.BoxGeometry(0.33, 0.16, 1.18), tramWinMat);
    winCore.position.y = 0.375;
    tg.add(winCore);

    // Window mullions / corner pillars for authentic framed vintage panes
    for (let z = -0.58; z <= 0.59; z += 0.232) {
      for (const sx of [-0.168, 0.168]) {
        const pil = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.175, 0.026), creamMat);
        pil.position.set(sx, 0.375, z);
        tg.add(pil);
      }
    }
    // Slight silhouette passengers inside glowing cabin
    const passMat = new THREE.MeshBasicMaterial({ color: 0x2c1b12 });
    for (const pz of [-0.34, -0.05, 0.22]) {
      const ps = new THREE.Mesh(new THREE.SphereGeometry(0.032, 6, 6), passMat);
      ps.position.set((pz > 0 ? 0.05 : -0.05), 0.36, pz);
      tg.add(ps);
    }

    // Clerestory roof + thick snow blanket!
    const roof = new THREE.Mesh(new THREE.BoxGeometry(0.37, 0.06, 1.34), greenRoof);
    roof.position.y = 0.485;
    roof.castShadow = true;
    tg.add(roof);
    const clere = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.055, 0.92), tramWinMat);
    clere.position.y = 0.535;
    tg.add(clere);
    const roofSnow = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.04, 1.24), snowMat);
    roofSnow.position.y = 0.568;
    tg.add(roofSnow);

    // Diamond Brass Pantograph reaching up to catenary wire!
    const p1 = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.19, 6), brassMat);
    p1.position.set(0, 0.61, -0.06);
    p1.rotation.x = 0.5;
    tg.add(p1);
    const p2 = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.19, 6), brassMat);
    p2.position.set(0, 0.61, 0.06);
    p2.rotation.x = -0.5;
    tg.add(p2);
    const bow = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.012, 0.02), brassMat);
    bow.position.set(0, 0.68, 0);
    tg.add(bow);

    // Bright front brass headlight + translucent volumetric beam cone slicing falling snow!
    const hl = new THREE.Mesh(new THREE.SphereGeometry(0.046, 12, 10), new THREE.MeshBasicMaterial({ color: 0xfff5d4 }));
    hl.position.set(0, 0.22, 0.655);
    tg.add(hl);
    const hlGlow = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowSpriteTex,
        color: 0xffeba8,
        transparent: true,
        opacity: 0.95,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    hlGlow.position.set(0, 0.22, 0.69);
    hlGlow.scale.set(0.62, 0.62, 1);
    tg.add(hlGlow);

    const beamGeo = new THREE.ConeGeometry(0.46, 1.85, 18, 1, true);
    beamGeo.rotateX(-Math.PI / 2);
    beamGeo.translate(0, 0, 0.92);
    const beamMat = new THREE.ShaderMaterial({
      vertexShader: `
        varying vec2 vUv;
        void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
      `,
      fragmentShader: `
        varying vec2 vUv;
        void main() {
          float fade = pow(vUv.y, 1.8) * 0.28;
          gl_FragColor = vec4(vec3(1.0, 0.88, 0.62), fade);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    });
    const beam = new THREE.Mesh(beamGeo, beamMat);
    beam.position.set(0, 0.22, 0.65);
    beam.renderOrder = 23;
    tg.add(beam);

    // Ruby-red rear taillights
    for (const sx of [-0.11, 0.11]) {
      const tl = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glowSpriteTex,
          color: 0xff3b30,
          transparent: true,
          opacity: 0.85,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      tl.position.set(sx, 0.22, -0.68);
      tl.scale.set(0.24, 0.24, 1);
      tg.add(tl);
    }

    // Golden route destination signboards front & back (`7 · MARKTPLATZ`) + brass handrails!
    const signMat = new THREE.MeshBasicMaterial({ map: tramSignTex });
    for (const sz of [-0.645, 0.645]) {
      const sign = new THREE.Mesh(new THREE.PlaneGeometry(0.28, 0.068), signMat);
      sign.position.set(0, 0.47, sz);
      if (sz < 0) sign.rotation.y = Math.PI;
      tg.add(sign);
      // Brass bumper bar
      const bump = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.025, 0.035), brassMat);
      bump.position.set(0, 0.11, sz);
      tg.add(bump);
    }

    // Real moving warm PointLight riding ahead of the tram!
    const headPoint = new THREE.PointLight(0xffcb72, 2.8, 3.6, 1.9);
    headPoint.position.set(0, 0.30, 0.98);
    tg.add(headPoint);

    cityGroup.add(tg);
    return tg;
  };

  const tram1 = buildTram(0x8e1f27); // burgundy classic
  const tram2 = buildTram(0x214a42); // heritage forest green

  // --- 10. Multi-Part European Townhouses (~96 buildings carefully packed!) ---
  const chimneys = [];
  const buildHouse = (x, z, w, d, h, rotY, styleIdx, hasAwning = false, hasChimney = false) => {
    const groundY = getTerrainHeight(x, z);
    const hg = new THREE.Group();
    hg.position.set(x, groundY, z);
    hg.rotation.y = rotY;

    const fMat = facadeSets[styleIdx % facadeSets.length];
    const rMat = roofMats[styleIdx % roofMats.length];

    const body = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      [fMat, fMat, plainAtticMat, plainAtticMat, fMat, fMat]
    );
    body.position.y = h * 0.5;
    body.castShadow = true;
    body.receiveShadow = true;
    hg.add(body);

    // Solid pitched gable roof (DoubleSide + clean CCW winding so triangle gables never cull hollow!)
    const roofH = 0.24 + (styleIdx % 3) * 0.12 + rng() * 0.14;
    const gableShape = new THREE.Shape();
    gableShape.moveTo(-d * 0.56, 0);
    gableShape.lineTo(d * 0.56, 0);
    gableShape.lineTo(0, roofH);
    gableShape.closePath();
    const gableGeo = new THREE.ExtrudeGeometry(gableShape, { depth: w + 0.06, bevelEnabled: false });
    gableGeo.rotateY(Math.PI / 2);
    gableGeo.translate(-(w + 0.06) * 0.5, 0, 0);
    const roofMatDS = rMat.clone();
    roofMatDS.side = THREE.DoubleSide;
    const roof = new THREE.Mesh(gableGeo, roofMatDS);
    roof.position.y = h - 0.01;
    roof.castShadow = true;
    hg.add(roof);

    // Solid watertight gable end triangles matching facade tone (zero hollow roof ends!)
    const wallTriGeo = new THREE.BufferGeometry();
    const hw = w * 0.502;
    const hd = d * 0.505;
    wallTriGeo.setAttribute(
      'position',
      new THREE.Float32BufferAttribute([
        -hw, h - 0.01, -hd,  -hw, h - 0.01, hd,  -hw, h + roofH, 0,
         hw, h - 0.01,  hd,   hw, h - 0.01, -hd,  hw, h + roofH, 0,
      ], 3)
    );
    wallTriGeo.computeVertexNormals();
    const gableWallMat = new THREE.MeshStandardMaterial({
      color: rMat.color.clone().lerp(new THREE.Color(0x9a8878), 0.35),
      roughness: 0.86,
      side: THREE.DoubleSide,
    });
    hg.add(new THREE.Mesh(wallTriGeo, gableWallMat));

    // Thick white sculpted snow blanket cap resting over both roof slopes!
    const slopeLen = Math.hypot(d * 0.56, roofH);
    const slopeAng = Math.atan2(roofH, d * 0.56);
    for (const side of [-1, 1]) {
      const cap = new THREE.Mesh(new THREE.BoxGeometry(w + 0.07, 0.055, slopeLen * 1.03), snowMat);
      cap.position.set(0, h + roofH * 0.5 + 0.025, side * d * 0.28);
      cap.rotation.x = side * slopeAng;
      hg.add(cap);
    }

    // Little glowing dormer window sticking out of roof
    if (w > 0.55 && rng() > 0.38) {
      const dorm = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.16, 0.18), rMat);
      dorm.position.set((rng() - 0.5) * (w * 0.35), h + roofH * 0.38, d * 0.25);
      hg.add(dorm);
      const dw = new THREE.Mesh(new THREE.PlaneGeometry(0.10, 0.10), warmWinMat);
      dw.position.set(dorm.position.x, dorm.position.y, d * 0.25 + 0.095);
      hg.add(dw);
    }

    // Striped shopfront awning + 3D projecting bay window/frames/balconies on hero houses!
    if (hasAwning) {
      const aw = new THREE.Mesh(
        new THREE.BoxGeometry(w * 0.78, 0.035, 0.24),
        rng() > 0.45 ? awningRedMat : awningGreenMat
      );
      aw.position.set(0, 0.27, d * 0.5 + 0.10);
      aw.rotation.x = 0.26;
      hg.add(aw);

      // Warm golden light spilling onto the wet cobbles/snow right outside each shopfront!
      const spillLocal = new THREE.Vector3(0, 0, d * 0.5 + 0.46).applyAxisAngle(new THREE.Vector3(0, 1, 0), rotY);
      addWarmGroundSpill(x + spillLocal.x, groundY, z + spillLocal.z, 0.52, 0.26, 0xffb858);

      // 3D protruding stone window sills, snowy ledges, lintels & timber shutters on front facade (+Z)!
      const shutterMat = new THREE.MeshStandardMaterial({
        color: styleIdx % 2 === 0 ? 0x1e382b : 0x3b221a,
        roughness: 0.85,
      });
      const trimMat = new THREE.MeshStandardMaterial({ color: 0xc8bca8, roughness: 0.82 });
      const floors = 3;
      const winCols = [-w * 0.28, 0, w * 0.28];
      for (let fl = 1; fl <= floors; fl++) {
        const fy = fl * (h / 4) + 0.04;
        if (fy > h - 0.10) continue;
        for (const wx of winCols) {
          const sill = new THREE.Mesh(new THREE.BoxGeometry(0.145, 0.025, 0.065), trimMat);
          sill.position.set(wx, fy - 0.075, d * 0.5 + 0.025);
          hg.add(sill);
          const sillSnow = new THREE.Mesh(new THREE.BoxGeometry(0.135, 0.016, 0.048), snowMat);
          sillSnow.position.set(wx, fy - 0.056, d * 0.5 + 0.032);
          hg.add(sillSnow);
          const lintel = new THREE.Mesh(new THREE.BoxGeometry(0.155, 0.028, 0.05), trimMat);
          lintel.position.set(wx, fy + 0.095, d * 0.5 + 0.02);
          hg.add(lintel);
          // Flank shutters on outer windows
          if (Math.abs(wx) > 0.05) {
            for (const ss of [-1, 1]) {
              const sh = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.15, 0.022), shutterMat);
              sh.position.set(wx + ss * 0.078, fy + 0.01, d * 0.5 + 0.012);
              hg.add(sh);
            }
          }
        }
        // Ornate wrought-iron balcony on floor 2 center!
        if (fl === 2) {
          const balSlab = new THREE.Mesh(new THREE.BoxGeometry(w * 0.42, 0.03, 0.13), trimMat);
          balSlab.position.set(0, fy - 0.085, d * 0.5 + 0.065);
          hg.add(balSlab);
          const balRail = new THREE.Mesh(new THREE.BoxGeometry(w * 0.42, 0.018, 0.018), darkIronMat);
          balRail.position.set(0, fy + 0.01, d * 0.5 + 0.12);
          hg.add(balRail);
          for (let rx = -w * 0.18; rx <= w * 0.19; rx += 0.065) {
            const post = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.09, 5), darkIronMat);
            post.position.set(rx, fy - 0.035, d * 0.5 + 0.12);
            hg.add(post);
          }
          const bSnow = new THREE.Mesh(new THREE.BoxGeometry(w * 0.40, 0.016, 0.09), snowMat);
          bSnow.position.set(0, fy - 0.062, d * 0.5 + 0.065);
          hg.add(bSnow);
        }
      }
      // Subtle molded cornice beam beneath eaves!
      const eavesBeam = new THREE.Mesh(new THREE.BoxGeometry(w + 0.08, 0.04, 0.08), trimMat);
      eavesBeam.position.set(0, h - 0.02, d * 0.5 + 0.03);
      hg.add(eavesBeam);

      // Protruding wrought-iron bracket & hanging vintage illuminated shop sign!
      const sBracket = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.016, 0.22), darkIronMat);
      sBracket.position.set(w * 0.28, 0.42, d * 0.5 + 0.11);
      hg.add(sBracket);
      const signBoard = new THREE.Mesh(
        new THREE.BoxGeometry(0.018, 0.085, 0.20),
        shopSignMats[styleIdx % shopSignMats.length]
      );
      signBoard.position.set(w * 0.28, 0.37, d * 0.5 + 0.16);
      hg.add(signBoard);
    }

    // Brick chimney + terracotta chimney pot + record world position for curling smoke!
    if (hasChimney) {
      const ch = new THREE.Mesh(
        new THREE.BoxGeometry(0.115, 0.36, 0.115),
        new THREE.MeshStandardMaterial({ color: 0x5d332c, roughness: 0.9 })
      );
      const cx = (rng() - 0.5) * (w * 0.45);
      ch.position.set(cx, h + roofH * 0.78, -d * 0.12);
      hg.add(ch);
      const cap = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.04, 0.15), snowMat);
      cap.position.set(cx, h + roofH * 0.78 + 0.18, -d * 0.12);
      hg.add(cap);
      const pot = new THREE.Mesh(
        new THREE.CylinderGeometry(0.032, 0.038, 0.11, 8),
        new THREE.MeshStandardMaterial({ color: 0x8f4c38, roughness: 0.85 })
      );
      pot.position.set(cx, h + roofH * 0.78 + 0.23, -d * 0.12);
      hg.add(pot);

      const worldTop = new THREE.Vector3(cx, h + roofH * 0.78 + 0.29, -d * 0.12);
      worldTop.applyAxisAngle(new THREE.Vector3(0, 1, 0), rotY);
      worldTop.add(new THREE.Vector3(x, groundY, z));
      chimneys.push(worldTop);
    }

    cityGroup.add(hg);
    registerCollider(x, z, Math.max(w, d) * 0.54, Math.max(w, d) * 0.54, groundY + h + roofH + 0.1, 'House');
  };

  // Helper to check if candidate building clears canal, tram rails, square core, and bridges!
  const isClearSpot = (x, z, pad = 0.45) => {
    const r = Math.hypot(x, z);
    if (r > 5.85) return false;
    // Clear canal + quays
    if (Math.abs(z - canalCenterZ(x)) < CANAL_HALF_WIDTH + 0.38 + pad * 0.5) return false;
    // Clear town square & clock tower & tree
    if (x > -3.1 && x < 2.95 && z > -2.55 && z < 0.78) return false;
    // Clear west/east main camera entry corridor along avenue z ~ 0.45
    if (z > -0.22 && z < 1.05 && Math.abs(x) < 4.9) return false;
    // Clear tram loop centerline!
    for (let i = 0; i < 64; i++) {
      const tp = tramCurve.getPointAt(i / 64);
      if (Math.hypot(x - tp.x, z - tp.z) < 0.48 + pad * 0.45) return false;
    }
    // Check south bridge approaches
    if (Math.abs(x - (-0.35)) < 0.75 && z > 0.8 && z < 3.6) return false;
    if (Math.abs(x - 3.15) < 0.75 && z > 0.8 && z < 3.6) return false;
    // Check existing colliders
    for (const c of colliders) {
      if (Math.hypot(x - c.cx, z - c.cz) < c.hx + pad * 0.65) return false;
    }
    return true;
  };

  // Hero North Square Back Row (facing square +Z, iconic alpine gables behind Clock Tower!)
  const northRow = [
    [-2.5, -2.55, 0.82, 0.68, 1.38, 0.08, 0],
    [-1.62, -2.68, 0.76, 0.66, 1.62, 0.04, 1],
    [-0.78, -2.75, 0.82, 0.70, 1.48, 0.0, 2],
    [1.62, -2.72, 0.86, 0.70, 1.56, -0.06, 3],
    [2.54, -2.58, 0.78, 0.68, 1.34, -0.14, 4],
  ];
  for (const [x, z, w, d, h, rot, st] of northRow) {
    buildHouse(x, z, w, d, h, rot, st, true, true);
  }

  // Hero West & East Avenue framing rows (facing south onto tram avenue z=0.42!)
  const westRow = [
    [-3.75, -0.62, 0.74, 0.62, 1.35, 0.05, 5],
    [-3.55, -1.62, 0.76, 0.65, 1.48, 0.25, 1],
    [-3.28, -2.35, 0.72, 0.60, 1.24, 0.42, 3],
  ];
  for (const [x, z, w, d, h, rot, st] of westRow) {
    buildHouse(x, z, w, d, h, rot, st, true, true);
  }
  const eastRow = [
    [3.52, -0.58, 0.74, 0.60, 1.36, -0.12, 0],
    [3.42, -1.55, 0.76, 0.64, 1.52, -0.22, 4],
    [3.22, -2.35, 0.72, 0.60, 1.30, -0.35, 2],
  ];
  for (const [x, z, w, d, h, rot, st] of eastRow) {
    buildHouse(x, z, w, d, h, rot, st, true, true);
  }

  // South-of-canal picturesque waterfront row facing the canal ice & skaters!
  // (Keep x in [-3.1, -1.8] clear as a scenic west canal dive vista for our continuous camera shot!)
  const southBank = [
    [-4.15, 3.22, 0.74, 0.60, 1.12, Math.PI - 0.22, 1],
    [-1.45, 3.68, 0.76, 0.64, 1.18, Math.PI + 0.05, 2],
    [0.75, 3.92, 0.82, 0.68, 1.26, Math.PI + 0.08, 0],
    [1.72, 3.85, 0.78, 0.66, 1.40, Math.PI - 0.05, 5],
    [4.15, 3.28, 0.74, 0.62, 1.16, Math.PI - 0.25, 4],
  ];
  for (const [x, z, w, d, h, rot, st] of southBank) {
    if (Math.hypot(x, z) < 5.7) {
      buildHouse(x, z, w, d, h, rot, st, true, rng() > 0.45);
    }
  }

  // Fill outer amphitheater hillside rings densely with charming townhouses!
  for (let attempt = 0; attempt < 520; attempt++) {
    const ang = rng() * Math.PI * 2;
    const rad = 2.6 + Math.pow(rng(), 0.75) * 3.15;
    const x = Math.cos(ang) * rad;
    const z = Math.sin(ang) * rad;
    // Keep front-south & west dive entry vista open so camera glides cleanly into the avenue over the canal!
    if (z > 2.8 && x > -3.5 && x < 2.2) continue;
    const w = 0.52 + rng() * 0.34;
    const d = 0.46 + rng() * 0.28;
    const h = 0.72 + rng() * 0.82;
    if (isClearSpot(x, z, Math.max(w, d))) {
      // Face toward city center!
      const rot = Math.atan2(-x, -z) + (rng() - 0.5) * 0.35;
      buildHouse(x, z, w, d, h, rot, Math.floor(rng() * 6), false, rng() > 0.78 && chimneys.length < 22);
    }
  }

  // --- 11. 68+ Snow-Laden Pine/Spruce Trees lining rim hills & canal parks ---
  let placedTrees = 0;
  for (let i = 0; i < 240 && placedTrees < 68; i++) {
    const ang = rng() * Math.PI * 2;
    const rad = 2.3 + rng() * 4.1;
    const x = Math.cos(ang) * rad;
    const z = Math.sin(ang) * rad;
    if (Math.hypot(x, z) > 6.45) continue;
    if (Math.abs(z - canalCenterZ(x)) < CANAL_HALF_WIDTH + 0.34) continue;
    if (x > -2.8 && x < 2.8 && z > -2.1 && z < 0.8) continue;
    // Avoid tram tracks
    let nearTram = false;
    for (let k = 0; k < 48; k++) {
      const tp = tramCurve.getPointAt(k / 48);
      if (Math.hypot(x - tp.x, z - tp.z) < 0.36) {
        nearTram = true;
        break;
      }
    }
    if (nearTram) continue;
    let blocked = false;
    for (const c of colliders) {
      if (Math.hypot(x - c.cx, z - c.cz) < c.hx + 0.22) {
        blocked = true;
        break;
      }
    }
    if (blocked) continue;
    buildPineTree(x, getTerrainHeight(x, z), z, 0.52 + rng() * 0.58, false);
    placedTrees++;
  }

  // --- 12. Soft Warm-Lit Curling Chimney Smoke Shader ---
  const smokeMat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uTex: { value: flakeSpriteTex },
    },
    vertexShader: `
      attribute float aPhase;
      attribute float aSize;
      uniform float uTime;
      varying float vAlpha;
      varying float vLife;
      void main() {
        float life = fract(uTime * 0.14 + aPhase);
        vLife = life;
        vec3 p = position;
        p.y += life * 1.45;
        p.x += sin(life * 5.2 + aPhase * 20.0) * 0.16 + life * 0.36;
        p.z += cos(life * 4.4 + aPhase * 13.0) * 0.12;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp((aSize * (0.65 + life * 2.15) * 340.0) / -mv.z, 2.0, 56.0);
        vAlpha = sin(life * 3.14159) * 0.30;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      varying float vAlpha;
      varying float vLife;
      void main() {
        vec4 t = texture2D(uTex, gl_PointCoord);
        vec3 warmBase = vec3(0.95, 0.78, 0.56);
        vec3 coolTop = vec3(0.62, 0.72, 0.88);
        vec3 col = mix(warmBase, coolTop, smoothstep(0.0, 0.55, vLife));
        gl_FragColor = vec4(col, t.a * vAlpha);
      }
    `,
    transparent: true,
    depthWrite: false,
  });
  const smokePos = [];
  const smokePhase = [];
  const smokeSize = [];
  for (const ch of chimneys) {
    for (let k = 0; k < 10; k++) {
      smokePos.push(ch.x, ch.y, ch.z);
      smokePhase.push(rng());
      smokeSize.push(0.28 + rng() * 0.22);
    }
  }
  const smGeo = new THREE.BufferGeometry();
  smGeo.setAttribute('position', new THREE.Float32BufferAttribute(smokePos, 3));
  smGeo.setAttribute('aPhase', new THREE.Float32BufferAttribute(smokePhase, 1));
  smGeo.setAttribute('aSize', new THREE.Float32BufferAttribute(smokeSize, 1));
  const smokePoints = new THREE.Points(smGeo, smokeMat);
  smokePoints.renderOrder = 20;
  cityGroup.add(smokePoints);

  // --- 13. Tiny Animated People (~54 pedestrians + 14 ice skaters!) ---
  const coatColors = [0x9c282b, 0x24486e, 0x3b593c, 0x7c4f28, 0x56324c, 0x2e3642, 0xb87f2c];
  const scarfColors = [0xe83b3b, 0xf2c14e, 0xf0ebe1, 0x57b8e8, 0x67b878];
  const skinMat = new THREE.MeshStandardMaterial({ color: 0xebd0b8, roughness: 0.7 });

  const buildPerson = (coatHex, scarfHex, hasLantern = false) => {
    const pg = new THREE.Group();
    const cMat = new THREE.MeshStandardMaterial({ color: coatHex, roughness: 0.82 });
    const sMat = new THREE.MeshStandardMaterial({ color: scarfHex, roughness: 0.88 });
    const legMat = new THREE.MeshStandardMaterial({ color: 0x1b1e26, roughness: 0.85 });

    const legL = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.012, 0.08, 6), legMat);
    legL.position.set(-0.018, 0.04, 0);
    pg.add(legL);
    const legR = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.012, 0.08, 6), legMat);
    legR.position.set(0.018, 0.04, 0);
    pg.add(legR);

    const coat = new THREE.Mesh(new THREE.ConeGeometry(0.052, 0.145, 7), cMat);
    coat.position.y = 0.125;
    coat.castShadow = true;
    pg.add(coat);

    const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.030, 0.010, 6, 10), sMat);
    scarf.rotation.x = Math.PI / 2;
    scarf.position.y = 0.185;
    pg.add(scarf);

    const scarfTail = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.055, 0.022), sMat);
    scarfTail.position.set(0.018, 0.155, -0.036);
    scarfTail.rotation.x = 0.42;
    pg.add(scarfTail);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.032, 8, 8), skinMat);
    head.position.y = 0.215;
    pg.add(head);

    const hat = new THREE.Mesh(new THREE.SphereGeometry(0.034, 8, 6, 0, Math.PI * 2, 0, Math.PI * 0.65), sMat);
    hat.position.y = 0.224;
    pg.add(hat);
    const pom = new THREE.Mesh(new THREE.SphereGeometry(0.012, 6, 6), snowMat);
    pom.position.y = 0.258;
    pg.add(pom);

    if (hasLantern) {
      const l = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glowSpriteTex,
          color: 0xffd27a,
          transparent: true,
          opacity: 0.9,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      l.position.set(0.06, 0.13, 0.04);
      l.scale.set(0.18, 0.18, 1);
      pg.add(l);
    }

    cityGroup.add(pg);
    return { group: pg, legL, legR, scarfTail };
  };

  // Pedestrians strolling square, avenue sidewalks & bridges
  const pedestrians = [];
  for (let i = 0; i < 52; i++) {
    const p = buildPerson(
      coatColors[i % coatColors.length],
      scarfColors[(i * 3) % scarfColors.length],
      i % 7 === 0
    );
    const mode = i < 20 ? 'square' : i < 38 ? 'avenue' : 'bridge';
    if (mode === 'square') {
      const ang = rng() * Math.PI * 2;
      const rad = 0.65 + rng() * 1.15;
      pedestrians.push({
        ...p,
        mode,
        cx: treeX * 0.4 + Math.cos(ang) * 0.3,
        cz: -0.68 + Math.sin(ang) * 0.18,
        rad,
        ang,
        speed: (0.28 + rng() * 0.22) * (rng() > 0.5 ? 1 : -1),
        phase: rng() * 20,
      });
    } else if (mode === 'avenue') {
      const zSide = i % 2 === 0 ? 0.86 : 0.02;
      pedestrians.push({
        ...p,
        mode,
        x0: -3.8 + rng() * 7.6,
        z: zSide + (rng() - 0.5) * 0.08,
        dir: rng() > 0.5 ? 1 : -1,
        speed: 0.20 + rng() * 0.16,
        phase: rng() * 20,
      });
    } else {
      const bx = i % 2 === 0 ? -0.35 : 3.15;
      pedestrians.push({
        ...p,
        mode,
        bx: bx + (rng() - 0.5) * 0.34,
        phase: rng() * 20,
        speed: 0.22 + rng() * 0.16,
        dir: rng() > 0.5 ? 1 : -1,
      });
    }
  }

  // 14 Graceful Ice Skaters on the Frozen Canal WITH Luminous Curved Ice-Blade Trails!
  const skaters = [];
  const skaterXAnchors = [-3.4, -2.1, -1.3, 0.55, 1.15, 1.75, 2.25, 0.95, 1.45, 2.05, 4.0, -0.95, 0.35, 3.85];
  const TRAIL_SEGS = 20;
  for (let i = 0; i < 14; i++) {
    const s = buildPerson(
      coatColors[(i + 2) % coatColors.length],
      scarfColors[(i * 2 + 1) % scarfColors.length],
      i === 4 || i === 9
    );
    // Etched glowing curved skate-blade trail behind every skater!
    const tPos = new Float32Array(TRAIL_SEGS * 3);
    const tAlpha = new Float32Array(TRAIL_SEGS);
    for (let k = 0; k < TRAIL_SEGS; k++) tAlpha[k] = 1.0 - k / (TRAIL_SEGS - 1);
    const tGeo = new THREE.BufferGeometry();
    tGeo.setAttribute('position', new THREE.BufferAttribute(tPos, 3));
    tGeo.setAttribute('aAlpha', new THREE.BufferAttribute(tAlpha, 1));
    const tMat = new THREE.ShaderMaterial({
      vertexShader: `
        attribute float aAlpha;
        varying float vA;
        void main() {
          vA = aAlpha;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        varying float vA;
        void main() {
          gl_FragColor = vec4(vec3(0.76, 0.92, 1.0), vA * 0.68);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const trailLine = new THREE.Line(tGeo, tMat);
    trailLine.frustumCulled = false;
    trailLine.renderOrder = 10;
    cityGroup.add(trailLine);

    skaters.push({
      ...s,
      trailLine,
      anchorX: skaterXAnchors[i],
      ampX: 0.42 + rng() * 0.48,
      ampZ: 0.28 + rng() * 0.24,
      speed: 0.65 + rng() * 0.55,
      phase: rng() * Math.PI * 2,
    });
  }

  // --- 14. 18,000-Particle GPU Snow Vortex & Magical Blizzard System ---
  const snowCount = 18000;
  const sOrigin = new Float32Array(snowCount * 3);
  const sSeed = new Float32Array(snowCount * 4); // [phase, size, swirlRad, speed]
  for (let i = 0; i < snowCount; i++) {
    // Distribute inside lower globe hemisphere ready to erupt upward on shake!
    const ang = rng() * Math.PI * 2;
    const rad = Math.sqrt(rng()) * 6.95;
    sOrigin[i * 3 + 0] = Math.cos(ang) * rad;
    sOrigin[i * 3 + 1] = CITY_GROUND_Y + 0.08 + Math.pow(rng(), 2.2) * 8.5;
    sOrigin[i * 3 + 2] = Math.sin(ang) * rad;
    sSeed[i * 4 + 0] = rng();                     // phase
    sSeed[i * 4 + 1] = 0.38 + Math.pow(rng(), 2.6) * 2.15; // crisp mix + large soft bokeh!
    sSeed[i * 4 + 2] = 0.25 + rng() * 0.75;       // radial drift factor
    sSeed[i * 4 + 3] = 0.55 + rng() * 0.95;       // fall speed
  }
  const snowGeo = new THREE.BufferGeometry();
  snowGeo.setAttribute('position', new THREE.BufferAttribute(sOrigin, 3));
  snowGeo.setAttribute('aSeed', new THREE.BufferAttribute(sSeed, 4));

  const snowUniforms = {
    uTime: { value: 0 },
    uBurst: { value: 0 },       // 0..1 explosion energy from hand shake!
    uAirborne: { value: 0.22 }, // fraction of particles actively falling (ramps 0.22 -> 1.0!)
    uSwirl: { value: 0 },       // swirling angular momentum inside glass
    uPixelRatio: { value: 1.0 },
    uTex: { value: flakeSpriteTex },
    uLampPos: { value: new THREE.Vector3(-0.3, CITY_GROUND_Y + 0.8, 0.2) },
  };

  const snowPointsMat = new THREE.ShaderMaterial({
    uniforms: snowUniforms,
    vertexShader: `
      attribute vec4 aSeed;
      uniform float uTime;
      uniform float uBurst;
      uniform float uAirborne;
      uniform float uSwirl;
      uniform float uPixelRatio;
      uniform vec3 uLampPos;
      varying float vAlpha;
      varying float vWarm;
      varying float vSpark;

      const vec3 CENTER = vec3(0.0, ${GLOBE_CENTER_Y.toFixed(2)}, 0.0);
      const float MAX_R = ${(GLOBE_RADIUS - 0.18).toFixed(2)};
      const float BASE_Y = ${(CITY_GROUND_Y + 0.05).toFixed(2)};

      void main() {
        float phase = aSeed.x;
        float sz = aSeed.y;
        float drift = aSeed.z;
        float spd = aSeed.w;

        // Ambient falling cycle evenly distributed inside the dome volume (no ceiling ring!)
        vec3 p = position;
        float rNorm = clamp(length(p.xz) / MAX_R, 0.0, 1.0);
        float maxLocalY = BASE_Y + 7.4 * sqrt(max(0.08, 1.0 - rNorm * rNorm * 0.85));
        float fall = fract(phase + uTime * 0.068 * spd);
        float targetY = BASE_Y + (1.0 - fall) * (maxLocalY - BASE_Y);

        // Before shake, keep only gentle low drifting snow so city reads crystal crisp
        float isActive = step(phase, uAirborne);
        float baseRestY = BASE_Y + 0.05 + sin(phase * 47.0) * 0.04;
        p.y = mix(baseRestY, targetY, isActive);

        // During violent shake burst, explode wildly upward toward dome peak!
        float burstLift = uBurst * (1.1 + 7.2 * pow(phase, 0.7)) * (0.65 + 0.35 * sin(uTime * 11.0 + phase * 30.0));
        p.y += burstLift;

        // Graceful swirling toroidal vortex around globe Y axis!
        float swirlAng = uSwirl * (1.2 + (1.0 - drift) * 2.0) + uTime * (0.14 + 0.22 * drift) * (isActive + uBurst);
        float c = cos(swirlAng);
        float s = sin(swirlAng);
        vec2 xz = vec2(p.x * c - p.z * s, p.x * s + p.z * c);
        xz.x += sin(uTime * 0.9 + phase * 31.4) * (0.24 + uBurst * 1.15);
        xz.y += cos(uTime * 0.78 + phase * 19.7) * (0.24 + uBurst * 1.15);
        p.x = xz.x;
        p.z = xz.y;

        // Smooth spherical containment inside glass wall (no flat shell clumping!)
        vec3 rel = p - CENTER;
        float dist = length(rel);
        float softMax = MAX_R - 0.15 - fract(phase * 17.3) * 1.1;
        if (dist > softMax) {
          rel = normalize(rel) * softMax;
          p = CENTER + rel;
        }
        p.y = max(p.y, BASE_Y + 0.04);

        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        float zDist = max(-mv.z, 0.42);
        gl_PointSize = clamp((sz * 42.0 * uPixelRatio) / zDist, 1.2, 24.0);

        // Catch warm amber city glow near square & lamps!
        float dLamp = length(p - uLampPos);
        vWarm = exp(-dLamp * 0.36) * 0.85;
        vSpark = 0.65 + 0.35 * sin(uTime * 4.5 + phase * 90.0);

        // Subtle fade when right against camera lens so flakes feel airy, never noisy!
        float nearFade = smoothstep(0.45, 1.45, zDist);
        vAlpha = (isActive * 0.56 + uBurst * 0.68) * nearFade * (0.48 + 0.52 * vSpark);
        if (isActive < 0.5 && uBurst < 0.01) vAlpha = 0.0;

        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      varying float vAlpha;
      varying float vWarm;
      varying float vSpark;
      void main() {
        vec4 tex = texture2D(uTex, gl_PointCoord);
        if (tex.a < 0.02 || vAlpha < 0.01) discard;
        vec3 coolSnow = vec3(0.86, 0.93, 1.0);
        vec3 warmSnow = vec3(1.0, 0.82, 0.52);
        vec3 col = mix(coolSnow, warmSnow, vWarm) * (0.9 + 0.35 * vSpark);
        gl_FragColor = vec4(col, tex.a * vAlpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });

  const snowPoints = new THREE.Points(snowGeo, snowPointsMat);
  snowPoints.frustumCulled = false;
  snowPoints.renderOrder = 25;
  cityGroup.add(snowPoints);

  // --- Update Function (called every frame deterministically with time t) ---
  function updateCity(t) {
    smokeMat.uniforms.uTime.value = t;
    snowUniforms.uTime.value = t;

    // Gentle snow baseline before 2.08s, explosive upward burst during shake 2.08..3.48s, sustained swirling winter blizzard after!
    let burst = 0;
    let airborne = 0.16;
    let swirl = 0;
    if (t < 2.08) {
      airborne = 0.16;
      burst = 0;
      swirl = t * 0.10;
    } else if (t < 3.48) {
      const k = (t - 2.08) / 1.40;
      burst = Math.sin(k * Math.PI * 0.85) * 1.2;
      burst = Math.max(0, Math.min(1.0, burst));
      airborne = THREE.MathUtils.lerp(0.16, 1.0, THREE.MathUtils.smoothstep(t, 2.08, 2.55));
      swirl = 0.55 + (t - 2.08) * 3.1;
    } else {
      const settle = Math.exp(-(t - 3.48) * 0.18);
      burst = Math.max(0, settle * 0.48);
      airborne = 1.0;
      swirl = 4.9 - (1.0 - settle) * 2.2 + (t - 3.48) * 0.16;
    }
    snowUniforms.uBurst.value = burst;
    snowUniforms.uAirborne.value = airborne;
    snowUniforms.uSwirl.value = swirl;

    // Animate clock hands (ticking dramatically onto XII 12:00 at t = 13.50 s midnight bell!)
    const minAngle = THREE.MathUtils.lerp(-0.18, 0.0, THREE.MathUtils.clamp(t / 13.5, 0, 1));
    const hrAngle = -Math.PI * 0.015;
    for (const { hPivot, mPivot } of clockHands) {
      hPivot.rotation.z = hrAngle;
      mPivot.rotation.z = minAngle;
    }

    // Animate Vintage Trams along closed loop!
    // Calibrate Tram 1 so at t = 8.0 s it rolls proudly across the front avenue right beside the camera!
    const tramSpeed = 0.036;
    const u1 = ((0.175 + (t - 8.0) * tramSpeed) % 1 + 1) % 1;
    const u2 = (u1 + 0.5) % 1;
    for (const [mesh, u] of [[tram1, u1], [tram2, u2]]) {
      const pos = tramCurve.getPointAt(u);
      const tan = tramCurve.getTangentAt(u);
      mesh.position.set(pos.x, CITY_GROUND_Y + 0.02 + Math.sin(t * 7.0) * 0.004, pos.z);
      mesh.rotation.y = Math.atan2(tan.x, tan.z);
      mesh.rotation.z = Math.sin(t * 3.5 + u * 30.0) * 0.014;
    }

    // Animate tiny strolling pedestrians
    for (const ped of pedestrians) {
      const stride = Math.sin(t * 6.5 + ped.phase) * 0.42;
      ped.legL.rotation.x = stride;
      ped.legR.rotation.x = -stride;
      ped.scarfTail.rotation.y = Math.sin(t * 5.0 + ped.phase) * 0.35;

      if (ped.mode === 'square') {
        const a = ped.ang + t * ped.speed * 0.25;
        const px = ped.cx + Math.cos(a) * ped.rad * 0.65;
        const pz = ped.cz + Math.sin(a) * ped.rad * 0.48;
        ped.group.position.set(px, CITY_GROUND_Y + 0.015, pz);
        const nx = ped.cx + Math.cos(a + 0.05 * Math.sign(ped.speed)) * ped.rad * 0.65;
        const nz = ped.cz + Math.sin(a + 0.05 * Math.sign(ped.speed)) * ped.rad * 0.48;
        ped.group.rotation.y = Math.atan2(nx - px, nz - pz);
      } else if (ped.mode === 'avenue') {
        const span = 6.8;
        let x = ped.x0 + t * ped.speed * ped.dir;
        x = ((((x + 3.4) % span) + span) % span) - 3.4;
        ped.group.position.set(x, CITY_GROUND_Y + 0.015, ped.z);
        ped.group.rotation.y = ped.dir > 0 ? Math.PI / 2 : -Math.PI / 2;
      } else {
        const s = Math.sin(t * ped.speed * 0.6 + ped.phase) * 0.72;
        const cz = canalCenterZ(ped.bx);
        const archLift = Math.cos((s / 0.78) * Math.PI * 0.5) * 0.28;
        ped.group.position.set(ped.bx, CITY_GROUND_Y + 0.08 + Math.max(0, archLift), cz + s);
        const vel = Math.cos(t * ped.speed * 0.6 + ped.phase);
        ped.group.rotation.y = vel >= 0 ? 0 : Math.PI;
      }
    }

    // Animate 14 graceful Ice Skaters gliding figure-8 & oval arcs on the frozen canal!
    for (const sk of skaters) {
      const a = t * sk.speed + sk.phase;
      const sx = sk.anchorX + Math.sin(a) * sk.ampX;
      // Keep skaters gently away from bridge pier centers so they skate gracefully under the arches!
      const cz = canalCenterZ(sx);
      const sz = cz + Math.sin(a * 2.0) * sk.ampZ;
      const dx = Math.cos(a) * sk.ampX * sk.speed;
      const dz = Math.cos(a * 2.0) * sk.ampZ * 2.0 * sk.speed;
      sk.group.position.set(sx, CANAL_WATER_Y + 0.008, sz);
      sk.group.rotation.y = Math.atan2(dx, dz);
      // Graceful leaning carve into turn!
      sk.group.rotation.z = Math.sin(a * 2.0) * 0.24;
      sk.legL.rotation.x = Math.sin(a * 3.0) * 0.35;
      sk.legR.rotation.x = -Math.sin(a * 3.0) * 0.35;
      sk.scarfTail.rotation.y = Math.sin(t * 7.5 + sk.phase) * 0.48;

      // Update glistening curved ice-blade ribbon trail directly on the canal ice!
      const tAttr = sk.trailLine.geometry.attributes.position;
      for (let k = 0; k < TRAIL_SEGS; k++) {
        const pt = Math.max(0, t - k * 0.12);
        const pa = pt * sk.speed + sk.phase;
        const tx = sk.anchorX + Math.sin(pa) * sk.ampX;
        const tz = canalCenterZ(tx) + Math.sin(pa * 2.0) * sk.ampZ;
        tAttr.setXYZ(k, tx, CANAL_WATER_Y + 0.014, tz);
      }
      tAttr.needsUpdate = true;
    }

    // Subtle warm lamp breathe + fairy light twinkle
    tlMat.opacity = 0.85 + 0.15 * Math.sin(t * 4.5);
    squareLight.intensity = 4.6 + Math.sin(t * 3.1) * 0.45;
    towerLight.intensity = 4.0 + Math.sin(t * 2.4 + 1.0) * 0.35;
  }

  return {
    cityGroup,
    tram1,
    tram2,
    tramCurve,
    colliders,
    lampHalos,
    snowUniforms,
    updateCity,
  };
}
