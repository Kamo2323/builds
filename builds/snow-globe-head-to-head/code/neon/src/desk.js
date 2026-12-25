import * as THREE from 'three';
import { GLOBE_RADIUS, GLOBE_REST_Y, GROUND_Y, createRng } from './constants.js';
import {
  createWalnutWoodTextures,
  createMahoganyTexture,
  createBrassPlaqueTextures,
  createPocketWatchDialTexture,
  createGlowSpriteTexture,
  createFrostedWindowTexture,
  createLeatherBookTexture,
} from './textures.js';

export function buildStudyDesk(scene) {
  const deskGroup = new THREE.Group();
  const walnut = createWalnutWoodTextures();
  const glowTex = createGlowSpriteTexture();

  // 1. Expansive Dark Walnut Desk Tabletop (surface at world y = 0.0)
  const deskGeo = new THREE.BoxGeometry(92, 2.2, 62);
  const deskMat = new THREE.MeshStandardMaterial({
    map: walnut.map,
    roughnessMap: walnut.roughnessMap,
    bumpMap: walnut.bumpMap,
    bumpScale: 0.08,
    roughness: 0.58,
    metalness: 0.06,
    envMapIntensity: 1.15,
  });
  const deskMesh = new THREE.Mesh(deskGeo, deskMat);
  deskMesh.position.set(0, -1.1, 2);
  deskMesh.receiveShadow = true;
  deskGroup.add(deskMesh);

  // Subtle beveled front desk molding strip
  const trimMat = new THREE.MeshStandardMaterial({
    color: '#23140c',
    roughness: 0.35,
    metalness: 0.12,
  });
  const frontTrim = new THREE.Mesh(new THREE.BoxGeometry(92, 0.45, 0.5), trimMat);
  frontTrim.position.set(0, -0.22, 33.15);
  deskGroup.add(frontTrim);

  // Soft warm caustic / radiant pool on the walnut desk right beneath the snow globe
  const causticMat = new THREE.MeshBasicMaterial({
    map: glowTex,
    color: '#ffbe66',
    transparent: true,
    opacity: 0.34,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const deskGlowPool = new THREE.Mesh(new THREE.PlaneGeometry(34, 34), causticMat);
  deskGlowPool.rotation.x = -Math.PI / 2;
  deskGlowPool.position.set(0, 0.015, 0);
  deskGroup.add(deskGlowPool);

  // Soft ambient occlusion shadow disc directly under the pedestal foot
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = 256; shadowCanvas.height = 256;
  const sctx = shadowCanvas.getContext('2d');
  const sg = sctx.createRadialGradient(128, 128, 35, 128, 128, 124);
  sg.addColorStop(0, 'rgba(0,0,0,0.88)');
  sg.addColorStop(0.68, 'rgba(0,0,0,0.58)');
  sg.addColorStop(1, 'rgba(0,0,0,0.0)');
  sctx.fillStyle = sg;
  sctx.fillRect(0, 0, 256, 256);
  const shadowTex = new THREE.CanvasTexture(shadowCanvas);
  const pedestalShadow = new THREE.Mesh(
    new THREE.PlaneGeometry(25, 25),
    new THREE.MeshBasicMaterial({
      map: shadowTex,
      transparent: true,
      opacity: 0.92,
      depthWrite: false,
    })
  );
  pedestalShadow.rotation.x = -Math.PI / 2;
  pedestalShadow.position.set(0, 0.01, 0);
  deskGroup.add(pedestalShadow);

  // Shared antique brass material for desk props
  const brassMat = new THREE.MeshStandardMaterial({
    color: '#d4a64c',
    metalness: 0.88,
    roughness: 0.24,
    envMapIntensity: 1.5,
  });
  const darkBrassMat = new THREE.MeshStandardMaterial({
    color: '#7c5d26',
    metalness: 0.82,
    roughness: 0.36,
    envMapIntensity: 1.2,
  });

  // 2. Left Desk Props: Stacked Antique Leather Books + Silk Ribbon + Fountain Pen
  const booksGroup = new THREE.Group();
  booksGroup.position.set(-18.2, 0, 4.6);
  booksGroup.rotation.y = 0.28;

  const makeBook = (w, h, d, coverColor, goldSpine = true) => {
    const g = new THREE.Group();
    const coverTex = createLeatherBookTexture(coverColor);
    const coverMat = new THREE.MeshStandardMaterial({
      map: coverTex,
      roughness: 0.62,
      metalness: 0.12,
    });
    const pageMat = new THREE.MeshStandardMaterial({
      color: '#dfd2b5',
      roughness: 0.88,
    });
    // Pages block slightly inset
    const pages = new THREE.Mesh(new THREE.BoxGeometry(w - 0.35, h - 0.22, d - 0.3), pageMat);
    pages.position.set(0.1, 0, 0);
    pages.castShadow = true; pages.receiveShadow = true;
    g.add(pages);
    // Top & bottom covers
    const topCover = new THREE.Mesh(new THREE.BoxGeometry(w, 0.14, d), coverMat);
    topCover.position.y = h / 2 - 0.07;
    topCover.castShadow = true; topCover.receiveShadow = true;
    g.add(topCover);
    const botCover = new THREE.Mesh(new THREE.BoxGeometry(w, 0.14, d), coverMat);
    botCover.position.y = -h / 2 + 0.07;
    botCover.castShadow = true; botCover.receiveShadow = true;
    g.add(botCover);
    // Rounded spine
    const spine = new THREE.Mesh(
      new THREE.CylinderGeometry(h / 2, h / 2, d, 14, 1, false, Math.PI, Math.PI),
      coverMat
    );
    spine.rotation.x = Math.PI / 2;
    spine.position.x = -w / 2;
    spine.castShadow = true;
    g.add(spine);
    if (goldSpine) {
      for (let b = -2; b <= 2; b++) {
        const band = new THREE.Mesh(
          new THREE.CylinderGeometry(h / 2 + 0.03, h / 2 + 0.03, 0.14, 14, 1, false, Math.PI, Math.PI),
          brassMat
        );
        band.rotation.x = Math.PI / 2;
        band.position.set(-w / 2, 0, b * (d * 0.18));
        g.add(band);
      }
    }
    return g;
  };

  const book1 = makeBook(9.2, 1.85, 13.0, '#3a161a');
  book1.position.y = 0.925;
  booksGroup.add(book1);

  const book2 = makeBook(8.2, 1.45, 11.6, '#182b22');
  book2.position.set(0.4, 1.85 + 0.725, -0.4);
  book2.rotation.y = -0.14;
  booksGroup.add(book2);

  // Brass fountain pen resting beside the books
  const penGroup = new THREE.Group();
  penGroup.position.set(-12.5, 0.28, 12.2);
  penGroup.rotation.y = -0.58;
  const barrelMat = new THREE.MeshStandardMaterial({ color: '#141418', roughness: 0.2, metalness: 0.3 });
  const penBarrel = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.16, 6.2, 14), barrelMat);
  penBarrel.rotation.z = Math.PI / 2;
  penBarrel.castShadow = true;
  penGroup.add(penBarrel);
  const penRing = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.25, 14), brassMat);
  penRing.rotation.z = Math.PI / 2;
  penRing.position.x = 0.8;
  penGroup.add(penRing);
  const penNib = new THREE.Mesh(new THREE.ConeGeometry(0.16, 1.05, 8), brassMat);
  penNib.rotation.z = -Math.PI / 2;
  penNib.position.x = 3.55;
  penGroup.add(penNib);
  deskGroup.add(penGroup);
  deskGroup.add(booksGroup);

  // 3. Right Foreground Prop: Antique Brass Pocket Watch with Curling Chain & Ticking Hand
  const watchGroup = new THREE.Group();
  watchGroup.position.set(19.0, 0.36, 10.6);
  watchGroup.rotation.y = -0.46;

  const watchCase = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.0, 0.65, 32), brassMat);
  watchCase.castShadow = true; watchCase.receiveShadow = true;
  watchGroup.add(watchCase);

  const watchRim = new THREE.Mesh(new THREE.TorusGeometry(1.96, 0.16, 12, 32), brassMat);
  watchRim.rotation.x = Math.PI / 2;
  watchRim.position.y = 0.32;
  watchGroup.add(watchRim);

  const dialTex = createPocketWatchDialTexture();
  const watchDial = new THREE.Mesh(
    new THREE.CircleGeometry(1.85, 32),
    new THREE.MeshStandardMaterial({ map: dialTex, roughness: 0.28, metalness: 0.08 })
  );
  watchDial.rotation.x = -Math.PI / 2;
  watchDial.position.y = 0.34;
  watchGroup.add(watchDial);

  // Animated ticking second hand
  const watchSecondHand = new THREE.Mesh(
    new THREE.BoxGeometry(0.05, 0.03, 1.35),
    new THREE.MeshStandardMaterial({ color: '#7a1c1c', roughness: 0.3 })
  );
  watchSecondHand.position.set(0, 0.37, -0.45);
  const watchHandPivot = new THREE.Group();
  watchHandPivot.add(watchSecondHand);
  watchGroup.add(watchHandPivot);

  // Crown & bow ring
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.5, 12), brassMat);
  crown.rotation.x = Math.PI / 2;
  crown.position.set(0, 0.1, -2.25);
  watchGroup.add(crown);
  const bow = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.08, 10, 20), brassMat);
  bow.rotation.x = Math.PI / 2;
  bow.position.set(0, 0.1, -2.65);
  watchGroup.add(bow);

  // Open hinged brass lid propped gently open (clean framing at 0:00 and 0:26!)
  const lidPivot = new THREE.Group();
  lidPivot.position.set(-2.0, 0.28, 0);
  lidPivot.rotation.z = 2.42;
  const lidDisk = new THREE.Mesh(new THREE.CylinderGeometry(2.02, 2.02, 0.12, 28), brassMat);
  lidDisk.position.set(2.0, 0, 0);
  lidDisk.castShadow = true;
  lidPivot.add(lidDisk);
  watchGroup.add(lidPivot);

  // Fine curving gold watch chain draped across desk
  const chainCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0.08, -2.9),
    new THREE.Vector3(1.6, 0.08, -4.4),
    new THREE.Vector3(4.2, 0.08, -3.2),
    new THREE.Vector3(5.6, 0.08, -0.6),
    new THREE.Vector3(4.3, 0.08, 2.4),
  ]);
  const chainMesh = new THREE.Mesh(new THREE.TubeGeometry(chainCurve, 40, 0.09, 8, false), darkBrassMat);
  chainMesh.castShadow = true;
  watchGroup.add(chainMesh);
  deskGroup.add(watchGroup);

  // 4. Right Midground: Parchment Letter with Crimson Wax Seal + Wire Spectacles
  const letterGroup = new THREE.Group();
  letterGroup.position.set(17.8, 0.04, -3.2);
  letterGroup.rotation.y = 0.22;
  const parchment = new THREE.Mesh(
    new THREE.BoxGeometry(8.5, 0.07, 11.2),
    new THREE.MeshStandardMaterial({ color: '#d7c6a2', roughness: 0.9 })
  );
  parchment.receiveShadow = true;
  letterGroup.add(parchment);
  const waxSeal = new THREE.Mesh(
    new THREE.CylinderGeometry(0.68, 0.72, 0.12, 18),
    new THREE.MeshStandardMaterial({ color: '#7d181e', roughness: 0.32, metalness: 0.08 })
  );
  waxSeal.position.set(1.8, 0.08, 3.0);
  letterGroup.add(waxSeal);

  // Antique round wire spectacles resting on corner of parchment
  const specs = new THREE.Group();
  specs.position.set(-1.1, 0.18, -1.2);
  specs.rotation.y = -0.35;
  const glassLensMat = new THREE.MeshPhysicalMaterial({
    color: '#d8e8ff',
    transparent: true,
    opacity: 0.25,
    roughness: 0.08,
    metalness: 0.1,
  });
  for (const sx of [-1.25, 1.25]) {
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.95, 0.06, 8, 24), brassMat);
    rim.rotation.x = Math.PI / 2;
    rim.position.x = sx;
    specs.add(rim);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(0.92, 20), glassLensMat);
    lens.rotation.x = -Math.PI / 2;
    lens.position.x = sx;
    specs.add(lens);
  }
  const bridge = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.05, 8, 12, Math.PI), brassMat);
  bridge.position.set(0, 0.02, -0.05);
  specs.add(bridge);
  for (const sx of [-2.2, 2.2]) {
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 4.2, 8), brassMat);
    arm.rotation.x = Math.PI / 2;
    arm.position.set(sx, 0, -2.1);
    specs.add(arm);
  }
  letterGroup.add(specs);
  deskGroup.add(letterGroup);

  // 5. Left-Rear Vintage Banker's Lamp (warm atmospheric key source silhouette!)
  const lampGroup = new THREE.Group();
  lampGroup.position.set(-25.5, 0, -13.5);
  lampGroup.rotation.y = 0.55;
  const lampBase = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 3.1, 0.8, 24), darkBrassMat);
  lampBase.position.y = 0.4;
  lampGroup.add(lampBase);
  const lampStem = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.48, 15.5, 16), brassMat);
  lampStem.position.y = 8.2;
  lampGroup.add(lampStem);
  // Classic emerald green cased-glass banker's shade with sculpted end-caps & brass rim!
  const shadeMat = new THREE.MeshStandardMaterial({
    color: '#0e4c2e',
    emissive: '#165232',
    emissiveIntensity: 0.55,
    roughness: 0.18,
    metalness: 0.12,
    side: THREE.DoubleSide,
  });
  const shade = new THREE.Mesh(
    new THREE.CylinderGeometry(2.55, 2.55, 7.2, 24, 1, true, -Math.PI * 0.12, Math.PI * 1.12),
    shadeMat
  );
  shade.rotation.z = Math.PI / 2;
  shade.position.set(1.4, 15.6, 0);
  lampGroup.add(shade);
  // Brass end caps closing the banker's shade cleanly
  for (const sx of [-2.2, 5.0]) {
    const cap = new THREE.Mesh(
      new THREE.CircleGeometry(2.55, 20, 0, Math.PI * 1.12),
      darkBrassMat
    );
    cap.rotation.y = sx < 0 ? -Math.PI / 2 : Math.PI / 2;
    cap.position.set(sx, 15.6, 0);
    lampGroup.add(cap);
  }
  // Warm glowing filament bulb tucked softly under shade
  const bulbMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.62, 16, 16),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.8, 1.85, 0.75) })
  );
  bulbMesh.position.set(1.4, 14.7, 0.35);
  lampGroup.add(bulbMesh);
  const lampHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowTex,
      color: '#ffae4d',
      transparent: true,
      opacity: 0.42,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  lampHalo.position.set(1.4, 14.5, 0.5);
  lampHalo.scale.set(13, 13, 1);
  lampGroup.add(lampHalo);
  deskGroup.add(lampGroup);

  // 6. Far-Right Background Flickering Brass Candlestick (sculpted teardrop flame + melted wax drips!)
  const candleGroup = new THREE.Group();
  candleGroup.position.set(22.5, 0, -18.5);
  const holder = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.85, 0.9, 24), brassMat);
  holder.position.y = 0.45;
  candleGroup.add(holder);
  const dripDish = new THREE.Mesh(new THREE.TorusGeometry(1.3, 0.14, 10, 24), brassMat);
  dripDish.rotation.x = Math.PI / 2;
  dripDish.position.y = 0.92;
  candleGroup.add(dripDish);
  const waxMat = new THREE.MeshStandardMaterial({ color: '#e6d8ba', roughness: 0.68 });
  const waxStick = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.70, 6.2, 18), waxMat);
  waxStick.position.y = 3.9;
  candleGroup.add(waxStick);
  // Organic melted wax drips & dark charred wick
  const waxRim = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.12, 8, 18), waxMat);
  waxRim.rotation.x = Math.PI / 2;
  waxRim.position.y = 6.95;
  candleGroup.add(waxRim);
  const wick = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.25, 6), new THREE.MeshBasicMaterial({ color: '#1b1410' }));
  wick.position.y = 7.12;
  candleGroup.add(wick);
  const flameProfile = [
    new THREE.Vector2(0.0, 0.0),
    new THREE.Vector2(0.24, 0.22),
    new THREE.Vector2(0.26, 0.48),
    new THREE.Vector2(0.14, 0.85),
    new THREE.Vector2(0.0, 1.18),
  ];
  const flameMesh = new THREE.Mesh(
    new THREE.LatheGeometry(flameProfile, 14),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 2.1, 0.72) })
  );
  flameMesh.position.y = 7.16;
  candleGroup.add(flameMesh);
  const candleHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: glowTex,
      color: '#ff9d3b',
      transparent: true,
      opacity: 0.48,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  candleHalo.position.y = 7.6;
  candleHalo.scale.set(9.5, 9.5, 1);
  candleGroup.add(candleHalo);
  deskGroup.add(candleGroup);

  // 7. Moody Midnight Study Backdrop: Dark Paneled Wall, Distant Bookshelf Silhouette & Moonlit Frosted Window
  const backWallMat = new THREE.MeshStandardMaterial({
    color: '#090d18',
    roughness: 0.88,
    metalness: 0.05,
  });
  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(130, 68), backWallMat);
  backWall.position.set(0, 26, -34);
  deskGroup.add(backWall);

  // Subtle vertical dark wood pilasters on background wall
  const pilasterMat = new THREE.MeshStandardMaterial({ color: '#110d0c', roughness: 0.72 });
  for (let px = -42; px <= 42; px += 14) {
    const pil = new THREE.Mesh(new THREE.BoxGeometry(1.1, 64, 1.2), pilasterMat);
    pil.position.set(px, 26, -33.4);
    deskGroup.add(pil);
  }

  // Distant moonlit frosted winter window on the upper-right back wall with dark oak mullions!
  const frostWinTex = createFrostedWindowTexture();
  const winGroup = new THREE.Group();
  winGroup.position.set(22, 23, -33.2);
  const winGlass = new THREE.Mesh(
    new THREE.PlaneGeometry(15.6, 20.4),
    new THREE.MeshBasicMaterial({ map: frostWinTex, color: '#c4dcff' })
  );
  winGroup.add(winGlass);
  const frameMat = new THREE.MeshStandardMaterial({ color: '#140f0d', roughness: 0.75 });
  // Outer window casing + cross mullions
  const frameBars = [
    [0, 10.3, 16.8, 0.85], [0, -10.3, 16.8, 0.85],
    [-8.0, 0, 0.85, 21.4], [8.0, 0, 0.85, 21.4],
    [0, 0.4, 15.6, 0.52], [-0.2, 0, 0.52, 20.4],
  ];
  for (const [fx, fy, fw, fh] of frameBars) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(fw, fh, 0.8), frameMat);
    bar.position.set(fx, fy, 0.3);
    winGroup.add(bar);
  }
  deskGroup.add(winGroup);

  // Ambient floating warm dust motes drifting softly in the lamp beam over the desk
  const rng = createRng(1919);
  const dustCount = 160;
  const dustPos = new Float32Array(dustCount * 3);
  const dustPhase = new Float32Array(dustCount);
  for (let i = 0; i < dustCount; i++) {
    let x, y, z;
    // Keep dust motes outside the snow globe sphere!
    do {
      x = (rng() - 0.5) * 52;
      y = 1.0 + rng() * 22;
      z = -20 + rng() * 44;
    } while (Math.hypot(x, y - GLOBE_REST_Y, z) < GLOBE_RADIUS + 2.5);
    dustPos[i * 3] = x;
    dustPos[i * 3 + 1] = y;
    dustPos[i * 3 + 2] = z;
    dustPhase[i] = rng() * Math.PI * 2;
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    map: glowTex,
    color: '#ffd99e',
    size: 0.42,
    transparent: true,
    opacity: 0.34,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  deskGroup.add(dustPoints);

  scene.add(deskGroup);

  return {
    deskGroup,
    update(t, globeMotion) {
      // Pocket watch ticking hand (1 tick per second with crisp mechanical snap)
      const secTick = Math.floor(t) + Math.pow(t % 1, 8);
      watchHandPivot.rotation.y = -(secTick / 60) * Math.PI * 2;

      // Subtle candle flame flicker
      const flick = 1.0 + Math.sin(t * 11.3) * 0.08 + Math.sin(t * 23.7) * 0.05;
      flameMesh.scale.set(1, flick, 1);
      candleHalo.scale.set(9.2 * flick, 9.2 * flick, 1);

      // Desk caustic glow & pedestal shadow respond naturally when the globe lifts during 0:06-0:09!
      const lift = globeMotion.liftEnv;
      const sx = globeMotion.pos.x;
      const sz = globeMotion.pos.z;
      pedestalShadow.position.set(sx, 0.01, sz);
      pedestalShadow.scale.setScalar(1.0 + lift * 0.24);
      pedestalShadow.material.opacity = 0.92 * (1.0 - lift * 0.42);

      deskGlowPool.position.set(sx, 0.015, sz);
      // Warm glow intensifies slightly during the climax & finale glow!
      const finaleGlow = t > 24.5 ? 1.0 + Math.min(1, (t - 24.5) / 2.5) * 0.35 : 1.0;
      deskGlowPool.material.opacity = (0.34 + lift * 0.14) * finaleGlow;
      deskGlowPool.scale.setScalar(1.0 + lift * 0.18);

      // Gentle lazy drift for room dust motes
      const posArr = dustGeo.attributes.position.array;
      for (let i = 0; i < dustCount; i++) {
        const ph = dustPhase[i];
        posArr[i * 3 + 1] += Math.sin(t * 0.4 + ph) * 0.0025;
      }
      dustGeo.attributes.position.needsUpdate = true;
    },
  };
}

