import * as THREE from 'three';
import {
  GROUND_Y,
  CANAL_ICE_Y,
  CANAL_WIDTH,
  createRng,
} from './constants.js';
import { createGlowSpriteTexture } from './textures.js';

// Helper: Builds a charming miniature person figurine (coat, scarf, head, hat, arms, legs, optional lantern)
function createMiniaturePerson({ coatColor, scarfColor, hatColor, hasLantern = false, isSkater = false, glowTex }) {
  const g = new THREE.Group();

  const coatMat = new THREE.MeshStandardMaterial({ color: coatColor, roughness: 0.78 });
  const scarfMat = new THREE.MeshStandardMaterial({ color: scarfColor, roughness: 0.85 });
  const skinMat = new THREE.MeshStandardMaterial({ color: '#ecc7a8', roughness: 0.7 });
  const hatMat = new THREE.MeshStandardMaterial({ color: hatColor, roughness: 0.8 });
  const darkMat = new THREE.MeshStandardMaterial({ color: '#1b1c22', roughness: 0.7 });
  const furTrimMat = new THREE.MeshStandardMaterial({ color: '#dde4ef', roughness: 0.92 });

  // Legs + winter boots (animated stride)
  const legGeo = new THREE.CylinderGeometry(0.016, 0.014, 0.14, 6);
  const leftLeg = new THREE.Mesh(legGeo, darkMat);
  leftLeg.position.set(-0.023, 0.07, 0);
  const rightLeg = new THREE.Mesh(legGeo, darkMat);
  rightLeg.position.set(0.023, 0.07, 0);

  const bootGeo = new THREE.BoxGeometry(0.024, 0.026, 0.045);
  const lBoot = new THREE.Mesh(bootGeo, darkMat); lBoot.position.set(0, -0.058, 0.008); leftLeg.add(lBoot);
  const rBoot = new THREE.Mesh(bootGeo, darkMat); rBoot.position.set(0, -0.058, 0.008); rightLeg.add(rBoot);

  if (isSkater) {
    const bladeMat = new THREE.MeshStandardMaterial({ color: '#e4f0ff', metalness: 0.95, roughness: 0.12 });
    const lBlade = new THREE.Mesh(new THREE.BoxGeometry(0.006, 0.012, 0.075), bladeMat);
    lBlade.position.set(0, -0.074, 0.012);
    leftLeg.add(lBlade);
    const rBlade = new THREE.Mesh(new THREE.BoxGeometry(0.006, 0.012, 0.075), bladeMat);
    rBlade.position.set(0, -0.074, 0.012);
    rightLeg.add(rBlade);
  }
  g.add(leftLeg, rightLeg);

  // Flared winter wool coat torso with soft fur hem & sculpted shoulders
  const coat = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.064, 0.19, 10), coatMat);
  coat.position.y = 0.205;
  coat.castShadow = true;
  g.add(coat);

  const coatHem = new THREE.Mesh(new THREE.TorusGeometry(0.062, 0.011, 6, 12), furTrimMat);
  coatHem.rotation.x = Math.PI / 2;
  coatHem.position.y = 0.115;
  g.add(coatHem);

  const shoulders = new THREE.Mesh(new THREE.SphereGeometry(0.044, 10, 8), coatMat);
  shoulders.scale.set(1.22, 0.62, 0.85);
  shoulders.position.y = 0.29;
  g.add(shoulders);

  // Scarf ring + trailing tail!
  const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.014, 6, 12), scarfMat);
  scarf.rotation.x = Math.PI / 2;
  scarf.position.y = 0.305;
  g.add(scarf);

  const scarfTail = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.011, 0.11), scarfMat);
  scarfTail.position.set(0.018, 0.30, -0.06);
  scarfTail.rotation.x = -0.22;
  g.add(scarfTail);

  // Head + cozy winter knitted hat with rolled fur cuff & pom-pom
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.037, 10, 8), skinMat);
  head.position.y = 0.35;
  g.add(head);

  const hatCuff = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.011, 6, 12), furTrimMat);
  hatCuff.rotation.x = Math.PI / 2;
  hatCuff.position.y = 0.372;
  g.add(hatCuff);

  const hat = new THREE.Mesh(new THREE.SphereGeometry(0.036, 10, 8, 0, Math.PI * 2, 0, Math.PI * 0.65), hatMat);
  hat.position.y = 0.372;
  g.add(hat);
  const pom = new THREE.Mesh(new THREE.SphereGeometry(0.015, 6, 6), scarfMat);
  pom.position.y = 0.415;
  g.add(pom);

  // Natural downward-curved winter coat arms with mittens (pivoted at shoulders!)
  const makeArm = (side) => {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.048, 0.285, 0);
    const sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.011, 0.115, 6), coatMat);
    sleeve.position.y = -0.055;
    pivot.add(sleeve);
    const mitten = new THREE.Mesh(new THREE.SphereGeometry(0.014, 6, 6), scarfMat);
    mitten.position.y = -0.115;
    pivot.add(mitten);
    pivot.rotation.z = side * (isSkater ? 0.38 : 0.14);
    pivot.rotation.x = isSkater ? -0.25 : -0.08;
    return pivot;
  };
  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);
  g.add(leftArm, rightArm);

  // Optional tiny glowing golden hand lantern!
  if (hasLantern) {
    rightArm.rotation.x = -0.78;
    const lant = new THREE.Mesh(
      new THREE.SphereGeometry(0.02, 6, 6),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 1.75, 0.68) })
    );
    lant.position.set(0.052, 0.20, 0.088);
    g.add(lant);
    const halo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color: '#ffb450',
        transparent: true,
        opacity: 0.45,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    halo.position.copy(lant.position);
    halo.scale.set(0.28, 0.28, 1);
    g.add(halo);
  }

  return { group: g, leftLeg, rightLeg, leftArm, rightArm, scarfTail };
}

