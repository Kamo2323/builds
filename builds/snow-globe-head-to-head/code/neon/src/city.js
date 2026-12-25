import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import {
  GROUND_Y,
  CANAL_ICE_Y,
  CANAL_WIDTH,
  CITY_MAX_R,
  createRng,
  createTramCurve,
  createCanalCurve,
  distanceToCurveXZ,
} from './constants.js';
import {
  createCobblestoneTextures,
  createFrozenIceTextures,
  createBuildingFacadeSet,
  createStoneMasonryTextures,
  createClockFaceTextures,
  createRoofTextures,
  createGlowSpriteTexture,
  createSmokeSpriteTexture,
} from './textures.js';

export function buildMiniatureCity(globeGroup) {
  const cityGroup = new THREE.Group();
  const rng = createRng(1894);

  const tramCurve = createTramCurve();
  const canalCurve = createCanalCurve();
  const tramSamples = tramCurve.getSpacedPoints(140);
  const canalSamples = canalCurve.getSpacedPoints(120);

  // Shared Procedural Textures & Materials
  const cobbleTex = createCobblestoneTextures();
  const iceTex = createFrozenIceTextures();
  const facadeSet = createBuildingFacadeSet();
  const stoneTex = createStoneMasonryTextures();
  const clockTex = createClockFaceTextures();
  const roofTex = createRoofTextures();
  const glowTex = createGlowSpriteTexture();
  const smokeTex = createSmokeSpriteTexture();

  const snowMat = new THREE.MeshStandardMaterial({
    color: '#b8cae0',
    roughness: 0.78,
    metalness: 0.03,
    envMapIntensity: 0.55,
  });

  const stoneMat = new THREE.MeshStandardMaterial({
    map: stoneTex.map,
    bumpMap: stoneTex.bumpMap,
    bumpScale: 0.07,
    roughness: 0.82,
    metalness: 0.05,
  });

  const roofMat = new THREE.MeshStandardMaterial({
    map: roofTex.map,
    bumpMap: roofTex.bumpMap,
    bumpScale: 0.05,
    roughness: 0.68,
    metalness: 0.08,
  });

  const darkIronMat = new THREE.MeshStandardMaterial({
    color: '#1b1f26',
    metalness: 0.78,
    roughness: 0.34,
  });

  const copperPatinaMat = new THREE.MeshStandardMaterial({
    color: '#3c7a6e',
    metalness: 0.45,
    roughness: 0.42,
    envMapIntensity: 1.2,
  });

  const goldMat = new THREE.MeshStandardMaterial({
    color: '#e8bd58',
    metalness: 0.92,
    roughness: 0.2,
    emissive: '#5a3a08',
    emissiveIntensity: 0.35,
  });

  // =========================================================================
  // 1. CIRCULAR TERRAIN DISC WITH CARVED CANAL TROUGH & SNOWY PERIMETER
  // =========================================================================
  const rings = 56;
  const segs = 96;
  const maxR = 9.58;
  const positions = [];
  const uvs = [];
  const colors = [];
  const indices = [];

  for (let ir = 0; ir <= rings; ir++) {
    const r = (ir / rings) * maxR;
    for (let is = 0; is <= segs; is++) {
      const a = (is / segs) * Math.PI * 2;
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;

      const cInfo = distanceToCurveXZ(x, z, canalSamples);
      const tInfo = distanceToCurveXZ(x, z, tramSamples);
      const sqDist = Math.hypot(x - 0.3, z - 0.3);

      let y = GROUND_Y;
      // Carve deep recessed trough along the frozen canal
      const halfC = CANAL_WIDTH * 0.5;
      if (cInfo.dist < halfC) {
        y = CANAL_ICE_Y - 0.16;
      } else if (cInfo.dist < halfC + 0.24) {
        const u = (cInfo.dist - halfC) / 0.24;
        y = CANAL_ICE_Y - 0.16 + (GROUND_Y - (CANAL_ICE_Y - 0.16)) * (u * u * (3 - 2 * u));
      }

      // Gentle snowbanks sloping up at very edge near brass collar
      if (r > 8.65 && cInfo.dist > halfC + 0.5) {
        const edgeU = (r - 8.65) / (maxR - 8.65);
        y += edgeU * edgeU * 0.48;
      }

      // Vertex color blends damp cobblestones (plaza/boulevard/tramway) vs crisp snowy ground
      const onRoad = tInfo.dist < 0.78 || sqDist < 3.15 || (x > -0.9 && x < 2.95 && z > 0.8 && z < 8.1);
      const nearCanal = cInfo.dist < halfC + 0.65;
      const col = new THREE.Color();
      if (cInfo.dist < halfC) {
        col.setRGB(0.08, 0.14, 0.24);
      } else if (onRoad) {
        col.setRGB(0.68, 0.72, 0.82); // exposes rich damp moonlit cobblestones
      } else if (nearCanal) {
        col.setRGB(0.86, 0.92, 1.04); // snow-lined canal embankments
      } else {
        col.setRGB(0.95, 1.02, 1.16); // crisp cold moonlit snow blanket
      }

      positions.push(x, y, z);
      uvs.push((x + maxR) / (2 * maxR), (z + maxR) / (2 * maxR));
      colors.push(col.r, col.g, col.b);
    }
  }
  const stride = segs + 1;
  for (let ir = 0; ir < rings; ir++) {
    for (let is = 0; is < segs; is++) {
      const i0 = ir * stride + is;
      const i1 = i0 + 1;
      const i2 = i0 + stride;
      const i3 = i2 + 1;
      // Counter-clockwise winding facing strictly UPWARD (+Y) so cobblestones & snow render crisp from above!
      indices.push(i0, i1, i2, i1, i3, i2);
    }
  }
  const groundGeo = new THREE.BufferGeometry();
  groundGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  groundGeo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  groundGeo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  groundGeo.setIndex(indices);
  groundGeo.computeVertexNormals();

  const groundMat = new THREE.MeshStandardMaterial({
    map: cobbleTex.map,
    bumpMap: cobbleTex.bumpMap,
    bumpScale: 0.07,
    roughnessMap: cobbleTex.roughnessMap,
    roughness: 0.52,
    metalness: 0.14,
    vertexColors: true,
    envMapIntensity: 1.35,
  });
  const groundMesh = new THREE.Mesh(groundGeo, groundMat);
  groundMesh.receiveShadow = true;
  cityGroup.add(groundMesh);

  // =========================================================================
  // 2. FROZEN CANAL ICE SURFACE, STONE QUAY WALLS & TUNNEL ARCHES
  // =========================================================================
  const canalSegs = 90;
  const icePositions = [];
  const iceUvs = [];
  const iceIndices = [];
  const halfIceW = CANAL_WIDTH * 0.5 + 0.16;

  // Build ice ribbon & stone quay embankment walls on both sides
  const leftWallPts = [];
  const rightWallPts = [];
  for (let i = 0; i <= canalSegs; i++) {
    const u = i / canalSegs;
    const p = canalCurve.getPointAt(u);
    const tang = canalCurve.getTangentAt(u).normalize();
    const perp = new THREE.Vector3(-tang.z, 0, tang.x);

    const pL = p.clone().addScaledVector(perp, halfIceW);
    const pR = p.clone().addScaledVector(perp, -halfIceW);
    icePositions.push(pL.x, CANAL_ICE_Y, pL.z, pR.x, CANAL_ICE_Y, pR.z);
    iceUvs.push(u * 3.0, 0, u * 3.0, 1);

    const wOffset = CANAL_WIDTH * 0.5 + 0.08;
    leftWallPts.push(p.clone().addScaledVector(perp, wOffset));
    rightWallPts.push(p.clone().addScaledVector(perp, -wOffset));

    if (i < canalSegs) {
      const b = i * 2;
      // Counter-clockwise winding facing strictly UPWARD (+Y) so iceMesh AND live Reflector face the sky & camera!
      iceIndices.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    }
  }
  const iceGeo = new THREE.BufferGeometry();
  iceGeo.setAttribute('position', new THREE.Float32BufferAttribute(icePositions, 3));
  iceGeo.setAttribute('uv', new THREE.Float32BufferAttribute(iceUvs, 2));
  iceGeo.setIndex(iceIndices);
  iceGeo.computeVertexNormals();

  // Real-Time Planar Mirror Reflector tucked directly beneath the semi-transparent scratched frozen canal ice!
  // Transform UPWARD-facing (+Y) canal ribbon into local XY plane (+Z normal) for Three.js Reflector!
  const reflGeo = iceGeo.clone();
  reflGeo.translate(0, -CANAL_ICE_Y, 0);
  reflGeo.rotateX(Math.PI / 2);
  const canalReflector = new Reflector(reflGeo, {
    clipBias: 0.002,
    textureWidth: 1024,
    textureHeight: 1024,
    color: 0x89b2d8,
  });
  canalReflector.rotation.x = -Math.PI / 2;
  canalReflector.position.y = CANAL_ICE_Y - 0.004;
  cityGroup.add(canalReflector);

  // Semi-transparent glossy scratched glacial-blue frozen ice overlaid on top of the live reflection!
  const iceMat = new THREE.MeshPhysicalMaterial({
    map: iceTex.map,
    roughnessMap: iceTex.roughnessMap,
    bumpMap: iceTex.bumpMap,
    bumpScale: 0.04,
    color: '#a8d4f8',
    roughness: 0.16,
    metalness: 0.08,
    clearcoat: 0.95,
    clearcoatRoughness: 0.08,
    transparent: true,
    opacity: 0.48,
    envMapIntensity: 1.75,
  });
  const iceMesh = new THREE.Mesh(iceGeo, iceMat);
  iceMesh.receiveShadow = true;
  iceMesh.renderOrder = 3;
  cityGroup.add(iceMesh);

  // Charming Old-World European Water-Gatehouses at East (u=0.04) & West (u=0.96) ends of the Frozen Canal!
  const gateHouseMat = new THREE.MeshStandardMaterial({
    map: facadeSet[2].map,
    emissiveMap: facadeSet[2].emissiveMap,
    emissive: '#ffbe62',
    emissiveIntensity: 1.25,
    bumpMap: facadeSet[2].bumpMap,
    bumpScale: 0.04,
    roughness: 0.72,
  });
  for (const endU of [0.04, 0.96]) {
    const ep = canalCurve.getPointAt(endU);
    const et = canalCurve.getTangentAt(endU).normalize();
    const gate = new THREE.Group();
    gate.position.set(ep.x, CANAL_ICE_Y, ep.z);
    gate.rotation.y = Math.atan2(et.x, et.z);

    // Sculpted stone lower water-gate arch pillars flanking dark vaulted canal tunnel!
    for (const sx of [-CANAL_WIDTH * 0.46 - 0.35, CANAL_WIDTH * 0.46 + 0.35]) {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(0.72, 1.45, 0.95), stoneMat);
      pier.position.set(sx, 0.72, 0);
      gate.add(pier);
    }
    const lintel = new THREE.Mesh(new THREE.BoxGeometry(CANAL_WIDTH + 1.45, 0.48, 0.96), stoneMat);
    lintel.position.set(0, 1.42, 0);
    gate.add(lintel);

    // Dark recessed tunnel arch shadow
    const portal = new THREE.Mesh(
      new THREE.CylinderGeometry(CANAL_WIDTH * 0.42, CANAL_WIDTH * 0.42, 0.92, 18, 1, false, 0, Math.PI),
      new THREE.MeshBasicMaterial({ color: '#050811' })
    );
    portal.rotation.z = Math.PI / 2;
    portal.rotation.y = Math.PI / 2;
    portal.position.y = 0.02;
    gate.add(portal);

    // Warm brass lantern hanging from arch keystone!
    const keyLamp = new THREE.Mesh(
      new THREE.SphereGeometry(0.065, 8, 8),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 1.7, 0.7) })
    );
    keyLamp.position.set(0, 1.12, endU > 0.5 ? -0.45 : 0.45);
    gate.add(keyLamp);

    // Picturesque European Canal Gatehouse perched right atop the stone water-arch!
    const upperW = CANAL_WIDTH + 1.2;
    const upperBody = new THREE.Mesh(new THREE.BoxGeometry(upperW, 1.15, 0.92), gateHouseMat);
    upperBody.position.set(0, 2.22, 0);
    gate.add(upperBody);

    // Steep pitched snowy roof + stepped gable parapet crowning the gatehouse!
    const gShape = new THREE.Shape();
    gShape.moveTo(-upperW * 0.54, 0);
    gShape.lineTo( upperW * 0.54, 0);
    gShape.lineTo(0, 0.92);
    gShape.closePath();
    const gRoofGeo = new THREE.ExtrudeGeometry(gShape, { depth: 1.05, bevelEnabled: false });
    gRoofGeo.translate(0, 0, -0.525);
    const gRoof = new THREE.Mesh(gRoofGeo, roofMat);
    gRoof.position.y = 2.80;
    gate.add(gRoof);
    const gRoofSnow = new THREE.Mesh(new THREE.BoxGeometry(upperW * 1.06, 0.08, 1.06), snowMat);
    gRoofSnow.position.y = 2.84;
    gate.add(gRoofSnow);

    cityGroup.add(gate);
  }

  // Stone quay embankment coping ledges along both banks
  const buildQuayEdge = (pts) => {
    const cCurve = new THREE.CatmullRomCurve3(pts);
    const coping = new THREE.Mesh(new THREE.TubeGeometry(cCurve, 80, 0.12, 6, false), stoneMat);
    coping.position.y = GROUND_Y - CANAL_ICE_Y - 0.03;
    cityGroup.add(coping);
    // Thin snow ribbon perched right along the top edge of the stone embankment
    const snowEdge = new THREE.Mesh(new THREE.TubeGeometry(cCurve, 80, 0.075, 5, false), snowMat);
    snowEdge.position.y = GROUND_Y - CANAL_ICE_Y + 0.06;
    cityGroup.add(snowEdge);
  };
  buildQuayEdge(leftWallPts);
  buildQuayEdge(rightWallPts);

  // =========================================================================
  // 3. TWO ARCHED STONE CANAL BRIDGES (generous clearance for camera fly-under!)
  // =========================================================================
  const lampHalos = [];
  const fairyBulbs = [];

  function addStreetLamp(x, y, z, scale = 1.0, parent = cityGroup) {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.scale.setScalar(scale);

    // Fluted post + base
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.065, 0.16, 8), darkIronMat);
    base.position.y = 0.08;
    g.add(base);
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.032, 0.85, 8), darkIronMat);
    post.position.y = 0.52;
    g.add(post);

    // Vintage lantern cage & glowing amber glass
    const lantern = new THREE.Mesh(
      new THREE.CylinderGeometry(0.072, 0.048, 0.145, 6),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.55, 0.65) })
    );
    lantern.position.y = 1.01;
    g.add(lantern);

    const cap = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.09, 6), darkIronMat);
    cap.position.y = 1.13;
    g.add(cap);
    // Tiny snow dab on lamp cap
    const capSnow = new THREE.Mesh(new THREE.ConeGeometry(0.085, 0.045, 6), snowMat);
    capSnow.position.y = 1.155;
    g.add(capSnow);

    // Soft additive warm volumetric halo sprite
    const halo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color: '#ffb454',
        transparent: true,
        opacity: 0.46,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    halo.position.y = 1.01;
    halo.scale.set(0.82, 0.82, 1);
    g.add(halo);
    lampHalos.push({ sprite: halo, baseScale: 0.82 * scale, phase: rng() * Math.PI * 2 });

    // Warm golden light pool spilling onto the wet snow-dusted cobblestones directly beneath the lamp!
    if (parent === cityGroup) {
      const pool = new THREE.Mesh(
        new THREE.PlaneGeometry(1.45, 1.45),
        new THREE.MeshBasicMaterial({
          map: glowTex,
          color: '#ff9e38',
          transparent: true,
          opacity: 0.24,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      pool.rotation.x = -Math.PI / 2;
      pool.position.y = 0.016;
      g.add(pool);
    }

    parent.add(g);
    return g;
  }

  function buildCanalBridge(uParam, archClearHeight = 1.52) {
    const p = canalCurve.getPointAt(uParam);
    const tang = canalCurve.getTangentAt(uParam).normalize();
    const bridgeGroup = new THREE.Group();
    bridgeGroup.position.set(p.x, CANAL_ICE_Y, p.z);
    // Align bridge X-axis perpendicular to canal (spanning across the canal)
    bridgeGroup.rotation.y = Math.atan2(tang.x, tang.z);

    const span = CANAL_WIDTH + 0.95; // 3.5 wide span across canal
    const halfSpan = span * 0.5;
    const deckW = 0.88;
    const archH = archClearHeight; // clear arch underside height above CANAL_ICE_Y!

    // Arch deck built from arched curved stone segments (extruded profile along X)
    const archSegs = 22;
    for (let i = 0; i < archSegs; i++) {
      const t0 = -1 + (i / archSegs) * 2;
      const t1 = -1 + ((i + 1) / archSegs) * 2;
      const tm = (t0 + t1) * 0.5;
      const x0 = t0 * halfSpan, x1 = t1 * halfSpan;
      const xm = tm * halfSpan;
      // Graceful semi-elliptical arch height profile
      const yUnder = Math.sqrt(Math.max(0.02, 1 - tm * tm * 0.92)) * archH;
      const slope = -tm * 0.92 / Math.sqrt(Math.max(0.08, 1 - tm * tm * 0.92)) * (archH / halfSpan);
      const segLen = Math.hypot(x1 - x0, (Math.sqrt(Math.max(0.02, 1 - t1 * t1 * 0.92)) - Math.sqrt(Math.max(0.02, 1 - t0 * t0 * 0.92))) * archH) + 0.04;
      const deckThick = 0.22 + (1 - Math.sqrt(Math.max(0, 1 - tm * tm))) * 0.14;

      const block = new THREE.Mesh(new THREE.BoxGeometry(segLen, deckThick, deckW), stoneMat);
      block.position.set(xm, yUnder + deckThick * 0.5, 0);
      block.rotation.z = Math.atan(slope);
      block.castShadow = true; block.receiveShadow = true;
      bridgeGroup.add(block);

      // Snow-dusted stone parapet rails on both edges of the bridge
      for (const sz of [-deckW * 0.45, deckW * 0.45]) {
        const para = new THREE.Mesh(new THREE.BoxGeometry(segLen, 0.28, 0.1), stoneMat);
        para.position.set(xm, yUnder + deckThick + 0.12, sz);
        para.rotation.z = Math.atan(slope);
        bridgeGroup.add(para);

        const paraSnow = new THREE.Mesh(new THREE.BoxGeometry(segLen * 0.98, 0.055, 0.115), snowMat);
        paraSnow.position.set(xm, yUnder + deckThick + 0.27, sz);
        paraSnow.rotation.z = Math.atan(slope);
        bridgeGroup.add(paraSnow);
      }
    }

    // Solid stone abutments anchoring both ends into the embankments
    for (const sx of [-halfSpan - 0.18, halfSpan + 0.18]) {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.95, deckW + 0.18), stoneMat);
      pier.position.set(sx, 0.45, 0);
      bridgeGroup.add(pier);
    }

    // Twin warm vintage bridge lanterns crowning the center of the bridge
    addStreetLamp(0, archH + 0.34, deckW * 0.46, 0.62, bridgeGroup);
    addStreetLamp(0, archH + 0.34, -deckW * 0.46, 0.62, bridgeGroup);

    // Festive evergreen garlands with tiny red bows & warm golden bulbs draped along BOTH bridge parapets!
    const garlandMat = new THREE.MeshStandardMaterial({ color: '#113821', roughness: 0.85 });
    const bowMat = new THREE.MeshStandardMaterial({ color: '#a81822', roughness: 0.55 });
    const tinyBulbMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.6, 0.65) });
    for (const sz of [-deckW * 0.51, deckW * 0.51]) {
      const gPts = [];
      for (let gi = 0; gi <= 14; gi++) {
        const tm = -0.82 + (gi / 14) * 1.64;
        const xm = tm * halfSpan;
        const yUnder = Math.sqrt(Math.max(0.04, 1 - tm * tm * 0.92)) * archH;
        const sag = Math.abs(Math.sin(gi * Math.PI / 3.5)) * 0.07;
        gPts.push(new THREE.Vector3(xm, yUnder + 0.34 - sag, sz));
        if (gi % 2 === 1) {
          const b = new THREE.Mesh(new THREE.SphereGeometry(0.022, 6, 6), tinyBulbMat);
          b.position.set(xm, yUnder + 0.31 - sag, sz + (sz > 0 ? 0.02 : -0.02));
          bridgeGroup.add(b);
        }
        if (gi % 4 === 2) {
          const bow = new THREE.Mesh(new THREE.SphereGeometry(0.036, 6, 6), bowMat);
          bow.scale.set(1.3, 0.8, 0.7);
          bow.position.set(xm, yUnder + 0.36, sz + (sz > 0 ? 0.02 : -0.02));
          bridgeGroup.add(bow);
        }
      }
      const gCurve = new THREE.CatmullRomCurve3(gPts);
      bridgeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(gCurve, 20, 0.026, 5, false), garlandMat));
    }

    // Delicate crystal icicles hanging along the underside of the stone bridge arch!
    const icicleMat = new THREE.MeshPhysicalMaterial({
      color: '#cce6ff',
      roughness: 0.1,
      metalness: 0.1,
      transparent: true,
      opacity: 0.78,
    });
    for (let k = -6; k <= 6; k++) {
      const tm = k / 7.2;
      const xm = tm * halfSpan;
      const yUnder = Math.sqrt(Math.max(0.05, 1 - tm * tm * 0.92)) * archH;
      const iLen = 0.07 + ((k * 37) & 3) * 0.032;
      for (const sz of [-deckW * 0.46, deckW * 0.46]) {
        const ic = new THREE.Mesh(new THREE.ConeGeometry(0.016, iLen, 5), icicleMat);
        ic.rotation.x = Math.PI;
        ic.position.set(xm, yUnder - iLen * 0.48, sz);
        bridgeGroup.add(ic);
      }
    }

    cityGroup.add(bridgeGroup);
  }

  // East Bridge (sweeping view as we approach canal) & West Bridge (camera glides cleanly UNDER its 1.58-tall arch!)
  buildCanalBridge(0.22, 1.38);
  buildCanalBridge(0.66, 1.62);

  // =========================================================================
  // 4. CURVED STEEL TRAM TRACKS & OVERHEAD CATENARY WIRES
  // =========================================================================
  const railMat = new THREE.MeshStandardMaterial({
    color: '#9aa4b5',
    metalness: 0.92,
    roughness: 0.22,
  });
  const tieMat = new THREE.MeshStandardMaterial({
    color: '#32251d',
    roughness: 0.9,
  });
  const gaugeHalf = 0.16;
  const leftRailPts = [];
  const rightRailPts = [];
  const wirePts = [];
  const trackDivs = 120;
  for (let i = 0; i < trackDivs; i++) {
    const u = i / trackDivs;
    const p = tramCurve.getPointAt(u);
    const tng = tramCurve.getTangentAt(u).normalize();
    const perp = new THREE.Vector3(-tng.z, 0, tng.x);
    leftRailPts.push(p.clone().addScaledVector(perp, gaugeHalf));
    rightRailPts.push(p.clone().addScaledVector(perp, -gaugeHalf));
    wirePts.push(new THREE.Vector3(p.x, GROUND_Y + 1.18, p.z));

    // Wooden sleepers tucked in cobblestones
    if (i % 2 === 0) {
      const tie = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.02, 0.06), tieMat);
      tie.position.set(p.x, GROUND_Y + 0.008, p.z);
      tie.rotation.y = Math.atan2(tng.x, tng.z);
      cityGroup.add(tie);
    }
  }
  const lRailCurve = new THREE.CatmullRomCurve3(leftRailPts, true);
  const rRailCurve = new THREE.CatmullRomCurve3(rightRailPts, true);
  const wireCurve = new THREE.CatmullRomCurve3(wirePts, true);
  cityGroup.add(new THREE.Mesh(new THREE.TubeGeometry(lRailCurve, 140, 0.016, 5, true), railMat));
  cityGroup.add(new THREE.Mesh(new THREE.TubeGeometry(rRailCurve, 140, 0.016, 5, true), railMat));
  cityGroup.add(new THREE.Mesh(
    new THREE.TubeGeometry(wireCurve, 120, 0.007, 4, true),
    new THREE.MeshStandardMaterial({ color: '#453c30', metalness: 0.8, roughness: 0.4 })
  ));

  // =========================================================================
  // 5. HERO GOTHIC-BAROQUE CLOCK TOWER AT (-1.85, -1.35)
  // =========================================================================
  const clockTower = new THREE.Group();
  clockTower.position.set(-1.85, GROUND_Y, -1.35);

  // Stepped stone plinth & tall main shaft
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(1.62, 0.55, 1.62), stoneMat);
  plinth.position.y = 0.275;
  plinth.castShadow = true; plinth.receiveShadow = true;
  clockTower.add(plinth);

  const shaft = new THREE.Mesh(new THREE.BoxGeometry(1.32, 3.6, 1.32), stoneMat);
  shaft.position.y = 2.35;
  shaft.castShadow = true; shaft.receiveShadow = true;
  clockTower.add(shaft);

  // Corner stone buttresses giving Gothic silhouette depth
  for (const bx of [-0.66, 0.66]) {
    for (const bz of [-0.66, 0.66]) {
      const butt = new THREE.Mesh(new THREE.BoxGeometry(0.18, 3.85, 0.18), stoneMat);
      butt.position.set(bx, 2.0, bz);
      clockTower.add(butt);
    }
  }

  // Warm lit arched doorway & narrow tower stairwell windows on all 4 sides
  const warmWindowMat = new THREE.MeshStandardMaterial({
    color: '#ffd88a',
    emissive: '#ff9d32',
    emissiveIntensity: 1.35,
    roughness: 0.3,
  });
  for (let side = 0; side < 4; side++) {
    const a = side * Math.PI * 0.5;
    const faceG = new THREE.Group();
    faceG.rotation.y = a;
    // Arched glowing door on +Z and +X sides
    if (side === 0 || side === 1) {
      const door = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.65, 0.06), warmWindowMat);
      door.position.set(0, 0.52, 0.68);
      faceG.add(door);
    }
    // Tall Gothic lancet windows midway up shaft with dark stone mullion tracery & snow sills!
    for (const wy of [1.45, 2.25]) {
      const frame = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.48, 0.04), darkIronMat);
      frame.position.set(0, wy, 0.665);
      faceG.add(frame);
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.42, 0.055), warmWindowMat);
      win.position.set(0, wy, 0.67);
      faceG.add(win);
      // Gothic vertical & horizontal leaded mullions
      const mv = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.43, 0.07), darkIronMat);
      mv.position.set(0, wy, 0.675);
      faceG.add(mv);
      const mh = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.02, 0.07), darkIronMat);
      mh.position.set(0, wy + 0.04, 0.675);
      faceG.add(mh);
      const sill = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.045, 0.09), snowMat);
      sill.position.set(0, wy - 0.24, 0.685);
      faceG.add(sill);
    }
    clockTower.add(faceG);
  }

  // Corbeled stone clock chamber + snow-topped cornice ledge
  const cornice = new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.16, 1.56), stoneMat);
  cornice.position.y = 3.22;
  clockTower.add(cornice);
  const corniceSnow = new THREE.Mesh(new THREE.BoxGeometry(1.60, 0.06, 1.60), snowMat);
  corniceSnow.position.y = 3.33;
  clockTower.add(corniceSnow);

  const clockBox = new THREE.Mesh(new THREE.BoxGeometry(1.42, 1.25, 1.42), stoneMat);
  clockBox.position.y = 3.92;
  clockBox.castShadow = true;
  clockTower.add(clockBox);

  // 4 Illuminated Astronomical Clock Faces + animated minute/hour hands!
  // Carefully balanced emissive so Roman numerals & sunburst stay 100% razor-sharp!
  const clockFaceMat = new THREE.MeshStandardMaterial({
    map: clockTex.map,
    emissiveMap: clockTex.emissiveMap,
    emissive: '#ffd27a',
    emissiveIntensity: 0.85,
    roughness: 0.35,
  });
  const clockHands = [];
  for (let side = 0; side < 4; side++) {
    const cg = new THREE.Group();
    cg.rotation.y = side * Math.PI * 0.5;
    cg.position.y = 3.92;

    const dial = new THREE.Mesh(new THREE.CircleGeometry(0.50, 32), clockFaceMat);
    dial.position.z = 0.725;
    cg.add(dial);

    const bezel = new THREE.Mesh(new THREE.TorusGeometry(0.51, 0.045, 10, 32), goldMat);
    bezel.position.z = 0.725;
    cg.add(bezel);

    // Animated hands (near 11:58 approaching midnight!)
    const handMat = new THREE.MeshBasicMaterial({ color: '#1b1209' });
    const hourPivot = new THREE.Group();
    hourPivot.position.z = 0.745;
    const hMesh = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.26, 0.015), handMat);
    hMesh.position.y = 0.11;
    hourPivot.add(hMesh);
    cg.add(hourPivot);

    const minPivot = new THREE.Group();
    minPivot.position.z = 0.755;
    const mMesh = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.37, 0.015), handMat);
    mMesh.position.y = 0.16;
    minPivot.add(mMesh);
    cg.add(minPivot);

    const pin = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 8), goldMat);
    pin.position.z = 0.76;
    cg.add(pin);

    clockHands.push({ hourPivot, minPivot });
    clockTower.add(cg);
  }

  // Open Gothic Belfry Lantern (y = 4.55 .. 5.25) with visible golden bronze bell!
  const belfryFloor = new THREE.Mesh(new THREE.BoxGeometry(1.52, 0.14, 1.52), stoneMat);
  belfryFloor.position.y = 4.6;
  clockTower.add(belfryFloor);
  const belfrySnow = new THREE.Mesh(new THREE.BoxGeometry(1.55, 0.055, 1.55), snowMat);
  belfrySnow.position.y = 4.69;
  clockTower.add(belfrySnow);

  for (const px of [-0.46, 0.46]) {
    for (const pz of [-0.46, 0.46]) {
      const col = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, 0.72, 8), stoneMat);
      col.position.set(px, 5.04, pz);
      clockTower.add(col);
    }
  }
  // Swinging bronze bell inside belfry
  const bellPivot = new THREE.Group();
  bellPivot.position.y = 5.24;
  const bellMesh = new THREE.Mesh(
    new THREE.LatheGeometry([
      new THREE.Vector2(0.0, 0.0),
      new THREE.Vector2(0.09, -0.05),
      new THREE.Vector2(0.14, -0.18),
      new THREE.Vector2(0.22, -0.34),
      new THREE.Vector2(0.18, -0.34),
    ], 16),
    goldMat
  );
  bellPivot.add(bellMesh);
  clockTower.add(bellPivot);

  // Warm glowing lantern core behind the bell
  const belfryGlow = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowTex,
      color: '#ffbc5e',
      transparent: true,
      opacity: 0.52,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  belfryGlow.position.y = 5.02;
  belfryGlow.scale.set(1.25, 1.25, 1);
  clockTower.add(belfryGlow);

  // Solid stone belfry roof slab capping the columns cleanly under the copper onion dome
  const belfryCap = new THREE.Mesh(new THREE.BoxGeometry(1.44, 0.14, 1.44), stoneMat);
  belfryCap.position.y = 5.36;
  clockTower.add(belfryCap);
  const belfryCapSnow = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.05, 1.48), snowMat);
  belfryCapSnow.position.y = 5.45;
  clockTower.add(belfryCapSnow);

  // Baroque Verdigris Copper Onion Dome & Soaring Spire + Golden Star Finial!
  const spireProfile = [
    new THREE.Vector2(0.72, 5.42),
    new THREE.Vector2(0.66, 5.56),
    new THREE.Vector2(0.54, 5.74),
    new THREE.Vector2(0.64, 5.96),
    new THREE.Vector2(0.42, 6.24),
    new THREE.Vector2(0.16, 6.54),
    new THREE.Vector2(0.03, 7.05),
    new THREE.Vector2(0.0, 7.12),
  ];
  const spireMesh = new THREE.Mesh(new THREE.LatheGeometry(spireProfile, 16), copperPatinaMat);
  spireMesh.castShadow = true;
  clockTower.add(spireMesh);

  // Radiant golden finial star atop spire (local y = -2.4 + 7.25 = +4.85, well under R=10!)
  const finial = new THREE.Mesh(
    new THREE.OctahedronGeometry(0.15, 0),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(3.5, 2.5, 1.0) })
  );
  finial.position.y = 7.24;
  clockTower.add(finial);
  cityGroup.add(clockTower);

  // =========================================================================
  // 6. HERO FESTIVE WINTER SQUARE TREE, MARKET STALLS & FAIRY LIGHT CANOPY
  // =========================================================================
  function buildPineTree(x, y, z, height = 1.6, radius = 0.55, isHeroTree = false) {
    const tg = new THREE.Group();
    tg.position.set(x, y, z);

    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(radius * 0.14, radius * 0.2, height * 0.25, 8),
      new THREE.MeshStandardMaterial({ color: '#3b2416', roughness: 0.92 })
    );
    trunk.position.y = height * 0.12;
    tg.add(trunk);

    const foliageMat = new THREE.MeshStandardMaterial({
      color: isHeroTree ? '#0e2b1b' : '#10281a',
      roughness: 0.88,
    });
    // Helper: creates organic ruffled scalloped spruce bough cone (never stiff smooth cones!)
    const makeRuffledCone = (r, h, segs, ruffleAmp, seed) => {
      const geo = new THREE.ConeGeometry(r, h, segs, 2);
      const posAttr = geo.attributes.position;
      for (let vi = 0; vi < posAttr.count; vi++) {
        const vx = posAttr.getX(vi);
        const vy = posAttr.getY(vi);
        const vz = posAttr.getZ(vi);
        const rad = Math.hypot(vx, vz);
        if (rad > 0.01) {
          const ang = Math.atan2(vz, vx);
          const wave = 1.0 + Math.sin(ang * 7.0 + seed) * ruffleAmp + Math.cos(ang * 11.0 - seed) * (ruffleAmp * 0.5);
          posAttr.setX(vi, vx * wave);
          posAttr.setZ(vi, vz * wave);
          // Slight natural branch droop on outer lower tips
          if (vy < 0) posAttr.setY(vi, vy - Math.max(0, Math.sin(ang * 7.0 + seed)) * h * 0.08);
        }
      }
      geo.computeVertexNormals();
      return geo;
    };

    const tiers = isHeroTree ? 7 : 5;
    for (let i = 0; i < tiers; i++) {
      const f = i / tiers;
      const tierR = radius * (1.0 - f * 0.70);
      const tierH = (height * 0.86) / (tiers * 0.56);
      const tierY = height * 0.22 + f * height * 0.70;

      const cone = new THREE.Mesh(makeRuffledCone(tierR, tierH, 16, 0.12, i * 2.1 + x), foliageMat);
      cone.position.y = tierY;
      cone.rotation.y = i * 0.55;
      cone.castShadow = true; cone.receiveShadow = true;
      tg.add(cone);

      // Organic ruffled snow dusting sitting gently on upper boughs (revealing rich dark pine needles beneath!)
      const snowCone = new THREE.Mesh(makeRuffledCone(tierR * 0.82, tierH * 0.28, 16, 0.14, i * 2.1 + x + 0.3), snowMat);
      snowCone.position.y = tierY + tierH * 0.34;
      snowCone.rotation.y = i * 0.55;
      tg.add(snowCone);
    }

    if (isHeroTree) {
      // Spiral twinkling warm golden fairy lights + ruby glass ornaments around centerpiece tree!
      const bulbCount = 64;
      const rubyMat = new THREE.MeshStandardMaterial({ color: '#a81822', metalness: 0.65, roughness: 0.2 });
      for (let b = 0; b < bulbCount; b++) {
        const u = b / bulbCount;
        const angle = u * Math.PI * 13;
        const r = radius * (1.01 - u * 0.82) * 0.93;
        const by = height * 0.21 + u * height * 0.75;
        const bx = Math.cos(angle) * r;
        const bz = Math.sin(angle) * r;
        if (b % 4 === 0) {
          const orn = new THREE.Mesh(new THREE.SphereGeometry(0.04, 8, 8), rubyMat);
          orn.position.set(bx, by, bz);
          tg.add(orn);
        } else {
          const isWarmGold = b % 3 !== 0;
          const col = isWarmGold ? new THREE.Color(2.2, 1.45, 0.55) : new THREE.Color(2.1, 0.9, 0.4);
          const bulb = new THREE.Mesh(
            new THREE.SphereGeometry(0.026, 6, 6),
            new THREE.MeshBasicMaterial({ color: col })
          );
          bulb.position.set(bx, by, bz);
          tg.add(bulb);
          fairyBulbs.push({ mesh: bulb, phase: b * 0.7, baseScale: 1.0 });
        }
      }
      // Radiant star topper
      const star = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.14, 0),
        new THREE.MeshBasicMaterial({ color: new THREE.Color(2.8, 2.0, 0.8) })
      );
      star.position.y = height * 1.05;
      tg.add(star);
      const starHalo = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: glowTex,
          color: '#ffd678',
          transparent: true,
          opacity: 0.65,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      starHalo.position.y = height * 1.05;
      starHalo.scale.set(0.95, 0.95, 1);
      tg.add(starHalo);
    }

    cityGroup.add(tg);
    return tg;
  }

  // Hero Festive Tree in the Central Square
  buildPineTree(1.05, GROUND_Y, -0.05, 2.65, 0.88, true);

  // Cozy Wooden Winter Market Stalls around the square
  const woodStallMat = new THREE.MeshStandardMaterial({ color: '#4c2c1b', roughness: 0.85 });
  const awningRedMat = new THREE.MeshStandardMaterial({ color: '#8f2222', roughness: 0.72 });
  const awningGreenMat = new THREE.MeshStandardMaterial({ color: '#1f4f36', roughness: 0.72 });

  function buildMarketStall(x, z, rotY, red = true) {
    const sg = new THREE.Group();
    sg.position.set(x, GROUND_Y, z);
    sg.rotation.y = rotY;

    // Wooden counter & back booth
    const counter = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.34, 0.56), woodStallMat);
    counter.position.y = 0.17;
    sg.add(counter);
    for (const px of [-0.44, 0.44]) {
      for (const pz of [-0.24, 0.24]) {
        const p = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.74, 0.05), woodStallMat);
        p.position.set(px, 0.37, pz);
        sg.add(p);
      }
    }
    // Pitched snowy wooden roof
    const roofL = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.05, 0.44), red ? awningRedMat : awningGreenMat);
    roofL.position.set(0, 0.84, 0.16);
    roofL.rotation.x = 0.38;
    sg.add(roofL);
    const roofR = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.05, 0.44), red ? awningRedMat : awningGreenMat);
    roofR.position.set(0, 0.84, -0.16);
    roofR.rotation.x = -0.38;
    sg.add(roofR);
    // Snow cap on stall roof
    const sL = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.045, 0.42), snowMat);
    sL.position.set(0, 0.88, 0.16); sL.rotation.x = 0.38;
    sg.add(sL);
    const sR = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.045, 0.42), snowMat);
    sR.position.set(0, 0.88, -0.16); sR.rotation.x = -0.38;
    sg.add(sR);

    // Warm glowing interior stall bulbs
    for (const lx of [-0.28, 0, 0.28]) {
      const b = new THREE.Mesh(
        new THREE.SphereGeometry(0.032, 6, 6),
        new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 2.3, 0.9) })
      );
      b.position.set(lx, 0.68, 0.15);
      sg.add(b);
    }
    const shalo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color: '#ffb04f',
        transparent: true,
        opacity: 0.48,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    shalo.position.set(0, 0.56, 0.12);
    shalo.scale.set(1.15, 0.9, 1);
    sg.add(shalo);

    cityGroup.add(sg);
  }

  buildMarketStall(-0.15, -1.55, 0.15, true);
  buildMarketStall( 2.35, -0.85, -1.15, false);
  buildMarketStall( 2.45,  1.25, -1.95, true);
  buildMarketStall(-2.55,  0.10,  1.25, false);

  // =========================================================================
  // 7. EUROPEAN ARCHITECTURE BUILDER (Stepped Gables, Dormers, Chimneys, Awnings)
  // =========================================================================
  const chimneySmokes = [];
  const placedBuildings = [];

  // Shared materials per facade style
  const facadeMats = facadeSet.map((f) => new THREE.MeshStandardMaterial({
    map: f.map,
    emissiveMap: f.emissiveMap,
    emissive: '#ffbe62',
    emissiveIntensity: 1.25,
    bumpMap: f.bumpMap,
    bumpScale: 0.045,
    roughness: 0.74,
    metalness: 0.05,
  }));

  const trimStoneMat = new THREE.MeshStandardMaterial({ color: '#cfc4b2', roughness: 0.78 });
  const chimneyMat = new THREE.MeshStandardMaterial({ color: '#4d2b25', roughness: 0.88 });

  // Procedural Vintage Painted European Hanging Shop Sign Textures!
  const shopLabels = ['BÄCKEREI', 'CAFÉ', 'UHREN', 'BÜCHER', 'WEIN', 'KONDITOREI'];
  const shopSignMats = shopLabels.map((txt, idx) => {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 128;
    const ctx = c.getContext('2d');
    const bgCols = ['#2a1812', '#172d24', '#2b141a', '#1b2638', '#332014', '#241a2b'];
    ctx.fillStyle = bgCols[idx % bgCols.length];
    ctx.fillRect(0, 0, 256, 128);
    ctx.strokeStyle = '#d9ae52';
    ctx.lineWidth = 7;
    ctx.strokeRect(8, 8, 240, 112);
    ctx.fillStyle = '#ffe5a8';
    ctx.font = 'bold 34px Georgia, serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(txt, 128, 66);
    const tx = new THREE.CanvasTexture(c);
    tx.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshStandardMaterial({
      map: tx,
      emissiveMap: tx,
      emissive: '#ffcf78',
      emissiveIntensity: 0.72,
      roughness: 0.45,
    });
  });

  // Shared warm window-spill ground glow material (paints cozy tungsten pools onto moonlit snow outside storefronts!)
  const windowSpillMat = new THREE.MeshBasicMaterial({
    map: glowTex,
    color: '#ff9d3b',
    transparent: true,
    opacity: 0.28,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });

  function buildEuropeanHouse({ x, z, w, d, h, rotY, styleIdx, hasSmoke = false, steppedGable = true, shopAwning = false }) {
    const bg = new THREE.Group();
    bg.position.set(x, GROUND_Y, z);
    bg.rotation.y = rotY;

    const fMat = facadeMats[styleIdx % facadeMats.length];

    // Main building body
    const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), fMat);
    body.position.y = h * 0.5;
    body.castShadow = true;
    body.receiveShadow = true;
    bg.add(body);

    // Cornice ledge + snow dusting
    const corn = new THREE.Mesh(new THREE.BoxGeometry(w + 0.08, 0.08, d + 0.08), trimStoneMat);
    corn.position.y = h + 0.02;
    bg.add(corn);

    // Pitched Prism Roof (triangular gable ridge running along Z)
    const roofH = Math.min(0.88, w * 0.58 + 0.18);
    const roofShape = new THREE.Shape();
    roofShape.moveTo(-w * 0.54, 0);
    roofShape.lineTo( w * 0.54, 0);
    roofShape.lineTo(0, roofH);
    roofShape.closePath();

    const roofGeo = new THREE.ExtrudeGeometry(roofShape, { depth: d + 0.12, bevelEnabled: false });
    roofGeo.translate(0, 0, -(d + 0.12) * 0.5);
    const roofMesh = new THREE.Mesh(roofGeo, roofMat);
    roofMesh.position.y = h + 0.04;
    roofMesh.castShadow = true;
    roofMesh.receiveShadow = true;
    bg.add(roofMesh);

    // Thick sculpted snow blanket cap sitting right along both roof slopes!
    const slopeLen = Math.hypot(w * 0.55, roofH);
    const slopeAng = Math.atan2(roofH, w * 0.55);
    for (const side of [-1, 1]) {
      const sCap = new THREE.Mesh(new THREE.BoxGeometry(slopeLen, 0.075, d + 0.16), snowMat);
      sCap.position.set(side * w * 0.275, h + 0.06 + roofH * 0.5 + 0.02, 0);
      sCap.rotation.z = -side * slopeAng;
      bg.add(sCap);
    }

    // Classic Amsterdam/Bruges Stepped Gable front & back facade parapet!
    if (steppedGable) {
      const steps = 4;
      for (let s = 0; s < steps; s++) {
        const sf = s / steps;
        const sw = w * (1.02 - sf * 0.76);
        const sh = (roofH / steps) * 1.15;
        const sy = h + sf * roofH + sh * 0.45;
        for (const gz of [d * 0.5 + 0.02, -d * 0.5 - 0.02]) {
          const stepMesh = new THREE.Mesh(new THREE.BoxGeometry(sw, sh, 0.09), trimStoneMat);
          stepMesh.position.set(0, sy, gz);
          bg.add(stepMesh);
          const stepSnow = new THREE.Mesh(new THREE.BoxGeometry(sw + 0.03, 0.04, 0.11), snowMat);
          stepSnow.position.set(0, sy + sh * 0.5 + 0.02, gz);
          bg.add(stepSnow);
        }
      }
      // Small glowing attic round window in front gable!
      const atticWin = new THREE.Mesh(new THREE.CircleGeometry(0.11, 12), warmWindowMat);
      atticWin.position.set(0, h + roofH * 0.42, d * 0.5 + 0.072);
      bg.add(atticWin);
    } else {
      // Glowing dormer window jutting out from roof slope
      const dorm = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.3, 0.28), trimStoneMat);
      dorm.position.set(w * 0.24, h + roofH * 0.44, 0);
      bg.add(dorm);
      const dWin = new THREE.Mesh(new THREE.PlaneGeometry(0.18, 0.2), warmWindowMat);
      dWin.position.set(w * 0.385, h + roofH * 0.43, 0);
      dWin.rotation.y = Math.PI / 2;
      bg.add(dWin);
      const dSnow = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.06, 0.34), snowMat);
      dSnow.position.set(w * 0.24, h + roofH * 0.44 + 0.16, 0);
      bg.add(dSnow);
    }

    // Ground-floor cozy glowing shop awning + hanging wrought-iron shop sign + warm window light spill onto snow!
    if (shopAwning) {
      const awnMat = (styleIdx % 2 === 0) ? awningRedMat : awningGreenMat;
      const awn = new THREE.Mesh(new THREE.BoxGeometry(w * 0.84, 0.04, 0.34), awnMat);
      awn.position.set(0, 0.62, d * 0.5 + 0.14);
      awn.rotation.x = 0.36;
      bg.add(awn);
      const awnSnow = new THREE.Mesh(new THREE.BoxGeometry(w * 0.82, 0.035, 0.32), snowMat);
      awnSnow.position.set(0, 0.65, d * 0.5 + 0.14);
      awnSnow.rotation.x = 0.36;
      bg.add(awnSnow);

      // Hanging vintage wrought-iron painted wooden shop sign projecting from facade!
      const bracket = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.025, 0.34), darkIronMat);
      bracket.position.set(w * 0.36, 0.86, d * 0.5 + 0.17);
      bg.add(bracket);
      const signBoard = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.17, 0.28), shopSignMats[styleIdx % shopSignMats.length]);
      signBoard.position.set(w * 0.36, 0.75, d * 0.5 + 0.22);
      bg.add(signBoard);
    }

    // Warm tungsten window light spilling out onto the cold moonlit cobblestones & snow in front of house!
    const spill = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.35, 1.15), windowSpillMat);
    spill.rotation.x = -Math.PI / 2;
    spill.position.set(0, 0.018, d * 0.5 + 0.52);
    bg.add(spill);

    // Brick chimney + snow collar
    const chimX = (styleIdx % 2 === 0 ? 1 : -1) * w * 0.26;
    const chimZ = (styleIdx % 3 === 0 ? 1 : -1) * d * 0.22;
    const chimH = roofH * 0.72 + 0.34;
    const chim = new THREE.Mesh(new THREE.BoxGeometry(0.18, chimH, 0.18), chimneyMat);
    chim.position.set(chimX, h + roofH * 0.5 + chimH * 0.28, chimZ);
    bg.add(chim);
    const chimTopY = h + roofH * 0.5 + chimH * 0.78;
    const chimRim = new THREE.Mesh(new THREE.BoxGeometry(0.23, 0.05, 0.23), snowMat);
    chimRim.position.set(chimX, chimTopY, chimZ);
    bg.add(chimRim);

    // Softly rising translucent chimney smoke puffs!
    if (hasSmoke) {
      const worldChim = new THREE.Vector3(chimX, chimTopY + 0.05, chimZ)
        .applyAxisAngle(new THREE.Vector3(0, 1, 0), rotY)
        .add(new THREE.Vector3(x, GROUND_Y, z));
      for (let p = 0; p < 5; p++) {
        const sp = new THREE.Sprite(
          new THREE.SpriteMaterial({
            map: smokeTex,
            color: '#c9d7ee',
            transparent: true,
            opacity: 0.28,
            depthWrite: false,
          })
        );
        cityGroup.add(sp);
        chimneySmokes.push({
          sprite: sp,
          origin: worldChim.clone(),
          offset: p / 5 + rng() * 0.2,
          driftX: 0.25 + rng() * 0.25,
          driftZ: -0.15 + (rng() - 0.5) * 0.3,
        });
      }
    }

    cityGroup.add(bg);
    placedBuildings.push({ x, z, r: Math.hypot(w, d) * 0.52 });
  }

  // Collision check helper before placing buildings
  function canPlaceBuilding(x, z, w, d) {
    const rad = Math.hypot(w, d) * 0.52;
    const distCenter = Math.hypot(x, z);
    if (distCenter + rad > 8.75) return false;
    // Stay clear of canal + quay walkways
    if (distanceToCurveXZ(x, z, canalSamples).dist < CANAL_WIDTH * 0.5 + rad + 0.42) return false;
    // Stay clear of tram track
    if (distanceToCurveXZ(x, z, tramSamples).dist < rad + 0.62) return false;
    // Stay clear of Clock Tower
    if (Math.hypot(x - (-1.85), z - (-1.35)) < rad + 1.25) return false;
    // Stay clear of Central Square core & Festive Tree
    if (Math.hypot(x - 0.8, z - 0.15) < rad + 2.35) return false;
    // Stay clear of Entry Boulevard camera flight corridor (x in [0.25, 2.75], z in [1.4, 9.2])
    if (x > 0.15 - rad && x < 2.85 + rad && z > 1.35 - rad && z < 9.3) return false;
    // Stay clear of Square -> East Canal flight transition corridor (x in [1.6, 4.3], z in [-2.6, 1.5])
    if (x > 1.5 - rad && x < 4.3 + rad && z > -2.6 - rad && z < 1.5 + rad) return false;
    // Overlap check against existing buildings
    for (const b of placedBuildings) {
      if (Math.hypot(x - b.x, z - b.z) < rad + b.r + 0.08) return false;
    }
    return true;
  }

  // --- A. Curated Hero Canal-Side Amsterdam/Bruges Row along the Outer North Bank! ---
  const canalHouseUs = [0.09, 0.16, 0.23, 0.30, 0.37, 0.44, 0.51, 0.58, 0.65, 0.72, 0.79, 0.86, 0.92];
  canalHouseUs.forEach((u, idx) => {
    const p = canalCurve.getPointAt(u);
    const tang = canalCurve.getTangentAt(u).normalize();
    // Normal pointing outward toward the North/outer rim (away from origin)
    const n1 = new THREE.Vector3(-tang.z, 0, tang.x);
    const outN = n1.dot(p) > 0 ? n1 : n1.negate();
    const distFromCenterline = CANAL_WIDTH * 0.5 + 1.12;
    const hx = p.x + outN.x * distFromCenterline;
    const hz = p.z + outN.z * distFromCenterline;
    if (Math.hypot(hx, hz) < 8.45) {
      const w = 0.88 + (idx % 3) * 0.14;
      const d = 1.02 + ((idx + 1) % 2) * 0.16;
      const h = 1.60 + (idx % 4) * 0.34;
      // Face inward toward the frozen canal!
      const rotY = Math.atan2(-outN.x, -outN.z);
      if (canPlaceBuilding(hx, hz, w, d)) {
        buildEuropeanHouse({
          x: hx, z: hz, w, d, h, rotY,
          styleIdx: idx,
          hasSmoke: idx % 3 === 0,
          steppedGable: true,
          shopAwning: idx % 2 === 0,
        });
      }
    }
  });

  // --- B. Curated Entry Boulevard Flanking Townhouses (Right side + Left-West side) ---
  const boulevardSpecs = [
    // East flank of Entry Boulevard (framing the right side of camera as we pass the tram!)
    { x: 3.75, z: 6.45, w: 1.25, d: 1.15, h: 1.85, rotY: -Math.PI / 2, style: 0, smoke: true },
    { x: 3.85, z: 4.95, w: 1.22, d: 1.18, h: 2.25, rotY: -Math.PI / 2, style: 1, smoke: false },
    { x: 3.95, z: 3.45, w: 1.26, d: 1.12, h: 2.05, rotY: -Math.PI / 2, style: 2, smoke: true },
    { x: 4.15, z: 1.95, w: 1.28, d: 1.18, h: 2.30, rotY: -Math.PI * 0.58, style: 3, smoke: false },
    { x: 5.55, z: 4.55, w: 1.35, d: 1.20, h: 1.70, rotY: -Math.PI * 0.65, style: 4, smoke: false },
    { x: 5.65, z: 2.95, w: 1.30, d: 1.22, h: 1.85, rotY: -Math.PI * 0.55, style: 5, smoke: true },
    // West side of Entry Boulevard / Inside tram loop cozy courtyard block
    { x: -2.25, z: 3.85, w: 1.32, d: 1.22, h: 2.15, rotY: Math.PI / 2, style: 3, smoke: true },
    { x: -2.65, z: 2.45, w: 1.20, d: 1.15, h: 1.95, rotY: Math.PI * 0.35, style: 0, smoke: false },
    { x: -2.35, z: 5.15, w: 1.20, d: 1.10, h: 1.75, rotY: Math.PI * 0.62, style: 5, smoke: false },
    // West Outer Avenue framing behind the Clock Tower & West Tram loop
    { x: -6.45, z: 3.65, w: 1.32, d: 1.18, h: 1.95, rotY: Math.PI * 0.45, style: 1, smoke: true },
    { x: -6.55, z: 2.10, w: 1.25, d: 1.18, h: 2.10, rotY: Math.PI * 0.5, style: 2, smoke: false },
    { x: -5.35, z: 0.45, w: 1.28, d: 1.18, h: 2.25, rotY: Math.PI * 0.3, style: 4, smoke: true },
    { x: -3.95, z: -0.95, w: 1.25, d: 1.16, h: 2.35, rotY: Math.PI * 0.2, style: 0, smoke: false },
    { x: -5.45, z: 5.15, w: 1.22, d: 1.15, h: 1.65, rotY: Math.PI * 0.25, style: 3, smoke: false },
    // South-West & South-East perimeter cluster
    { x: -3.65, z: 7.45, w: 1.22, d: 1.10, h: 1.45, rotY: Math.PI * 0.88, style: 2, smoke: false },
    { x: -1.85, z: 7.90, w: 1.18, d: 1.05, h: 1.40, rotY: Math.PI, style: 4, smoke: false },
    { x: 5.25, z: 6.15, w: 1.20, d: 1.12, h: 1.50, rotY: -Math.PI * 0.72, style: 1, smoke: false },
    // Inner South Bank of Frozen Canal (between Square/Clock Tower and Canal!)
    { x: -0.15, z: -2.85, w: 1.12, d: 0.96, h: 1.72, rotY: Math.PI, style: 1, smoke: true },
    { x:  1.40, z: -2.35, w: 1.08, d: 0.96, h: 1.68, rotY: Math.PI * 0.85, style: 5, smoke: false },
    { x: -3.55, z: -2.35, w: 1.14, d: 1.02, h: 1.92, rotY: Math.PI * 1.12, style: 2, smoke: false },
    { x: -5.25, z: -1.10, w: 1.12, d: 1.02, h: 1.78, rotY: Math.PI * 1.25, style: 0, smoke: false },
    // Extra Outer North-West Canal-Bank Amsterdam Row filling the distant frozen-canal backdrop!
    { x: -0.65, z: -7.15, w: 1.08, d: 1.02, h: 1.75, rotY: 0.08, style: 0, smoke: true },
    { x: -2.15, z: -6.95, w: 1.06, d: 1.00, h: 1.88, rotY: 0.25, style: 3, smoke: false },
    { x: -3.65, z: -6.55, w: 1.05, d: 0.98, h: 1.68, rotY: 0.42, style: 1, smoke: true },
    { x: -5.10, z: -5.75, w: 1.04, d: 0.98, h: 1.62, rotY: 0.62, style: 2, smoke: false },
    { x: -6.35, z: -4.55, w: 1.00, d: 0.95, h: 1.52, rotY: 0.82, style: 4, smoke: true },
  ];

  boulevardSpecs.forEach((sp, i) => {
    if (canPlaceBuilding(sp.x, sp.z, sp.w, sp.d)) {
      buildEuropeanHouse({
        x: sp.x, z: sp.z, w: sp.w, d: sp.d, h: sp.h, rotY: sp.rotY,
        styleIdx: sp.style,
        hasSmoke: sp.smoke,
        steppedGable: i % 3 !== 0,
        shopAwning: i % 2 === 0,
      });
    }
  });

  // --- C. Procedural Density Fill for Remaining Outer City Blocks ---
  for (let attempt = 0; attempt < 260; attempt++) {
    const angle = rng() * Math.PI * 2;
    const rad = 3.2 + rng() * 5.0;
    const x = Math.cos(angle) * rad;
    const z = Math.sin(angle) * rad;
    const w = 0.88 + rng() * 0.42;
    const d = 0.85 + rng() * 0.38;
    // Lower roofs near the outer sphere perimeter so nothing ever approaches the curved glass wall!
    const maxH = rad > 6.8 ? 1.55 : 2.15;
    const h = 1.15 + rng() * (maxH - 1.15);
    if (canPlaceBuilding(x, z, w, d)) {
      buildEuropeanHouse({
        x, z, w, d, h,
        rotY: Math.atan2(-x, -z) + (rng() - 0.5) * 0.6,
        styleIdx: Math.floor(rng() * facadeSet.length),
        hasSmoke: chimneySmokes.length < 55 && rng() < 0.25,
        steppedGable: rng() < 0.65,
        shopAwning: rng() < 0.35,
      });
    }
  }

  // --- D. Snow-Laden Evergreen Pine Groves around Perimeter, Canal Corners & Parks ---
  const placedTrees = [{ x: 1.05, z: -0.05, r: 1.0 }];
  for (let attempt = 0; attempt < 180 && placedTrees.length < 32; attempt++) {
    const a = rng() * Math.PI * 2;
    const r = 3.0 + rng() * 5.65;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    const tr = 0.34 + rng() * 0.24;
    if (r + tr > 8.95) continue;
    if (distanceToCurveXZ(x, z, canalSamples).dist < CANAL_WIDTH * 0.5 + tr + 0.35) continue;
    if (distanceToCurveXZ(x, z, tramSamples).dist < tr + 0.55) continue;
    if (Math.hypot(x - 0.8, z - 0.15) < 2.2) continue;
    if (x > 0.2 && x < 2.8 && z > 1.2 && z < 8.8) continue;
    let ok = true;
    for (const b of placedBuildings) if (Math.hypot(x - b.x, z - b.z) < b.r + tr + 0.15) { ok = false; break; }
    for (const t of placedTrees) if (Math.hypot(x - t.x, z - t.z) < t.r + tr + 0.18) { ok = false; break; }
    if (!ok) continue;
    buildPineTree(x, GROUND_Y, z, 0.95 + rng() * 0.95, tr, false);
    placedTrees.push({ x, z, r: tr });
  }

  // =========================================================================
  // 8. VINTAGE WROUGHT-IRON STREETLAMPS & CATENARY FAIRY LIGHT GARLANDS
  // =========================================================================
  const lampCoords = [
    // Entry Boulevard (both sides)
    [2.75, 6.8], [2.75, 4.9], [2.85, 3.0],
    [-0.95, 5.2], [-1.05, 3.1],
    // Central Square
    [-0.55, 1.85], [2.45, 0.2], [0.65, -1.65], [-2.55, -0.45], [-2.5, 1.3],
    // Along Canal Embankments
    [5.6, -2.3], [3.6, -4.4], [0.9, -5.9], [-2.1, -5.85], [-4.9, -4.5], [-6.6, -2.6],
    [4.6, -0.4], [1.9, -2.7], [-0.9, -3.4], [-3.8, -2.9],
    // West Avenue
    [-5.6, 3.2], [-4.2, 5.8],
  ];
  for (const [lx, lz] of lampCoords) {
    if (Math.hypot(lx, lz) < 8.95) {
      addStreetLamp(lx, GROUND_Y, lz, 0.88);
    }
  }

  // Catenary Golden Fairy Light Strings crisscrossing the Entry Boulevard & Square!
  const garlandPairs = [
    [[-1.3, 5.8], [3.1, 5.6]],
    [[-1.3, 4.0], [3.1, 4.2]],
    [[-1.1, 2.3], [3.1, 2.5]],
    [[-1.8, -0.6], [1.05, -0.05]], // Square tree to Clock Tower!
    [[2.4, -0.6], [1.05, -0.05]],
    [[2.4, 1.4], [1.05, -0.05]],
    [[-2.5, 0.5], [1.05, -0.05]],
    [[-0.3, 2.1], [2.5, 1.5]],
    [[-2.4, -0.7], [0.2, -1.7]],
  ];
  const wireMat = new THREE.MeshBasicMaterial({ color: '#1b1815' });
  const bulbGeo = new THREE.SphereGeometry(0.024, 6, 6);
  const bulbGoldMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.3, 1.55, 0.62) });

  for (const [[x0, z0], [x1, z1]] of garlandPairs) {
    const yEnd = GROUND_Y + 1.76;
    const sag = 0.24;
    const pts = [];
    const segN = 10;
    for (let s = 0; s <= segN; s++) {
      const u = s / segN;
      const gx = x0 + (x1 - x0) * u;
      const gz = z0 + (z1 - z0) * u;
      const gy = yEnd - Math.sin(u * Math.PI) * sag;
      pts.push(new THREE.Vector3(gx, gy, gz));
      if (s > 0 && s < segN) {
        const b = new THREE.Mesh(bulbGeo, bulbGoldMat);
        b.position.set(gx, gy - 0.026, gz);
        cityGroup.add(b);
        fairyBulbs.push({ mesh: b, phase: rng() * Math.PI * 2, baseScale: 1.0 });
      }
    }
    const gCurve = new THREE.CatmullRomCurve3(pts);
    cityGroup.add(new THREE.Mesh(new THREE.TubeGeometry(gCurve, 12, 0.0028, 4, false), wireMat));
  }

  // Sculpted 3D Pillowy Snowdrifts tucked naturally along street curbs, plazas & building corners!
  const driftGeo = new THREE.SphereGeometry(1.0, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.55);
  for (let d = 0; d < 42; d++) {
    const ang = rng() * Math.PI * 2;
    const rad = 2.6 + rng() * 6.0;
    const dx = Math.cos(ang) * rad;
    const dz = Math.sin(ang) * rad;
    if (distanceToCurveXZ(dx, dz, canalSamples).dist < CANAL_WIDTH * 0.5 + 0.55) continue;
    if (distanceToCurveXZ(dx, dz, tramSamples).dist < 0.55) continue;
    const sx = 0.32 + rng() * 0.42;
    const sz = 0.28 + rng() * 0.38;
    const sy = 0.07 + rng() * 0.09;
    const drift = new THREE.Mesh(driftGeo, snowMat);
    drift.position.set(dx, GROUND_Y - 0.01, dz);
    drift.scale.set(sx, sy, sz);
    drift.rotation.y = rng() * Math.PI;
    drift.receiveShadow = true;
    cityGroup.add(drift);
  }

  // =========================================================================
  // 9. INTERNAL CITY LIGHTING (Cinema-Balanced Warm Amber Pools + Cool Moonlight Fill!)
  // =========================================================================
  // Central Square Warm Heart Light (sculpts cozy golden warmth without overexposing snow!)
  const squareLight = new THREE.PointLight('#ffa642', 5.2, 13.5, 1.55);
  squareLight.position.set(0.5, GROUND_Y + 2.3, 0.4);
  cityGroup.add(squareLight);

  // Entry Boulevard Warm Light
  const blvdLight = new THREE.PointLight('#ffac4a', 3.6, 10.5, 1.6);
  blvdLight.position.set(1.0, GROUND_Y + 1.85, 4.4);
  cityGroup.add(blvdLight);

  // Frozen Canal Cool-Warm Mixed Shimmer Lights
  const canalLightE = new THREE.PointLight('#ffb962', 3.6, 10.5, 1.55);
  canalLightE.position.set(3.2, GROUND_Y + 1.65, -3.2);
  cityGroup.add(canalLightE);

  const canalLightW = new THREE.PointLight('#84b4ff', 3.2, 11.0, 1.5);
  canalLightW.position.set(-2.5, GROUND_Y + 1.85, -4.3);
  cityGroup.add(canalLightW);

  // Clock Tower Spire Uplight
  const towerLight = new THREE.PointLight('#ffc268', 2.4, 8.5, 1.5);
  towerLight.position.set(-1.3, GROUND_Y + 4.3, -0.7);
  cityGroup.add(towerLight);

  globeGroup.add(cityGroup);

  return {
    cityGroup,
    tramCurve,
    canalCurve,
    update(t, insideFactor = 0) {
      // Enable live mirror Reflector on frozen canal when viewing closely / inside!
      canalReflector.visible = insideFactor > 0.04;

      // Animate clock hands (creeping gracefully toward midnight!)
      const minAngle = -((58.5 + t * 0.05) / 60) * Math.PI * 2;
      const hourAngle = -((11.97 + t * 0.001) / 12) * Math.PI * 2;
      for (const h of clockHands) {
        h.minPivot.rotation.z = minAngle;
        h.hourPivot.rotation.z = hourAngle;
      }

      // Gentle belfry bell swing right as the camera visits the Clock Tower Square (14s-19s)!
      const chimeEnv = Math.exp(-Math.pow((t - 15.8) / 2.6, 2));
      bellPivot.rotation.z = Math.sin(t * 5.2) * 0.34 * chimeEnv;

      // Subtle fairy light twinkle & streetlamp warm breath
      for (let i = 0; i < fairyBulbs.length; i++) {
        const fb = fairyBulbs[i];
        const tw = 0.82 + 0.32 * Math.sin(t * 3.8 + fb.phase);
        fb.mesh.scale.setScalar(fb.baseScale * tw);
      }
      for (let i = 0; i < lampHalos.length; i++) {
        const lh = lampHalos[i];
        const br = 0.94 + 0.08 * Math.sin(t * 2.5 + lh.phase);
        lh.sprite.scale.set(lh.baseScale * br, lh.baseScale * br, 1);
      }

      // Lazy upward drifting chimney smoke puffs
      for (let i = 0; i < chimneySmokes.length; i++) {
        const cs = chimneySmokes[i];
        const life = (t * 0.16 + cs.offset) % 1.0;
        cs.sprite.position.set(
          cs.origin.x + life * cs.driftX + Math.sin(life * 5.0 + i) * 0.06,
          cs.origin.y + life * 1.15,
          cs.origin.z + life * cs.driftZ
        );
        const s = 0.16 + life * 0.54;
        cs.sprite.scale.set(s, s, 1);
        cs.sprite.material.opacity = Math.sin(life * Math.PI) * 0.22;
      }

      // Subtle warm glow swell during the finale pullback (0:24-0:28) so "The whole globe glows on the desk"!
      const finaleSwell = t > 23.5 ? 1.0 + Math.min(1, (t - 23.5) / 3.5) * 0.55 : 1.0;
      squareLight.intensity = 5.2 * finaleSwell;
      blvdLight.intensity = 3.6 * finaleSwell;
      towerLight.intensity = 2.4 * finaleSwell;
    },
  };
}
