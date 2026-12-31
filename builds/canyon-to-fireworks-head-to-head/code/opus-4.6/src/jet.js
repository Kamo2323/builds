// Fighter jet geometry builder - twin engine design
// No downloaded aircraft. Built entirely in code.
import * as THREE from 'three';

export function createJet() {
  const group = new THREE.Group();

  // Material palette
  const bodyMat = new THREE.MeshStandardMaterial({
    color: 0xa0a0a0,
    metalness: 0.8,
    roughness: 0.3,
  });
  const darkMat = new THREE.MeshStandardMaterial({
    color: 0x555555,
    metalness: 0.85,
    roughness: 0.25,
  });
  const canopyMat = new THREE.MeshPhysicalMaterial({
    color: 0x334455,
    metalness: 0.1,
    roughness: 0.05,
    transmission: 0.4,
    thickness: 0.02,
    clearcoat: 1.0,
    clearcoatRoughness: 0.05,
    ior: 1.5,
  });
  const nozzleMat = new THREE.MeshStandardMaterial({
    color: 0x555555,
    metalness: 0.95,
    roughness: 0.3,
    emissive: 0x221100,
    emissiveIntensity: 0.3,
  });
  const exhaustMat = new THREE.MeshStandardMaterial({
    color: 0xff6633,
    emissive: 0xff4400,
    emissiveIntensity: 2.0,
    transparent: true,
    opacity: 0.9,
  });

  // Fuselage - shaped from a cylinder with custom profile
  const fuselageLength = 16;
  const fuselageRadius = 0.9;
  const fuselageSegs = 32;
  const fuselageGeo = new THREE.CylinderGeometry(
    fuselageRadius * 0.3, // nose tip
    fuselageRadius,       // tail
    fuselageLength,
    fuselageSegs,
    24,
    false
  );

  // Reshape fuselage: flatten bottom, taper nose, widen mid-section
  const pos = fuselageGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i); // along length
    let z = pos.getZ(i);

    const t = (y + fuselageLength/2) / fuselageLength; // 0=nose, 1=tail

    // Cross-section shaping: slightly oval, flatter on bottom
    const r = Math.sqrt(x*x + z*z);
    if (r > 0.001) {
      const angle = Math.atan2(z, x);
      // Flatten bottom
      let scaleZ = z < 0 ? 0.7 : 1.0;
      // Widen slightly
      let scaleX = 1.1;

      // Nose taper
      const noseTaper = t < 0.15 ? Math.pow(t / 0.15, 0.6) : 1.0;
      // Mid-body bulge
      const midBulge = 1.0 + 0.15 * Math.sin(t * Math.PI);
      // Tail narrowing for engine bay
      const tailTaper = t > 0.7 ? 1.0 - 0.15 * ((t - 0.7) / 0.3) : 1.0;

      const scale = noseTaper * midBulge * tailTaper;
      x *= scaleX * scale;
      z *= scaleZ * scale;
    }

    pos.setXYZ(i, x, y, z);
  }
  fuselageGeo.computeVertexNormals();

  // Rotate so Y is up and jet points along -Z
  fuselageGeo.rotateX(Math.PI / 2);

  const fuselage = new THREE.Mesh(fuselageGeo, bodyMat);
  group.add(fuselage);

  // Wings - delta shape
  const wingShape = new THREE.Shape();
  wingShape.moveTo(0, 0);       // root leading edge
  wingShape.lineTo(6.5, -1.5);  // tip leading edge (swept)
  wingShape.lineTo(6.5, -2.0);  // tip trailing edge
  wingShape.lineTo(0, -4.5);    // root trailing edge
  wingShape.lineTo(0, 0);

  const wingExtrudeSettings = {
    depth: 0.08,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.03,
    bevelSegments: 2,
  };

  const wingGeo = new THREE.ExtrudeGeometry(wingShape, wingExtrudeSettings);

  // Right wing
  const rightWing = new THREE.Mesh(wingGeo, bodyMat);
  rightWing.position.set(0.3, -0.1, 1.5);
  rightWing.rotation.x = -Math.PI / 2;
  rightWing.rotation.z = -0.02; // slight dihedral
  group.add(rightWing);

  // Left wing (mirror)
  const leftWing = new THREE.Mesh(wingGeo, bodyMat);
  leftWing.position.set(-0.3, -0.1, 1.5);
  leftWing.rotation.x = -Math.PI / 2;
  leftWing.rotation.z = 0.02;
  leftWing.scale.x = -1;
  group.add(leftWing);

  // Vertical stabilizers (twin, canted outward)
  const vStabShape = new THREE.Shape();
  vStabShape.moveTo(0, 0);
  vStabShape.lineTo(0.3, 2.8);
  vStabShape.lineTo(1.8, 2.8);
  vStabShape.lineTo(2.8, 0);
  vStabShape.lineTo(0, 0);

  const vStabGeo = new THREE.ExtrudeGeometry(vStabShape, {
    depth: 0.05,
    bevelEnabled: true,
    bevelThickness: 0.02,
    bevelSize: 0.02,
    bevelSegments: 1,
  });

  // Right stabilizer
  const rightVStab = new THREE.Mesh(vStabGeo, bodyMat);
  rightVStab.position.set(0.8, 0.2, 5.5);
  rightVStab.rotation.set(0, 0, -0.35); // cant outward
  group.add(rightVStab);

  // Left stabilizer
  const leftVStab = new THREE.Mesh(vStabGeo, bodyMat);
  leftVStab.position.set(-0.85, 0.2, 5.5);
  leftVStab.rotation.set(0, 0, 0.35);
  leftVStab.scale.x = -1;
  group.add(leftVStab);

  // Horizontal stabilizers (smaller tail wings)
  const hStabShape = new THREE.Shape();
  hStabShape.moveTo(0, 0);
  hStabShape.lineTo(2.5, -0.5);
  hStabShape.lineTo(2.5, -0.9);
  hStabShape.lineTo(0, -2.0);
  hStabShape.lineTo(0, 0);

  const hStabGeo = new THREE.ExtrudeGeometry(hStabShape, {
    depth: 0.05,
    bevelEnabled: true,
    bevelThickness: 0.02,
    bevelSize: 0.02,
    bevelSegments: 1,
  });

  const rightHStab = new THREE.Mesh(hStabGeo, bodyMat);
  rightHStab.position.set(0.5, -0.15, 6.0);
  rightHStab.rotation.x = -Math.PI / 2;
  group.add(rightHStab);

  const leftHStab = new THREE.Mesh(hStabGeo, bodyMat);
  leftHStab.position.set(-0.5, -0.15, 6.0);
  leftHStab.rotation.x = -Math.PI / 2;
  leftHStab.scale.x = -1;
  group.add(leftHStab);

  // Canopy
  const canopyGeo = new THREE.SphereGeometry(0.5, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.55);
  canopyGeo.scale(0.7, 0.45, 1.8);
  const canopy = new THREE.Mesh(canopyGeo, canopyMat);
  canopy.position.set(0, 0.45, -3.5);
  group.add(canopy);

  // Pilot (simple dark shape visible through canopy)
  const pilotGeo = new THREE.SphereGeometry(0.25, 8, 8);
  pilotGeo.scale(0.7, 1.0, 0.8);
  const pilotMat = new THREE.MeshStandardMaterial({
    color: 0x222222,
    metalness: 0.3,
    roughness: 0.8,
  });
  const pilot = new THREE.Mesh(pilotGeo, pilotMat);
  pilot.position.set(0, 0.35, -3.3);
  group.add(pilot);

  // Helmet visor
  const visorGeo = new THREE.SphereGeometry(0.15, 8, 6, 0, Math.PI * 2, 0, Math.PI * 0.5);
  const visorMat = new THREE.MeshPhysicalMaterial({
    color: 0x112233,
    metalness: 0.6,
    roughness: 0.1,
    clearcoat: 1.0,
  });
  const visor = new THREE.Mesh(visorGeo, visorMat);
  visor.position.set(0, 0.55, -3.6);
  group.add(visor);

  // Engine nacelles (twin, slightly separated)
  const engineSep = 0.65;
  for (let side = -1; side <= 1; side += 2) {
    // Nacelle body
    const nacelleGeo = new THREE.CylinderGeometry(0.45, 0.5, 5, 16);
    nacelleGeo.rotateX(Math.PI / 2);
    const nacelle = new THREE.Mesh(nacelleGeo, darkMat);
    nacelle.position.set(side * engineSep, -0.2, 5.5);
    group.add(nacelle);

    // Nozzle petals (ring of overlapping segments)
    const nozzleGeo = new THREE.CylinderGeometry(0.42, 0.52, 0.8, 12);
    nozzleGeo.rotateX(Math.PI / 2);
    const nozzle = new THREE.Mesh(nozzleGeo, nozzleMat);
    nozzle.position.set(side * engineSep, -0.2, 7.8);
    group.add(nozzle);

    // Inner nozzle (hot)
    const innerNozzleGeo = new THREE.CylinderGeometry(0.35, 0.3, 0.6, 12);
    innerNozzleGeo.rotateX(Math.PI / 2);
    const innerNozzleMat = new THREE.MeshStandardMaterial({
      color: 0x666666,
      metalness: 0.95,
      roughness: 0.2,
      emissive: 0x442200,
      emissiveIntensity: 0.8,
    });
    const innerNozzle = new THREE.Mesh(innerNozzleGeo, innerNozzleMat);
    innerNozzle.position.set(side * engineSep, -0.2, 8.0);
    group.add(innerNozzle);
  }

  // Afterburner flame (will be animated)
  const flameGroup = new THREE.Group();
  for (let side = -1; side <= 1; side += 2) {
    // Flame cone
    const flameGeo = new THREE.ConeGeometry(0.3, 4.0, 8, 4);
    flameGeo.rotateX(-Math.PI / 2);

    const flameMat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: {
        time: { value: 0 },
        intensity: { value: 1.0 },
      },
      vertexShader: `
        varying vec3 vPos;
        varying vec2 vUv;
        void main() {
          vPos = position;
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform float time;
        uniform float intensity;
        varying vec3 vPos;
        varying vec2 vUv;

        // Simple noise
        float hash(float n) { return fract(sin(n) * 43758.5453); }
        float noise(float x) {
          float i = floor(x);
          float f = fract(x);
          return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f));
        }

        void main() {
          float dist = length(vPos.xy);
          float along = vPos.z; // 0 at base, positive towards tip

          // Core brightness falls off along length
          float core = exp(-along * 0.8) * exp(-dist * 6.0);

          // Shock diamonds
          float diamonds = 0.3 * pow(max(0.0, sin(along * 8.0 - time * 20.0)), 4.0)
                         * exp(-along * 0.5) * exp(-dist * 10.0);

          // Shimmer
          float shimmer = 0.15 * noise(along * 5.0 + time * 30.0) * exp(-along * 0.3);

          float brightness = (core + diamonds + shimmer) * intensity;

          // Color: blue-white core to orange edge
          vec3 coreColor = vec3(0.7, 0.85, 1.0);  // pale blue
          vec3 midColor = vec3(1.0, 0.6, 0.2);     // orange
          vec3 outerColor = vec3(1.0, 0.3, 0.05);   // deep orange

          float coreMix = exp(-dist * 8.0);
          vec3 color = mix(mix(outerColor, midColor, exp(-dist * 3.0)), coreColor, coreMix);

          float alpha = smoothstep(0.0, 0.05, brightness) * min(brightness * 2.0, 1.0);

          gl_FragColor = vec4(color * brightness * 3.0, alpha);
        }
      `,
    });

    const flame = new THREE.Mesh(flameGeo, flameMat);
    flame.position.set(side * engineSep, -0.2, 8.4);
    flame.userData.flameMat = flameMat;
    flameGroup.add(flame);
  }
  group.add(flameGroup);
  group.userData.flameGroup = flameGroup;

  // Panel lines (subtle dark lines on the fuselage)
  // Using thin box geometries to simulate panel seams
  const lineMat = new THREE.MeshStandardMaterial({
    color: 0x444444,
    metalness: 0.9,
    roughness: 0.5,
  });

  for (let i = 0; i < 8; i++) {
    const lineGeo = new THREE.BoxGeometry(2.2, 0.01, 0.015);
    const line = new THREE.Mesh(lineGeo, lineMat);
    line.position.set(0, 0.3 + (Math.random() - 0.5) * 0.4, -3 + i * 1.5);
    line.rotation.z = Math.random() * 0.1 - 0.05;
    group.add(line);
  }

  // Navigation lights
  const navLightGeo = new THREE.SphereGeometry(0.04, 6, 4);

  // Red on left wing tip
  const redNavMat = new THREE.MeshStandardMaterial({
    color: 0xff0000, emissive: 0xff0000, emissiveIntensity: 2.0
  });
  const redNav = new THREE.Mesh(navLightGeo, redNavMat);
  redNav.position.set(-6.2, -0.1, 0.5);
  group.add(redNav);

  // Green on right wing tip
  const greenNavMat = new THREE.MeshStandardMaterial({
    color: 0x00ff00, emissive: 0x00ff00, emissiveIntensity: 2.0
  });
  const greenNav = new THREE.Mesh(navLightGeo, greenNavMat);
  greenNav.position.set(6.2, -0.1, 0.5);
  group.add(greenNav);

  // White tail light
  const whiteNavMat = new THREE.MeshStandardMaterial({
    color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 2.0
  });
  const whiteNav = new THREE.Mesh(navLightGeo, whiteNavMat);
  whiteNav.position.set(0, 0.5, 7.5);
  group.add(whiteNav);

  // Store references for animation
  group.userData.navLights = [redNav, greenNav, whiteNav];
  group.userData.bodyMat = bodyMat;
  group.userData.nozzleMat = nozzleMat;

  // Scale to realistic size (~16m long)
  // Already at roughly correct proportions

  return group;
}