// Ornate Turned Mahogany & Engraved Antique Brass Pedestal Base (child of globeGroup!)
export function buildGlobePedestal(globeGroup) {
  const pedestalGroup = new THREE.Group();
  const mahoganyTex = createMahoganyTexture();
  const plaqueTex = createBrassPlaqueTextures();

  const mahoganyMat = new THREE.MeshStandardMaterial({
    map: mahoganyTex,
    roughness: 0.26,
    metalness: 0.08,
    envMapIntensity: 1.25,
  });
  const brassMat = new THREE.MeshStandardMaterial({
    color: '#d9ac50',
    metalness: 0.9,
    roughness: 0.22,
    envMapIntensity: 1.6,
  });
  const velvetMat = new THREE.MeshStandardMaterial({
    color: '#2d0c12',
    roughness: 0.95,
    metalness: 0.0,
  });

  // 1. Turned Mahogany Pedestal Body via LatheGeometry (y from -7.18 up to -3.35)
  const woodProfile = [
    new THREE.Vector2(0.0, -7.18),
    new THREE.Vector2(10.55, -7.18),
    new THREE.Vector2(10.65, -6.92),
    new THREE.Vector2(10.45, -6.62),
    new THREE.Vector2(9.95, -6.38),
    new THREE.Vector2(9.75, -6.05),
    new THREE.Vector2(9.28, -5.65),
    new THREE.Vector2(9.18, -4.55),
    new THREE.Vector2(9.42, -4.15),
    new THREE.Vector2(9.72, -3.72),
    new THREE.Vector2(9.62, -3.38),
    new THREE.Vector2(8.8, -3.38),
  ];
  const woodMesh = new THREE.Mesh(new THREE.LatheGeometry(woodProfile, 72), mahoganyMat);
  woodMesh.castShadow = true;
  woodMesh.receiveShadow = true;
  pedestalGroup.add(woodMesh);

  // Crimson velvet felt pad at very bottom
  const feltPad = new THREE.Mesh(new THREE.CylinderGeometry(10.4, 10.4, 0.06, 48), velvetMat);
  feltPad.position.y = -7.17;
  pedestalGroup.add(feltPad);

  // 2. Stepped Turned Antique Brass Collar clasping the glass dome (y = -3.45 to -2.36)
  const brassProfile = [
    new THREE.Vector2(9.55, -3.44),
    new THREE.Vector2(9.88, -3.32),
    new THREE.Vector2(9.94, -3.12),
    new THREE.Vector2(9.74, -2.92),
    new THREE.Vector2(9.85, -2.62),
    new THREE.Vector2(9.74, -2.42),
    new THREE.Vector2(9.52, -2.38),
    new THREE.Vector2(9.28, -2.55),
  ];
  const brassCollar = new THREE.Mesh(new THREE.LatheGeometry(brassProfile, 72), brassMat);
  brassCollar.castShadow = true;
  pedestalGroup.add(brassCollar);

  // Lower brass decorative trim torus around foot
  const lowerRing = new THREE.Mesh(new THREE.TorusGeometry(10.05, 0.14, 14, 72), brassMat);
  lowerRing.rotation.x = Math.PI / 2;
  lowerRing.position.y = -6.38;
  pedestalGroup.add(lowerRing);

  // Decorative miniature brass studs around upper collar
  const studGeo = new THREE.SphereGeometry(0.11, 10, 10);
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2;
    const stud = new THREE.Mesh(studGeo, brassMat);
    stud.position.set(Math.sin(a) * 9.86, -3.12, Math.cos(a) * 9.86);
    pedestalGroup.add(stud);
  }

  // 3. Curved Engraved Antique Brass Plaque on Front of Pedestal ("WINTERSTADT · ANNO MDCCCXCIV")
  const plaqueGeo = new THREE.CylinderGeometry(9.35, 9.35, 1.25, 32, 1, true, -0.34, 0.68);
  const plaqueMat = new THREE.MeshStandardMaterial({
    map: plaqueTex.map,
    bumpMap: plaqueTex.bumpMap,
    bumpScale: 0.06,
    metalness: 0.85,
    roughness: 0.28,
    envMapIntensity: 1.45,
  });
  const plaqueMesh = new THREE.Mesh(plaqueGeo, plaqueMat);
  plaqueMesh.position.y = -5.1;
  pedestalGroup.add(plaqueMesh);

  // Subtle recessed dark bezel framing the plaque
  const plaqueFrame = new THREE.Mesh(
    new THREE.CylinderGeometry(9.31, 9.31, 1.38, 32, 1, true, -0.36, 0.72),
    new THREE.MeshStandardMaterial({ color: '#453010', metalness: 0.85, roughness: 0.35 })
  );
  plaqueFrame.position.y = -5.1;
  pedestalGroup.add(plaqueFrame);

  // Opaque solid bottom backing disk inside the mahogany pedestal — cleanly BELOW the recessed canal trough!
  const innerFloor = new THREE.Mesh(
    new THREE.CylinderGeometry(9.55, 9.35, 0.8, 64),
    new THREE.MeshStandardMaterial({ color: '#0d1320', roughness: 0.9 })
  );
  innerFloor.position.y = GROUND_Y - 1.25; // Top sits at -3.25, safely below CANAL_ICE_Y (-2.62) & trough (-2.78)!
  pedestalGroup.add(innerFloor);

  globeGroup.add(pedestalGroup);
  return pedestalGroup;
}