// =========================================================================
// VINTAGE EUROPEAN STREETCAR TRAM BUILDER (Sculpted Clerestory + Pantograph + Headlamp Beam)
// =========================================================================
function createVintageTram(glowTex, isHero = true) {
  const tram = new THREE.Group();

  const crimsonMat = new THREE.MeshStandardMaterial({
    color: '#8f1922',
    roughness: 0.26,
    metalness: 0.28,
    envMapIntensity: 1.3,
  });
  const creamMat = new THREE.MeshStandardMaterial({
    color: '#ebd9b9',
    roughness: 0.36,
    metalness: 0.1,
  });
  const goldTrimMat = new THREE.MeshStandardMaterial({
    color: '#dfb04a',
    metalness: 0.9,
    roughness: 0.22,
  });
  const roofDarkMat = new THREE.MeshStandardMaterial({
    color: '#2d323b',
    roughness: 0.65,
  });
  const snowCapMat = new THREE.MeshStandardMaterial({
    color: '#dce8f8',
    roughness: 0.72,
  });
  const chassisMat = new THREE.MeshStandardMaterial({
    color: '#1b1d22',
    roughness: 0.6,
    metalness: 0.55,
  });
  const windowGlowMat = new THREE.MeshStandardMaterial({
    color: '#ffd88a',
    emissive: '#ff9628',
    emissiveIntensity: 1.18,
    roughness: 0.2,
  });

  // Tram length = 1.65 along +Z (forward), width = 0.48 along X, height ~ 0.76
  const bodyG = new THREE.Group(); // Pivots slightly for suspension rock!
  tram.add(bodyG);

  // Undercarriage bogie + 4 steel wheels
  const under = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.12, 1.38), chassisMat);
  under.position.y = 0.09;
  bodyG.add(under);

  const wheelGeo = new THREE.CylinderGeometry(0.065, 0.065, 0.04, 12);
  for (const wz of [-0.46, 0.46]) {
    for (const wx of [-0.17, 0.17]) {
      const wh = new THREE.Mesh(wheelGeo, chassisMat);
      wh.rotation.z = Math.PI / 2;
      wh.position.set(wx, 0.065, wz);
      bodyG.add(wh);
    }
  }

  // Lower crimson body + rounded front/rear noses
  const lowerBody = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.26, 1.24), crimsonMat);
  lowerBody.position.y = 0.26;
  lowerBody.castShadow = true;
  bodyG.add(lowerBody);

  for (const nz of [-0.62, 0.62]) {
    const nose = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.26, 16), crimsonMat);
    nose.position.set(0, 0.26, nz);
    bodyG.add(nose);
    // Gold bumper trim
    const bump = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.016, 6, 16), goldTrimMat);
    bump.rotation.x = Math.PI / 2;
    bump.position.set(0, 0.16, nz);
    bodyG.add(bump);
  }

  // Gold beltline pinstripe
  const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.495, 0.032, 1.26), goldTrimMat);
  stripe.position.y = 0.39;
  bodyG.add(stripe);

  // Upper glowing window cabin core + crisp cream mullions framing 5 side windows + front/back windshields!
  const cabinGlow = new THREE.Mesh(new THREE.BoxGeometry(0.43, 0.24, 1.18), windowGlowMat);
  cabinGlow.position.y = 0.52;
  bodyG.add(cabinGlow);
  for (const nz of [-0.59, 0.59]) {
    const noseGlow = new THREE.Mesh(new THREE.CylinderGeometry(0.215, 0.215, 0.23, 14), windowGlowMat);
    noseGlow.position.set(0, 0.52, nz);
    bodyG.add(noseGlow);
  }

  // Exterior cream window pillars + front/rear windshield center mullions (crisp vintage streetcar look!)
  for (let i = -3; i <= 3; i++) {
    const pz = i * 0.20;
    for (const px of [-0.235, 0.235]) {
      const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.26, 0.034), creamMat);
      pillar.position.set(px, 0.52, pz);
      bodyG.add(pillar);
    }
  }
  for (const nz of [-0.815, 0.815]) {
    for (const wx of [-0.10, 0.10]) {
      const fMullion = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.25, 0.024), creamMat);
      fMullion.position.set(wx, 0.52, nz);
      bodyG.add(fMullion);
    }
  }
  // Illuminated front destination board ("ALTSTADT · 4") perched above windshield!
  const signCanvas = document.createElement('canvas');
  signCanvas.width = 256; signCanvas.height = 64;
  const sctx = signCanvas.getContext('2d');
  sctx.fillStyle = '#1b1410';
  sctx.fillRect(0, 0, 256, 64);
  sctx.fillStyle = '#ffde8a';
  sctx.font = 'bold 34px Georgia, serif';
  sctx.textAlign = 'center'; sctx.textBaseline = 'middle';
  sctx.fillText('4 · ALTSTADT', 128, 34);
  const signTex = new THREE.CanvasTexture(signCanvas);
  signTex.colorSpace = THREE.SRGBColorSpace;
  const signBox = new THREE.Mesh(
    new THREE.BoxGeometry(0.28, 0.068, 0.04),
    new THREE.MeshStandardMaterial({ map: signTex, emissiveMap: signTex, emissive: '#ffd87a', emissiveIntensity: 1.25 })
  );
  signBox.position.set(0, 0.72, 0.82);
  bodyG.add(signBox);
  // Vintage brass cowcatcher fender guard below front bumper
  const fender = new THREE.Mesh(new THREE.BoxGeometry(0.40, 0.025, 0.14), goldTrimMat);
  fender.position.set(0, 0.075, 0.88);
  fender.rotation.x = 0.22;
  bodyG.add(fender);
  // Tiny dark seated passenger silhouettes peeking just inside the warm glowing windows!
  const silMat = new THREE.MeshBasicMaterial({ color: '#2b1810' });
  for (let i = -2; i <= 2; i++) {
    if (i === 0) continue;
    const ps = new THREE.Mesh(new THREE.SphereGeometry(0.035, 6, 6), silMat);
    ps.position.set((i % 2 === 0 ? -0.17 : 0.17), 0.50, i * 0.21);
    bodyG.add(ps);
  }

  // Upper cream cornice & curved clerestory roof + snow blanket on top!
  const cornice = new THREE.Mesh(new THREE.BoxGeometry(0.50, 0.06, 1.56), creamMat);
  cornice.position.y = 0.66;
  bodyG.add(cornice);

  const mainRoof = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.055, 1.62), roofDarkMat);
  mainRoof.position.y = 0.71;
  bodyG.add(mainRoof);

  // Raised clerestory monitor skylight along roof center with glowing amber transoms
  const clerestory = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.085, 1.16), windowGlowMat);
  clerestory.position.y = 0.77;
  bodyG.add(clerestory);
  const clereCap = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.04, 1.24), roofDarkMat);
  clereCap.position.y = 0.825;
  bodyG.add(clereCap);
  // Snow resting on roof edges & clerestory cap
  const roofSnow = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.032, 1.20), snowCapMat);
  roofSnow.position.y = 0.855;
  bodyG.add(roofSnow);

  // Diamond Brass Pantograph reaching up to overhead catenary wire (y = 1.18!)
  const pantoBase = new THREE.Group();
  pantoBase.position.set(0, 0.85, 0);
  const strutGeo = new THREE.CylinderGeometry(0.008, 0.008, 0.24, 6);
  const s1 = new THREE.Mesh(strutGeo, goldTrimMat); s1.position.set(0, 0.08, -0.07); s1.rotation.x = 0.75;
  const s2 = new THREE.Mesh(strutGeo, goldTrimMat); s2.position.set(0, 0.08,  0.07); s2.rotation.x = -0.75;
  const s3 = new THREE.Mesh(strutGeo, goldTrimMat); s3.position.set(0, 0.24, -0.07); s3.rotation.x = -0.75;
  const s4 = new THREE.Mesh(strutGeo, goldTrimMat); s4.position.set(0, 0.24,  0.07); s4.rotation.x = 0.75;
  const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.015, 0.025), goldTrimMat);
  shoe.position.set(0, 0.33, 0);
  pantoBase.add(s1, s2, s3, s4, shoe);
  bodyG.add(pantoBase);

  // Bright Glowing Front Cyclops Headlamp (+Z nose) + Volumetric Cone + Warm Road Light!
  const lampBezel = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.075, 0.06, 14), goldTrimMat);
  lampBezel.rotation.x = Math.PI / 2;
  lampBezel.position.set(0, 0.29, 0.86);
  bodyG.add(lampBezel);

  const lampLens = new THREE.Mesh(
    new THREE.CircleGeometry(0.058, 14),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(5.0, 4.0, 2.2) })
  );
  lampLens.position.set(0, 0.29, 0.892);
  bodyG.add(lampLens);

  const headHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowTex,
      color: '#ffdf9e',
      transparent: true,
      opacity: 0.85,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  headHalo.position.set(0, 0.29, 0.92);
  headHalo.scale.set(0.85, 0.85, 1);
  bodyG.add(headHalo);

  // Soft volumetric headlamp beam cone with smooth shader falloff (ZERO hard circular cut-off edge!)
  const beamGeo = new THREE.ConeGeometry(0.52, 2.35, 24, 1, true);
  beamGeo.translate(0, -1.175, 0);
  beamGeo.rotateX(-Math.PI / 2);
  const beamMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewDir = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        // vUv.y = 1.0 at lamp apex, 0.0 at far open end -> fade smoothly to 0 before far edge!
        float axial = pow(clamp(vUv.y, 0.0, 1.0), 1.85) * smoothstep(0.0, 0.35, vUv.y);
        float edge = pow(abs(dot(normalize(vNormal), normalize(vViewDir))), 1.4);
        float a = axial * edge * 0.24;
        gl_FragColor = vec4(1.0, 0.82, 0.48, a);
      }
    `,
  });
  const headBeam = new THREE.Mesh(beamGeo, beamMat);
  headBeam.position.set(0, 0.29, 0.89);
  bodyG.add(headBeam);

  // Rear ruby taillights (-Z nose)
  for (const tx of [-0.14, 0.14]) {
    const tail = new THREE.Mesh(
      new THREE.SphereGeometry(0.028, 8, 8),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(3.5, 0.3, 0.2) })
    );
    tail.position.set(tx, 0.27, -0.86);
    bodyG.add(tail);
  }

  // Real PointLight attached to Hero Tram casting moving warm light across cobblestones & snow!
  if (isHero) {
    const headLight = new THREE.PointLight('#ffc468', 3.4, 5.2, 1.6);
    headLight.position.set(0, 0.42, 1.15);
    bodyG.add(headLight);
  }

  return { group: tram, bodyG };
}

export function buildCityLife(globeGroup, tramCurve, canalCurve) {
  const lifeGroup = new THREE.Group();
  const rng = createRng(777);
  const glowTex = createGlowSpriteTexture();

  // =========================================================================
  // 1. TWO ANIMATED VINTAGE TRAMS GLIDING ALONG THE CURVED LOOP
  // =========================================================================
  const heroTram = createVintageTram(glowTex, true);
  const secondTram = createVintageTram(glowTex, false);
  lifeGroup.add(heroTram.group, secondTram.group);

  // =========================================================================
  // 2. 14 ANIMATED ICE SKATERS GLIDING ON THE FROZEN CANAL
  // =========================================================================
  const coatPalette = ['#7d1b26', '#1c4435', '#213654', '#a87424', '#52294a', '#b83c2a', '#2c4c59', '#c9b79c'];
  const scarfPalette = ['#e8c468', '#b82828', '#e8eef5', '#42876b', '#d97a36', '#c94c6e'];
  const hatPalette = ['#23262e', '#6e1d24', '#1d3c2e', '#4d3522', '#263854'];

  const skaters = [];
  const skaterCount = 14;
  const TRAIL_SEGS = 22;

  // Shared shader for frosty white-cyan carved ice-skate blade trails following every skater!
  const trailMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      attribute float aFade;
      varying float vFade;
      void main() {
        vFade = aFade;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vFade;
      void main() {
        vec3 col = mix(vec3(0.55, 0.82, 1.05), vec3(0.92, 0.98, 1.12), vFade);
        gl_FragColor = vec4(col, vFade * vFade * 0.55);
      }
    `,
  });

  for (let i = 0; i < skaterCount; i++) {
    const coat = coatPalette[i % coatPalette.length];
    const scarf = scarfPalette[(i * 2 + 1) % scarfPalette.length];
    const hat = hatPalette[(i * 3) % hatPalette.length];
    const p = createMiniaturePerson({
      coatColor: coat,
      scarfColor: scarf,
      hatColor: hat,
      isSkater: true,
      hasLantern: i === 2 || i === 8,
      glowTex,
    });
    p.group.scale.setScalar(0.92 + rng() * 0.16);
    lifeGroup.add(p.group);

    // Dynamic curved ribbon tracing the skater's past 2.2 seconds of carved ice tracks!
    const tPos = new Float32Array((TRAIL_SEGS + 1) * 2 * 3);
    const tFade = new Float32Array((TRAIL_SEGS + 1) * 2);
    const tIdx = [];
    for (let s = 0; s <= TRAIL_SEGS; s++) {
      const fVal = s / TRAIL_SEGS; // 0 = old faded tail, 1 = crisp right behind skate blades!
      tFade[s * 2] = fVal;
      tFade[s * 2 + 1] = fVal;
      if (s < TRAIL_SEGS) {
        const b = s * 2;
        tIdx.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
      }
    }
    const trailGeo = new THREE.BufferGeometry();
    trailGeo.setAttribute('position', new THREE.BufferAttribute(tPos, 3));
    trailGeo.setAttribute('aFade', new THREE.BufferAttribute(tFade, 1));
    trailGeo.setIndex(tIdx);
    const trailMesh = new THREE.Mesh(trailGeo, trailMat);
    trailMesh.renderOrder = 4;
    trailMesh.frustumCulled = false;
    lifeGroup.add(trailMesh);

    // Distribute skaters along the canal u in [0.14, 0.88] with smooth back-and-forth figure-8 arcs
    const baseU = 0.16 + (i / skaterCount) * 0.68;
    const isSpinner = i === 6; // Graceful spinning figure skater right in center canal!
    skaters.push({
      person: p,
      trailGeo,
      baseU,
      uAmp: isSpinner ? 0.025 : 0.075 + rng() * 0.065,
      latAmp: isSpinner ? 0.18 : 0.35 + rng() * 0.42,
      speed: isSpinner ? 0.55 : 0.34 + rng() * 0.22,
      phase: rng() * Math.PI * 2,
      isSpinner,
      prevPos: new THREE.Vector3(),
      initialized: false,
    });
  }

  // =========================================================================
  // 3. 42 STROLLING & GATHERED MINIATURE TOWNSFOLK (Boulevard, Square, Canal Banks)
  // =========================================================================
  const walkers = [];
  // Curated pedestrian zones (safe off tram tracks & clear of buildings!)
  const walkerPaths = [
    // Entry Boulevard East sidewalk strolling couples
    { a: [2.25, 6.9], b: [2.25, 3.2], speed: 0.09 },
    { a: [2.50, 5.8], b: [2.50, 2.3], speed: 0.07 },
    { a: [2.10, 4.2], b: [2.35, 6.8], speed: 0.08 },
    // Entry Boulevard West sidewalk
    { a: [-1.15, 5.4], b: [-1.25, 2.6], speed: 0.08 },
    { a: [-1.35, 3.8], b: [-1.10, 6.0], speed: 0.07 },
    // Central Lit Square strolling around the festive tree & clock tower!
    { a: [0.05, 1.55], b: [1.95, 1.35], speed: 0.09 },
    { a: [1.95, -0.75], b: [0.35, -1.25], speed: 0.08 },
    { a: [-0.85, -0.35], b: [-0.45, 1.45], speed: 0.075 },
    { a: [1.85, 0.95], b: [2.10, -0.45], speed: 0.08 },
    { a: [-1.25, 0.25], b: [0.25, -0.95], speed: 0.07 },
    // Canal South Promenade walkers watching the skaters!
    { a: [3.2, -1.5], b: [1.6, -2.5], speed: 0.075 },
    { a: [-0.4, -3.1], b: [-2.4, -2.8], speed: 0.07 },
    { a: [5.4, -2.4], b: [3.5, -4.3], speed: 0.065 },
  ];

  // Add walking pedestrians along paths
  for (let i = 0; i < 24; i++) {
    const path = walkerPaths[i % walkerPaths.length];
    const p = createMiniaturePerson({
      coatColor: coatPalette[i % coatPalette.length],
      scarfColor: scarfPalette[(i + 2) % scarfPalette.length],
      hatColor: hatPalette[(i + 1) % hatPalette.length],
      hasLantern: i % 5 === 0,
      isSkater: false,
      glowTex,
    });
    p.group.scale.setScalar(0.86 + rng() * 0.16);
    lifeGroup.add(p.group);
    walkers.push({
      person: p,
      ax: path.a[0] + (rng() - 0.5) * 0.28,
      az: path.a[1] + (rng() - 0.5) * 0.28,
      bx: path.b[0] + (rng() - 0.5) * 0.28,
      bz: path.b[1] + (rng() - 0.5) * 0.28,
      speed: path.speed * (0.85 + rng() * 0.35),
      phase: rng() * Math.PI * 2,
      stationary: false,
    });
  }

  // Add stationary chatting groups admiring the Festive Tree, Market Stalls & Canal Ice!
  const crowdSpots = [
    [0.4, 0.65, 0.8], [0.65, 0.85, 2.3], [1.65, 0.45, -1.1],
    [1.85, 0.25, -2.2], [0.2, -1.05, 0.2], [-0.45, -1.15, -0.4],
    [1.85, -0.65, -0.8], [2.05, 1.05, -2.1], [-2.05, 0.15, 1.2],
    [-1.85, 0.4, 2.4], [0.85, 1.3, 2.8], [1.2, 1.45, -2.8],
    [4.2, -1.2, 0.4], [3.9, -1.4, -0.2], [-0.9, -3.2, 3.0],
    [-1.2, -3.25, 2.7], [2.3, 4.8, -1.5], [2.35, 4.5, -1.9],
  ];
  crowdSpots.forEach(([cx, cz, rotY], idx) => {
    const p = createMiniaturePerson({
      coatColor: coatPalette[(idx + 3) % coatPalette.length],
      scarfColor: scarfPalette[(idx + 4) % scarfPalette.length],
      hatColor: hatPalette[idx % hatPalette.length],
      hasLantern: idx === 1 || idx === 6 || idx === 13,
      isSkater: false,
      glowTex,
    });
    p.group.position.set(cx, GROUND_Y, cz);
    p.group.rotation.y = rotY;
    p.group.scale.setScalar(0.88 + rng() * 0.14);
    lifeGroup.add(p.group);
    walkers.push({ person: p, stationary: true, baseRotY: rotY, phase: idx * 1.1 });
  });

  globeGroup.add(lifeGroup);

  const tmpPos = new THREE.Vector3();
  const tmpTan = new THREE.Vector3();
  const tmpNext = new THREE.Vector3();

  // Compute deterministic skater position on canal curve at time t
  function evalSkaterPos(sk, time, target) {
    const u = THREE.MathUtils.clamp(sk.baseU + Math.sin(time * sk.speed + sk.phase) * sk.uAmp, 0.10, 0.90);
    const p = canalCurve.getPointAt(u);
    const tang = canalCurve.getTangentAt(u).normalize();
    const perp = new THREE.Vector3(-tang.z, 0, tang.x);
    const lat = Math.sin(time * sk.speed * 2.0 + sk.phase * 1.3) * sk.latAmp;
    target.set(
      p.x + perp.x * lat,
      CANAL_ICE_Y + 0.008,
      p.z + perp.z * lat
    );
    return target;
  }

  return {
    lifeGroup,
    update(t) {
      // 1. Update Trams along closed track loop
      // Synced to new 3.5 s glass entry & 20.5 s extended city tour:
      // - At t = 6.8 s: Hero Tram glides FRONT-AND-CENTER down Entry Boulevard (u ≈ 0.16, z ≈ 2.8) right past our camera!
      // - At t = 12.0 s: Second Tram glides smoothly into the Square corner (u ≈ 0.42) as camera tours the West Square & Clock Tower!
      const updateTram = (tramObj, uRaw) => {
        const u = ((uRaw % 1) + 1) % 1;
        const uAhead = (((u - 0.006) % 1) + 1) % 1;
        tramCurve.getPointAt(u, tmpPos);
        tramCurve.getPointAt(uAhead, tmpNext);
        tmpTan.subVectors(tmpNext, tmpPos).normalize();
        tramObj.group.position.set(tmpPos.x, GROUND_Y + 0.02, tmpPos.z);
        tramObj.group.rotation.y = Math.atan2(tmpTan.x, tmpTan.z);
        // Charming vintage streetcar gentle rail sway!
        tramObj.bodyG.rotation.z = Math.sin(t * 6.5 + u * 20) * 0.025;
        tramObj.bodyG.position.y = Math.abs(Math.sin(t * 13.0)) * 0.005;
      };
      updateTram(heroTram, 0.468 - t * 0.045);
      updateTram(secondTram, 0.968 - t * 0.045);

      // 2. Update Ice Skaters + Dynamic Frosty Skate Blade Trails on Frozen Canal!
      const dt = 0.04;
      const trailP = new THREE.Vector3();
      const trailP2 = new THREE.Vector3();
      for (let i = 0; i < skaters.length; i++) {
        const sk = skaters[i];
        evalSkaterPos(sk, t, tmpPos);
        evalSkaterPos(sk, t + dt, tmpNext);
        const velX = tmpNext.x - tmpPos.x;
        const velZ = tmpNext.z - tmpPos.z;

        sk.person.group.position.copy(tmpPos);
        if (sk.isSpinner) {
          // Graceful pirouette spin on the ice!
          sk.person.group.rotation.y = t * 4.2;
          sk.person.group.rotation.z = 0.08 * Math.sin(t * 2.0);
          sk.person.leftArm.rotation.z = 1.25;
          sk.person.rightArm.rotation.z = -1.25;
          sk.person.scarfTail.rotation.y = 0.6;
        } else {
          const heading = Math.atan2(velX, velZ);
          sk.person.group.rotation.y = heading;
          // Lean gracefully into skating glide stride!
          const stride = Math.sin(t * 3.8 + sk.phase);
          sk.person.group.rotation.z = stride * 0.16;
          sk.person.leftLeg.rotation.x = stride * 0.45;
          sk.person.rightLeg.rotation.x = -stride * 0.45;
          sk.person.leftArm.rotation.x = -stride * 0.35;
          sk.person.rightArm.rotation.x = stride * 0.35;
          // Fluttering scarf behind gliding skater
          sk.person.scarfTail.rotation.x = -0.35 + Math.sin(t * 9.0 + sk.phase) * 0.18;
          sk.person.scarfTail.rotation.y = Math.cos(t * 7.0 + sk.phase) * 0.25;
        }

        // Rebuild skater's freshly carved frosty skate trail over the past 2.2 seconds!
        const tArr = sk.trailGeo.attributes.position.array;
        const trailSpan = 2.2;
        for (let s = 0; s <= TRAIL_SEGS; s++) {
          const frac = s / TRAIL_SEGS; // 0 = 2.2s ago, 1 = right now
          const ts = Math.max(0, t - (1.0 - frac) * trailSpan);
          evalSkaterPos(sk, ts, trailP);
          evalSkaterPos(sk, ts + 0.03, trailP2);
          let dx = trailP2.x - trailP.x;
          let dz = trailP2.z - trailP.z;
          const len = Math.hypot(dx, dz) || 1.0;
          dx /= len; dz /= len;
          const px = -dz, pz = dx;
          const halfW = 0.014 + frac * 0.022;
          const yT = CANAL_ICE_Y + 0.011;
          const idx = s * 6;
          tArr[idx]     = trailP.x + px * halfW;
          tArr[idx + 1] = yT;
          tArr[idx + 2] = trailP.z + pz * halfW;
          tArr[idx + 3] = trailP.x - px * halfW;
          tArr[idx + 4] = yT;
          tArr[idx + 5] = trailP.z - pz * halfW;
        }
        sk.trailGeo.attributes.position.needsUpdate = true;
      }

      // 3. Update Strolling & Chatting Miniature Townsfolk
      for (let i = 0; i < walkers.length; i++) {
        const wk = walkers[i];
        if (wk.stationary) {
          // Subtle lively idle sway & chatting nod
          wk.person.group.rotation.y = wk.baseRotY + Math.sin(t * 1.4 + wk.phase) * 0.18;
          wk.person.group.position.y = GROUND_Y + Math.abs(Math.sin(t * 1.8 + wk.phase)) * 0.008;
        } else {
          const pingPong = 0.5 - 0.5 * Math.cos(t * wk.speed * Math.PI * 2 + wk.phase);
          const dir = Math.sin(t * wk.speed * Math.PI * 2 + wk.phase) >= 0 ? 1 : -1;
          const x = wk.ax + (wk.bx - wk.ax) * pingPong;
          const z = wk.az + (wk.bz - wk.az) * pingPong;
          const dx = (wk.bx - wk.ax) * dir;
          const dz = (wk.bz - wk.az) * dir;
          const walkCycle = Math.sin(t * 7.5 + wk.phase);

          wk.person.group.position.set(x, GROUND_Y + Math.abs(walkCycle) * 0.015, z);
          wk.person.group.rotation.y = Math.atan2(dx, dz);
          wk.person.leftLeg.rotation.x = walkCycle * 0.4;
          wk.person.rightLeg.rotation.x = -walkCycle * 0.4;
          wk.person.leftArm.rotation.x = -walkCycle * 0.25;
        }
      }
    },
  };
}