// Vapour effect over wings during high-G pulls
export function createVapourSystem() {
  const count = 200;
  const geo = new THREE.BufferGeometry();
  const positions = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const alphas = new Float32Array(count);

  for (let i = 0; i < count; i++) {
    positions[i * 3] = 0;
    positions[i * 3 + 1] = 0;
    positions[i * 3 + 2] = 0;
    sizes[i] = 0;
    alphas[i] = 0;
  }

  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('size', new THREE.BufferAttribute(sizes, 1));
  geo.setAttribute('alpha', new THREE.BufferAttribute(alphas, 1));

  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.NormalBlending,
    uniforms: {},
    vertexShader: `
      attribute float size;
      attribute float alpha;
      varying float vAlpha;
      void main() {
        vAlpha = alpha;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = size * (300.0 / -mvPos.z);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: `
      varying float vAlpha;
      void main() {
        float d = length(gl_PointCoord - 0.5) * 2.0;
        float a = smoothstep(1.0, 0.3, d) * vAlpha;
        gl_FragColor = vec4(1.0, 1.0, 1.0, a * 0.5);
      }
    `,
  });

  return new THREE.Points(geo, mat);
}

// Wing tip vortex trails
export function createVortexTrail() {
  const maxPoints = 100;
  const geo = new THREE.BufferGeometry();
  const positions = new Float32Array(maxPoints * 3);
  const alphas = new Float32Array(maxPoints);

  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('alpha', new THREE.BufferAttribute(alphas, 1));
  geo.setDrawRange(0, 0);

  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {},
    vertexShader: `
      attribute float alpha;
      varying float vAlpha;
      void main() {
        vAlpha = alpha;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      varying float vAlpha;
      void main() {
        gl_FragColor = vec4(0.9, 0.95, 1.0, vAlpha * 0.3);
      }
    `,
  });

  const line = new THREE.Line(geo, mat);
  line.frustumCulled = false;
  return line;
}
