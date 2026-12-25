import * as THREE from 'three';
import {
  GLOBE_RADIUS,
  GROUND_Y,
  createRng,
  clamp,
  smoothstep,
  smootherstep,
  getGlobeMotion,
} from './constants.js';

// =========================================================================
// 1. OPTICAL CRYSTAL GLASS DOME SHADER (Curved Window Reflection + Fresnel + Frost Collar)
// =========================================================================
export function buildGlassDome(globeGroup) {
  // Spherical dome clipped cleanly where it seats into the antique brass collar (y = -2.65)
  const thetaMax = Math.acos(-2.62 / GLOBE_RADIUS); // ~105 deg from top pole
  const domeGeo = new THREE.SphereGeometry(GLOBE_RADIUS, 96, 64, 0, Math.PI * 2, 0, thetaMax);

  const glassUniforms = {
    uTime: { value: 0 },
    uOpacity: { value: 1.0 },
    uInsideFactor: { value: 0.0 },
    uGripStrength: { value: 0.0 },
    uFinaleGlow: { value: 0.0 },
    tRefract: { value: null },
    uHasRefract: { value: 0.0 },
    uResolution: { value: new THREE.Vector2(1920, 1080) },
  };

  const glassMat = new THREE.ShaderMaterial({
    uniforms: glassUniforms,
    transparent: true,
    depthWrite: true, // Writes exact globe depth when outside so DoF & MotionBlur keep the globe & snow inside 100% RAZOR-SHARP!
    side: THREE.FrontSide,
    blending: THREE.NormalBlending,
    vertexShader: /* glsl */ `
      varying vec3 vWorldPos;
      varying vec3 vWorldNormal;
      varying vec3 vViewNormal;
      varying vec3 vLocalPos;
      void main() {
        vLocalPos = position;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        vViewNormal = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uOpacity;
      uniform float uInsideFactor;
      uniform float uGripStrength;
      uniform float uFinaleGlow;
      uniform sampler2D tRefract;
      uniform float uHasRefract;
      uniform vec2 uResolution;

      varying vec3 vWorldPos;
      varying vec3 vWorldNormal;
      varying vec3 vViewNormal;
      varying vec3 vLocalPos;

      float hash(vec2 p) {
        return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
      }
      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
          mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
          f.y
        );
      }

      void main() {
        vec3 N = normalize(vWorldNormal);
        vec3 V = normalize(cameraPosition - vWorldPos);
        float NdotV = clamp(dot(N, V), 0.0, 1.0);
        float fresnel = pow(1.0 - NdotV, 3.1);
        float thinRim = pow(1.0 - NdotV, 6.2); // razor-thin crisp specular crystal edge!

        vec3 R = reflect(-V, N);

        // 0. REAL SPHERICAL GLASS REFRACTION: Bends the miniature city, rooftops & snow through the curved dome!
        vec2 screenUV = gl_FragCoord.xy / uResolution;
        vec3 refractedScene = vec3(0.0);
        if (uHasRefract > 0.5) {
          // Physical water-filled snow globe magnification & curved edge Snell refraction + subtle prism dispersion
          vec2 vn = normalize(vViewNormal).xy;
          float edgeCurve = pow(1.0 - NdotV, 1.45);
          vec2 bend = -vn * (0.036 * edgeCurve + 0.005) * uOpacity;
          float disp = 0.0032 * edgeCurve * uOpacity;
          vec2 uvR = clamp(screenUV + bend * 1.05 + vn * disp, 0.002, 0.998);
          vec2 uvG = clamp(screenUV + bend,                     0.002, 0.998);
          vec2 uvB = clamp(screenUV + bend * 0.95 - vn * disp, 0.002, 0.998);
          refractedScene = vec3(
            texture2D(tRefract, uvR).r,
            texture2D(tRefract, uvG).g,
            texture2D(tRefract, uvB).b
          );
          // Subtle glass internal absorption & bright crystal optical clarity
          refractedScene *= mix(vec3(1.0), vec3(0.92, 0.97, 1.06), fresnel * 0.42);
        }

        // 1. Curved Mullioned Cold-Blue Moonlit Window Pane Reflection on upper-right glass!
        vec3 winDir = normalize(vec3(0.52, 0.44, 0.73));
        vec3 winRight = normalize(cross(vec3(0.0, 1.0, 0.0), winDir));
        vec3 winUp = cross(winDir, winRight);
        float rDotW = dot(R, winDir);
        float winMask = 0.0;
        if (rDotW > 0.7) {
          vec2 wUV = vec2(dot(R, winRight), dot(R, winUp)) / max(rDotW, 0.01);
          float inPane = smoothstep(0.24, 0.21, abs(wUV.x)) * smoothstep(0.30, 0.27, abs(wUV.y));
          float mullionX = smoothstep(0.014, 0.028, abs(wUV.x));
          float mullionY = smoothstep(0.014, 0.028, abs(wUV.y));
          winMask = inPane * mullionX * mullionY;
        }
        vec3 winCol = vec3(0.54, 0.78, 1.24) * winMask * 0.56;

        // 2. VISIBLY REFLECTED EMERALD BANKER'S LAMP on the left curve of the glass dome!
        // Curved green glass shade reflection + glowing warm tungsten bulb right beneath it!
        vec3 lampDir = normalize(vec3(-0.68, 0.26, 0.68));
        vec3 lRight = normalize(cross(vec3(0.0, 1.0, 0.0), lampDir));
        vec3 lUp = cross(lampDir, lRight);
        float rDotL = dot(R, lampDir);
        vec3 lampReflCol = vec3(0.0);
        if (rDotL > 0.62) {
          vec2 lUV = vec2(dot(R, lRight), dot(R, lUp)) / max(rDotL, 0.01);
          // Curved emerald shade silhouette above bulb
          float shadeBox = smoothstep(0.21, 0.16, abs(lUV.x)) * smoothstep(0.095, 0.065, abs(lUV.y - 0.09));
          // Glowing golden bulb specular right beneath shade
          float bulbGlow = exp(-dot(lUV - vec2(0.0, -0.025), lUV - vec2(0.0, -0.025)) * 115.0);
          float bulbHalo = exp(-dot(lUV - vec2(0.0, -0.025), lUV - vec2(0.0, -0.025)) * 18.0);
          lampReflCol = vec3(0.14, 0.62, 0.36) * shadeBox * 0.55
                      + vec3(1.65, 1.05, 0.42) * bulbGlow * 1.15
                      + vec3(1.25, 0.72, 0.24) * bulbHalo * 0.26;
        }

        // 3. VISIBLY REFLECTED FLICKERING BRASS CANDLESTICK FLAME on the right cheek of the glass!
        vec3 candleDir = normalize(vec3(0.58, 0.03, 0.81));
        vec3 cRight = normalize(cross(vec3(0.0, 1.0, 0.0), candleDir));
        vec3 cUp = cross(candleDir, cRight);
        float rDotC = dot(R, candleDir);
        vec3 candleReflCol = vec3(0.0);
        if (rDotC > 0.65) {
          float flick = 1.0 + sin(uTime * 11.3) * 0.08 + sin(uTime * 23.7) * 0.05;
          vec2 cUV = vec2(dot(R, cRight), dot(R, cUp)) / max(rDotC, 0.01);
          // Elongated vertical teardrop flame reflection + soft warm candle halo!
          vec2 fScaled = vec2(cUV.x * 2.6, (cUV.y - 0.012) * 1.15 / flick);
          float flameCore = exp(-dot(fScaled, fScaled) * 120.0);
          float flameHalo = exp(-dot(cUV, cUV) * 26.0);
          candleReflCol = vec3(1.95, 1.18, 0.42) * flameCore * 1.15 + vec3(1.35, 0.68, 0.22) * flameHalo * 0.26;
        }

        // 4. Thin crisp specular Fresnel rim highlight (cool moonlit silver-cyan + warm golden collar bounce!)
        float lowerRim = smoothstep(0.4, -2.6, vLocalPos.y);
        vec3 rimTint = mix(vec3(0.58, 0.84, 1.25), vec3(1.28, 0.84, 0.42), lowerRim * 0.78);
        vec3 rimCol = rimTint * (fresnel * (0.42 + uFinaleGlow * 0.30) + thinRim * 1.35);

        // 5. Delicate micro-frosting & condensation near brass collar
        float collarBand = smoothstep(-1.25, -2.58, vLocalPos.y);
        float frostNoise = noise(vLocalPos.xz * 2.4 + vec2(vLocalPos.y * 3.0));
        float frost = collarBand * (0.22 + 0.38 * frostNoise);

        // 6. Delicate ethereal Fresnel sheen when hand grips glass (0:06-0:09)
        float sheen = sin(vLocalPos.y * 1.1 - uTime * 4.5 + vLocalPos.x * 0.6) * 0.5 + 0.5;
        float gripGlow = uGripStrength * (0.12 + 0.88 * fresnel) * (0.65 + 0.35 * sheen);
        vec3 gripCol = mix(vec3(0.45, 0.78, 1.25), vec3(1.15, 0.85, 0.45), sheen) * gripGlow * 0.22;

        vec3 reflections = rimCol + winCol + lampReflCol + candleReflCol + vec3(0.84, 0.92, 1.0) * frost * 0.28 + gripCol;

        if (uHasRefract > 0.5) {
          // Composite refracted curved city + physical glass reflections cleanly (opaque glass surface fading via uOpacity!)
          vec3 finalCol = refractedScene + reflections;
          gl_FragColor = vec4(finalCol, uOpacity);
        } else {
          float alpha = clamp(
            0.035 + fresnel * 0.45 + thinRim * 0.55 + winMask * 0.35 + frost * 0.28 + gripGlow * 0.22,
            0.0,
            0.92
          ) * uOpacity;
          gl_FragColor = vec4(reflections, alpha);
        }
      }
    `,
  });

  const outerGlass = new THREE.Mesh(domeGeo, glassMat);
  outerGlass.renderOrder = 20;
  globeGroup.add(outerGlass);

  // Subtle warm radiant outer halo sprite behind the glass dome that blooms gently during the finale (0:25-0:28)
  // so "The whole globe glows on the desk" with magical warmth!
  const auraCanvas = document.createElement('canvas');
  auraCanvas.width = 256; auraCanvas.height = 256;
  const actx = auraCanvas.getContext('2d');
  const ag = actx.createRadialGradient(128, 128, 52, 128, 128, 126);
  ag.addColorStop(0.0, 'rgba(255, 200, 110, 0.34)');
  ag.addColorStop(0.55, 'rgba(255, 165, 72, 0.14)');
  ag.addColorStop(0.82, 'rgba(130, 180, 255, 0.05)');
  ag.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
  actx.fillStyle = ag;
  actx.fillRect(0, 0, 256, 256);
  const auraTex = new THREE.CanvasTexture(auraCanvas);
  auraTex.colorSpace = THREE.SRGBColorSpace;
  const finaleAuraSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: auraTex,
      transparent: true,
      opacity: 0.14,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  );
  finaleAuraSprite.position.set(0, 0.3, 0);
  finaleAuraSprite.scale.set(27.5, 27.5, 1);
  finaleAuraSprite.renderOrder = 0;
  globeGroup.add(finaleAuraSprite);

  // Inner Night-Sky Dome (smoothly opaque-blended midnight starry winter sky when camera enters the globe!)
  // Completely hides the giant outside desk lamp behind the Clock Tower while preserving crystal transparency from outside!
  const innerGlassUniforms = {
    uTime: { value: 0 },
    uInsideAlpha: { value: 0.0 },
  };
  const innerGlassMat = new THREE.ShaderMaterial({
    uniforms: innerGlassUniforms,
    transparent: true,
    depthWrite: false,
    side: THREE.BackSide,
    blending: THREE.NormalBlending,
    vertexShader: /* glsl */ `
      varying vec3 vLocalPos;
      void main() {
        vLocalPos = position;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uInsideAlpha;
      varying vec3 vLocalPos;

      float hash31(vec3 p) {
        p = fract(p * vec3(443.897, 441.423, 437.195));
        p += dot(p, p.yzx + 19.19);
        return fract((p.x + p.y) * p.z);
      }

      void main() {
        vec3 d = normalize(vLocalPos);
        // Velvety midnight-indigo winter sky with subtle warm amber city light-pollution along the horizon!
        float h = clamp((d.y + 0.22) / 1.12, 0.0, 1.0);
        vec3 horizonGlow = vec3(0.11, 0.08, 0.09);
        vec3 midSky      = vec3(0.035, 0.062, 0.135);
        vec3 zenithSky   = vec3(0.015, 0.028, 0.072);
        vec3 skyCol = mix(horizonGlow, midSky, smoothstep(0.0, 0.38, h));
        skyCol = mix(skyCol, zenithSky, smoothstep(0.38, 0.95, h));

        // Crisp circular pinpoint twinkling winter stars (radial distance inside each spherical cell — ZERO squares!)
        float star = 0.0;
        if (d.y > 0.02) {
          vec3 grid = d * 68.0;
          vec3 cell = floor(grid);
          vec3 f = fract(grid) - 0.5;
          float rnd = hash31(cell);
          if (rnd > 0.965) {
            vec3 offset = (vec3(hash31(cell + 1.3), hash31(cell + 2.7), hash31(cell + 4.1)) - 0.5) * 0.45;
            float dist = length(f - offset);
            float pt = smoothstep(0.14, 0.015, dist);
            float tw = 0.55 + 0.45 * sin(uTime * (2.5 + fract(rnd * 13.0) * 3.5) + rnd * 100.0);
            star = pt * tw * smoothstep(0.02, 0.22, d.y) * 1.15;
          }
        }
        vec3 col = skyCol + vec3(0.84, 0.92, 1.08) * star;
        gl_FragColor = vec4(col, uInsideAlpha * 0.98);
      }
    `,
  });
  const innerGlass = new THREE.Mesh(
    new THREE.SphereGeometry(GLOBE_RADIUS - 0.08, 64, 48, 0, Math.PI * 2, 0, Math.PI * 0.72),
    innerGlassMat
  );
  innerGlass.renderOrder = 1;
  globeGroup.add(innerGlass);

  return {
    outerGlass,
    innerGlass,
    glassUniforms,
    setRefractionTexture(tex, w, h) {
      glassUniforms.tRefract.value = tex;
      glassUniforms.uHasRefract.value = tex ? 1.0 : 0.0;
      glassUniforms.uResolution.value.set(w, h);
    },
    update(t, cameraDistFromGlobeCenter, gripStrength) {
      glassUniforms.uTime.value = t;
      innerGlassUniforms.uTime.value = t;
      glassUniforms.uGripStrength.value = gripStrength;

      // Finale glow boost (0:24.5 - 0:28.5)
      const fin = smootherstep(24.2, 26.8, t);
      glassUniforms.uFinaleGlow.value = fin;

      // Silky-smooth fade as camera passes right through the glass membrane (r = 10.0)!
      // Fully visible outside when dist > 11.4; smoothly fades out approaching 9.6; hidden inside!
      const outsideVis = smootherstep(9.5, 11.4, cameraDistFromGlobeCenter);
      glassUniforms.uOpacity.value = outsideVis;
      outerGlass.visible = outsideVis > 0.005;
      glassMat.depthWrite = outsideVis > 0.92;

      finaleAuraSprite.visible = outsideVis > 0.01;
      finaleAuraSprite.material.opacity = (0.14 + fin * 0.28) * outsideVis;

      // Inner starry midnight dome fades in smoothly as we enter the glass (hides outside study lamp!)
      const insideVis = 1.0 - smootherstep(8.4, 10.3, cameraDistFromGlobeCenter);
      innerGlassUniforms.uInsideAlpha.value = insideVis;
      innerGlass.visible = insideVis > 0.005;
    },
  };
}

// =========================================================================
// 2. ETHEREAL LUMINOUS HAND-SHAPED FORCE (0:06 to 0:09)
// Sculpted via continuous tapered smooth spline tubes (ZERO beaded sphere seams!)
// Rendered as a sleek gossamer ice-cyan & gold Fresnel contour spirit hand gripping the dome!
// =========================================================================
function buildTaperedSplineTube(points, radiusFn, tubularSegs = 28, radialSegs = 14) {
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal', 0.5);
  const frames = curve.computeFrenetFrames(tubularSegs, false);
  const positions = [];
  const normals = [];
  const uvs = [];
  const indices = [];

  for (let i = 0; i <= tubularSegs; i++) {
    const u = i / tubularSegs;
    const p = curve.getPointAt(u);
    const N = frames.normals[i];
    const B = frames.binormals[i];
    const r = radiusFn(u);
    for (let j = 0; j <= radialSegs; j++) {
      const v = (j / radialSegs) * Math.PI * 2;
      const cos = Math.cos(v), sin = Math.sin(v);
      const nx = cos * N.x + sin * B.x;
      const ny = cos * N.y + sin * B.y;
      const nz = cos * N.z + sin * B.z;
      positions.push(p.x + r * nx, p.y + r * ny, p.z + r * nz);
      normals.push(nx, ny, nz);
      uvs.push(u, j / radialSegs);
    }
  }
  const stride = radialSegs + 1;
  for (let i = 0; i < tubularSegs; i++) {
    for (let j = 0; j < radialSegs; j++) {
      const a = i * stride + j;
      const b = (i + 1) * stride + j;
      const c = (i + 1) * stride + (j + 1);
      const d = i * stride + (j + 1);
      indices.push(a, b, d, b, c, d);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  return geo;
}

export function buildHandForce(globeGroup) {
  const handRoot = new THREE.Group();

  const handUniforms = {
    uTime: { value: 0 },
    uAlpha: { value: 0.0 },
    uPulse: { value: 0.0 },
  };

  // Refined gossamer crystal-aurora Fresnel contour shader (NormalBlending prevents blown-out white blobs!)
  const forceMat = new THREE.ShaderMaterial({
    uniforms: handUniforms,
    transparent: true,
    depthWrite: false,
    blending: THREE.NormalBlending,
    side: THREE.FrontSide,
    vertexShader: /* glsl */ `
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        vNormal = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uAlpha;
      uniform float uPulse;
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      varying vec2 vUv;

      void main() {
        vec3 N = normalize(vNormal);
        vec3 V = normalize(cameraPosition - vWorldPos);
        float NdotV = clamp(abs(dot(N, V)), 0.0, 1.0);
        float fresnel = pow(1.0 - NdotV, 2.25);
        float rimSharp = pow(1.0 - NdotV, 4.5);

        // Delicate auroral energy veins flowing gracefully from wrist down into fingertips
        float flow = sin(vUv.x * 16.0 - uTime * 5.5 + sin(vUv.y * 6.283)) * 0.5 + 0.5;
        vec3 bodyTint = vec3(0.32, 0.62, 1.08);
        vec3 goldEdge = vec3(1.18, 0.86, 0.45);
        vec3 col = mix(bodyTint, goldEdge, clamp(fresnel * 0.65 + flow * 0.25 + uPulse * 0.2, 0.0, 1.0));
        col += vec3(0.65, 0.88, 1.25) * rimSharp * 0.65;

        // Soft fade at finger-palm root & wrist top so fingers blend organically into the palm with ZERO hard seam!
        float tipMask = smoothstep(0.0, 0.22, vUv.x);
        float alpha = (0.08 + fresnel * 0.56 + rimSharp * 0.34) * (0.78 + uPulse * 0.22) * uAlpha * tipMask;
        gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.84));
      }
    `,
  });

  const handRig = new THREE.Group();
  handRoot.add(handRig);

  // Graceful sculpted wrist & palm dome cradling upper-right crown of the R=10 glass sphere
  const wristPts = [
    new THREE.Vector3(10.6, 13.8, -2.0),
    new THREE.Vector3(7.4, 12.6, -1.0),
    new THREE.Vector3(4.6, 11.4, -0.35),
    new THREE.Vector3(2.3, 10.65, -0.15),
  ];
  const wristGeo = buildTaperedSplineTube(wristPts, (u) => 1.18 * (1.0 - u * 0.22) * (0.42 + 0.58 * smoothstep(0.0, 0.3, u)), 24, 16);
  const wristMesh = new THREE.Mesh(wristGeo, forceMat);
  wristMesh.renderOrder = 22;
  handRig.add(wristMesh);

  // Sleek sculpted ergonomic Palm hugging the upper-right glass curve (R ≈ 10.35)
  const palmMesh = new THREE.Mesh(new THREE.SphereGeometry(2.35, 28, 20), forceMat);
  palmMesh.scale.set(1.16, 0.32, 1.28);
  palmMesh.position.set(2.35, 10.48, -0.15);
  palmMesh.rotation.set(0.14, 0.12, -0.26);
  palmMesh.renderOrder = 22;
  handRig.add(palmMesh);

  // 5 Continuous Smooth Tapered Fingers wrapping elegantly over the R=10 glass sphere!
  const fingerPaths = [
    // Thumb hugging right-front cheek of the dome
    {
      pts: [
        new THREE.Vector3(3.6, 10.2, 1.6),
        new THREE.Vector3(6.2, 8.6, 3.8),
        new THREE.Vector3(7.9, 6.1, 5.4),
        new THREE.Vector3(8.1, 3.6, 6.2),
      ],
      rBase: 0.64, rTip: 0.30,
    },
    // Index finger gracefully arching over upper-front-left
    {
      pts: [
        new THREE.Vector3(1.2, 10.75, 1.85),
        new THREE.Vector3(-2.3, 10.35, 3.25),
        new THREE.Vector3(-5.8, 8.25, 4.05),
        new THREE.Vector3(-8.1, 5.15, 4.15),
      ],
      rBase: 0.56, rTip: 0.25,
    },
    // Middle finger sweeping over the crown & left side
    {
      pts: [
        new THREE.Vector3(0.8, 10.90, 0.25),
        new THREE.Vector3(-3.2, 10.45, 0.65),
        new THREE.Vector3(-7.0, 8.05, 0.90),
        new THREE.Vector3(-9.35, 4.45, 0.95),
      ],
      rBase: 0.58, rTip: 0.26,
    },
    // Ring finger sweeping over upper-left-back
    {
      pts: [
        new THREE.Vector3(1.0, 10.70, -1.35),
        new THREE.Vector3(-2.7, 10.05, -1.95),
        new THREE.Vector3(-6.3, 7.70, -2.35),
        new THREE.Vector3(-8.6, 4.45, -2.55),
      ],
      rBase: 0.54, rTip: 0.24,
    },
    // Pinky finger curving gracefully behind upper-left
    {
      pts: [
        new THREE.Vector3(1.6, 10.30, -2.75),
        new THREE.Vector3(-1.5, 9.45, -3.75),
        new THREE.Vector3(-4.5, 7.35, -4.45),
        new THREE.Vector3(-6.5, 4.85, -4.80),
      ],
      rBase: 0.46, rTip: 0.21,
    },
  ];

  // Delicate soft radial-glow fingertip glass-contact pressure halos (ZERO hard O-ring edges!)
  const fingertipRings = [];
  const makeTipGlowMat = () => new THREE.ShaderMaterial({
    uniforms: { uAlpha: { value: 0.0 } },
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `
      uniform float uAlpha;
      varying vec2 vUv;
      void main() {
        float d = length(vUv - 0.5) * 2.0;
        if (d > 1.0) discard;
        float core = exp(-d * d * 4.5);
        float ripple = exp(-pow((d - 0.68) / 0.14, 2.0)) * 0.55;
        vec3 col = mix(vec3(0.55, 0.88, 1.35), vec3(1.35, 1.0, 0.52), core);
        gl_FragColor = vec4(col, (core * 0.72 + ripple) * uAlpha);
      }
    `,
  });

  const keyPts = [...wristPts];
  for (const f of fingerPaths) {
    keyPts.push(...f.pts);
    const fGeo = buildTaperedSplineTube(
      f.pts,
      (u) => {
        const linear = f.rBase + (f.rTip - f.rBase) * u;
        // Smooth rounded fingertip taper on last 8%
        const tipRound = u > 0.92 ? Math.sqrt(Math.max(0.04, 1.0 - Math.pow((u - 0.92) / 0.08, 2))) : 1.0;
        return linear * tipRound;
      },
      28,
      14
    );
    const fMesh = new THREE.Mesh(fGeo, forceMat);
    fMesh.renderOrder = 22;
    handRig.add(fMesh);

    // Soft shimmering contact halo tangent to the glass sphere right under each fingertip
    const tip = f.pts[f.pts.length - 1];
    const dir = tip.clone().normalize();
    const ring = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), makeTipGlowMat());
    ring.position.copy(dir.clone().multiplyScalar(GLOBE_RADIUS + 0.05));
    ring.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir);
    ring.renderOrder = 23;
    handRig.add(ring);
    fingertipRings.push(ring);
  }

  // Swirling Magical Stardust Aura Particles streaming delicately around the hand-shaped force!
  const rng = createRng(609);
  const auraCount = 640;
  const auraBase = new Float32Array(auraCount * 3);
  const auraPos = new Float32Array(auraCount * 3);
  const auraSeed = new Float32Array(auraCount * 3);

  for (let i = 0; i < auraCount; i++) {
    const anchor = keyPts[i % keyPts.length];
    const nextAnchor = keyPts[(i + 1) % keyPts.length];
    const p = anchor.clone().lerp(nextAnchor, rng() * 0.5);
    const spread = 0.75 + rng() * 1.65;
    const th = rng() * Math.PI * 2;
    const ph = (rng() - 0.5) * Math.PI;
    auraBase[i * 3] = p.x + Math.cos(th) * Math.cos(ph) * spread;
    auraBase[i * 3 + 1] = p.y + Math.sin(ph) * spread;
    auraBase[i * 3 + 2] = p.z + Math.sin(th) * Math.cos(ph) * spread;
    auraSeed[i * 3] = rng() * Math.PI * 2;
    auraSeed[i * 3 + 1] = 0.6 + rng() * 1.4;
    auraSeed[i * 3 + 2] = rng();
  }
  const auraGeo = new THREE.BufferGeometry();
  auraGeo.setAttribute('position', new THREE.BufferAttribute(auraPos, 3));
  auraGeo.setAttribute('aSeed', new THREE.BufferAttribute(auraSeed, 3));

  const auraUniforms = {
    uTime: { value: 0 },
    uAlpha: { value: 0 },
  };
  const auraMat = new THREE.ShaderMaterial({
    uniforms: auraUniforms,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `
      attribute vec3 aSeed;
      varying float vMix;
      varying float vTwinkle;
      uniform float uTime;
      void main() {
        vMix = aSeed.z;
        vTwinkle = 0.5 + 0.5 * sin(uTime * 6.5 * aSeed.y + aSeed.x);
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = clamp((20.0 + 26.0 * aSeed.z) / max(-mv.z, 1.0), 1.2, 10.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vMix;
      varying float vTwinkle;
      uniform float uAlpha;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        if (d > 0.5) discard;
        float soft = pow(1.0 - d * 2.0, 2.4);
        vec3 col = mix(vec3(0.45, 0.78, 1.35), vec3(1.35, 0.98, 0.45), vMix);
        gl_FragColor = vec4(col, soft * vTwinkle * uAlpha);
      }
    `,
  });
  const auraPoints = new THREE.Points(auraGeo, auraMat);
  auraPoints.renderOrder = 25;
  handRoot.add(auraPoints);

  // Subtle cool ethereal illumination cast by the hand force onto the glass & desk during 0:06-0:09
  const handLight = new THREE.PointLight('#74baff', 0.0, 26.0, 1.5);
  handLight.position.set(2.5, 12.2, 3.0);
  handRoot.add(handLight);

  globeGroup.add(handRoot);

  return {
    handRoot,
    update(t, globeMotion) {
      // Updated timing: hand force coalesces 1.72 -> 2.08 s, grips & shakes 2.08 -> 3.22 s, dissolves cleanly by 3.55 s!
      const fadeIn = smootherstep(1.72, 2.08, t);
      const fadeOut = 1.0 - smootherstep(3.16, 3.55, t);
      const vis = fadeIn * fadeOut;

      handRoot.visible = vis > 0.002;
      if (!handRoot.visible) return 0;

      // Approach & Grip animation: hand descends smoothly to wrap snugly onto R=10 right at 2.00 s!
      const grip = smootherstep(1.78, 2.12, t) * (1.0 - smootherstep(3.12, 3.48, t));
      const openScale = 1.0 + (1.0 - grip) * 0.16;
      handRig.scale.setScalar(openScale);
      handRig.position.set(
        (1.0 - grip) * 2.2,
        (1.0 - grip) * 2.6,
        (1.0 - grip) * -1.0
      );

      handUniforms.uTime.value = t;
      handUniforms.uAlpha.value = vis * 0.94;
      handUniforms.uPulse.value = globeMotion.shakeEnergy;

      for (let i = 0; i < fingertipRings.length; i++) {
        const ring = fingertipRings[i];
        ring.material.uniforms.uAlpha.value = grip * (0.28 + globeMotion.shakeEnergy * 0.45);
        const s = 0.85 + globeMotion.shakeEnergy * 0.45 + Math.sin(t * 8.5 + i) * 0.12;
        ring.scale.setScalar(s);
      }

      // Stardust particles coalesce in as hand forms, swirl rapidly during shake, then disperse upward on dissolve!
      const disperse = smootherstep(3.12, 3.60, t);
      const coalesce = 1.0 - smootherstep(1.72, 2.15, t);
      const arr = auraGeo.attributes.position.array;
      for (let i = 0; i < auraCount; i++) {
        const bx = auraBase[i * 3];
        const by = auraBase[i * 3 + 1];
        const bz = auraBase[i * 3 + 2];
        const ph = auraSeed[i * 3];
        const sp = auraSeed[i * 3 + 1];

        const swirl = (0.28 + globeMotion.shakeEnergy * 0.9) * sp;
        const ox = Math.cos(t * 2.6 * sp + ph) * swirl + (coalesce * 3.8 + disperse * 4.5) * Math.sin(ph * 3.1);
        const oy = Math.sin(t * 2.2 * sp + ph) * swirl + coalesce * 3.5 + disperse * (3.2 + sp * 3.2);
        const oz = Math.sin(t * 2.9 * sp + ph * 1.4) * swirl + (coalesce * 2.8 + disperse * 3.8) * Math.cos(ph * 2.3);

        arr[i * 3] = bx * openScale + ox + handRig.position.x;
        arr[i * 3 + 1] = by * openScale + oy + handRig.position.y;
        arr[i * 3 + 2] = bz * openScale + oz + handRig.position.z;
      }
      auraGeo.attributes.position.needsUpdate = true;
      auraUniforms.uTime.value = t;
      auraUniforms.uAlpha.value = vis * (0.68 + globeMotion.shakeEnergy * 0.28);

      handLight.intensity = vis * (4.2 + globeMotion.shakeEnergy * 5.2);

      return grip * (0.45 + globeMotion.shakeEnergy * 0.55);
    },
  };
}

// =========================================================================
// 3. HYDRODYNAMIC 16,000-FLAKE MULTI-DEPTH SWIRLING SNOWSTORM SIMULATION
// Deterministic frame-stepped physics inside the R=10 glass sphere!
// Quiet before 0:06 -> EXPLODES UPWARD at 0:06-0:09 -> lush swirling snowfall 0:09-0:30!
// =========================================================================
export function buildSnowSystem(globeGroup) {
  const COUNT = 16000;
  const MAX_R = GLOBE_RADIUS - 0.34;

  const pos = new Float32Array(COUNT * 3);
  const vel = new Float32Array(COUNT * 3);
  const meta = new Float32Array(COUNT * 4); // [size, phase, sparkleSeed, restingFlag]

  let currentSimFrame = -1;

  function initParticles() {
    const rng = createRng(1218);
    for (let i = 0; i < COUNT; i++) {
      // Distribute flakes mostly resting in a snow-blanket band on the ground & rooftops before 0:06!
      // 10% start gently drifting in the air for subtle life during the opening desk push-in.
      const isInitialDrifter = i < COUNT * 0.10;
      const r = Math.sqrt(rng()) * 8.95;
      const a = rng() * Math.PI * 2;
      const x = Math.cos(a) * r;
      const z = Math.sin(a) * r;

      let y;
      if (isInitialDrifter) {
        y = GROUND_Y + 0.4 + rng() * 8.2;
        const maxH = Math.sqrt(Math.max(0.2, MAX_R * MAX_R - x * x - z * z));
        y = Math.min(y, maxH - 0.3);
      } else {
        // Resting on streets, rooftops, pines & square (ready to EXPLODE upward at 0:06.2!)
        y = GROUND_Y + 0.06 + Math.pow(rng(), 2.2) * 2.1;
      }

      pos[i * 3] = x;
      pos[i * 3 + 1] = y;
      pos[i * 3 + 2] = z;

      vel[i * 3] = (rng() - 0.5) * 0.15;
      vel[i * 3 + 1] = isInitialDrifter ? -(0.12 + rng() * 0.18) : 0;
      vel[i * 3 + 2] = (rng() - 0.5) * 0.15;

      // Rich layered particle sizes: sparkling fine dust + classic snowflakes + larger foreground bokeh flakes!
      const sizeRoll = rng();
      const size = sizeRoll < 0.65 ? (0.45 + rng() * 0.55)
                 : sizeRoll < 0.92 ? (1.0 + rng() * 0.85)
                 : (1.85 + rng() * 1.15);

      meta[i * 4] = size;
      meta[i * 4 + 1] = rng() * Math.PI * 2;
      meta[i * 4 + 2] = rng();
      meta[i * 4 + 3] = isInitialDrifter ? 1.0 : 0.0; // active airborn factor
    }
    currentSimFrame = 0;
  }

  initParticles();

  const snowGeo = new THREE.BufferGeometry();
  snowGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  snowGeo.setAttribute('aMeta', new THREE.BufferAttribute(meta, 4));

  const snowUniforms = {
    uTime: { value: 0 },
    uPixelRatio: { value: 1.0 },
    uInsideBoost: { value: 0.0 },
  };

  const snowMat = new THREE.ShaderMaterial({
    uniforms: snowUniforms,
    transparent: true,
    depthWrite: false,
    blending: THREE.NormalBlending,
    vertexShader: /* glsl */ `
      attribute vec4 aMeta;
      uniform float uTime;
      uniform float uInsideBoost;
      varying float vWarmth;
      varying float vSparkle;
      varying float vDepthAlpha;
      varying float vAirborne;

      void main() {
        vAirborne = aMeta.w;
        vec3 lp = position;

        // Warm golden city glow near streets, square & clock tower vs cool crystalline moonlight high up!
        float distSquare = length(lp.xz - vec2(0.2, 0.2));
        float lowFactor = 1.0 - smoothstep(-2.4, 3.8, lp.y);
        float centerWarm = 1.0 - smoothstep(1.2, 8.2, distSquare);
        vWarmth = clamp(lowFactor * (0.45 + 0.55 * centerWarm), 0.0, 1.0);

        // Occasional diamond-like crystalline snow glint
        float sp = sin(uTime * 5.2 + aMeta.y * 11.0 + lp.x * 1.7 + lp.y * 1.3);
        vSparkle = pow(max(sp, 0.0), 14.0) * aMeta.z;

        vec4 mv = modelViewMatrix * vec4(lp, 1.0);
        float dist = max(-mv.z, 0.12);

        // Smooth camera-near bokeh fade so flakes right on the lens soften gracefully instead of popping
        vDepthAlpha = smoothstep(0.35, 1.35, dist) * (1.0 - smoothstep(42.0, 62.0, dist));

        float sizeScale = mix(84.0, 52.0, uInsideBoost);
        float ptSize = (aMeta.x * sizeScale) / dist;
        gl_PointSize = clamp(ptSize, 1.25, 16.5);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vWarmth;
      varying float vSparkle;
      varying float vDepthAlpha;
      varying float vAirborne;

      void main() {
        vec2 uv = gl_PointCoord - 0.5;
        float d = length(uv);
        if (d > 0.5) discard;

        // Crisp powdery winter snowflake disc (sub-bloom luminance so snow NEVER forms a glowing haze!)
        float soft = smoothstep(0.5, 0.14, d);
        float core = pow(max(1.0 - d * 2.4, 0.0), 3.0);

        vec3 coolSnow = vec3(0.72, 0.82, 0.96);
        vec3 warmSnow = vec3(0.94, 0.84, 0.68);
        vec3 col = mix(coolSnow, warmSnow, vWarmth * 0.58) + vec3(0.18, 0.24, 0.34) * vSparkle;

        // Resting snowflakes on ground stay subtle until blasted into the air at 0:06!
        float vis = mix(0.16, 0.78, vAirborne);
        float alpha = (soft * 0.65 + core * 0.35) * vDepthAlpha * vis;
        gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.86));
      }
    `,
  });

  const snowPoints = new THREE.Points(snowGeo, snowMat);
  snowPoints.renderOrder = 15;
  snowPoints.frustumCulled = false;
  globeGroup.add(snowPoints);

  // Step physics forward 1 deterministic frame (dt = 1/30)
  function stepOneFrame(frameNum) {
    const dt = 1.0 / 30.0;
    const t = frameNum * dt;
    const gm = getGlobeMotion(t);
    const gmPrev = getGlobeMotion(Math.max(0, t - dt));
    const gmPrev2 = getGlobeMotion(Math.max(0, t - 2 * dt));

    // Real physical acceleration of globe (causes inertial slosh inside fluid!)
    const accX = ((gm.pos.x - 2 * gmPrev.pos.x + gmPrev2.pos.x) / (dt * dt));
    const accY = ((gm.pos.y - 2 * gmPrev.pos.y + gmPrev2.pos.y) / (dt * dt));
    const accZ = ((gm.pos.z - 2 * gmPrev.pos.z + gmPrev2.pos.z) / (dt * dt));

    const shake = gm.shakeEnergy;
    // Updated timing: explosive upward snow burst strictly during 2.00 -> 3.45 s!
    const inExplosion = t >= 2.00 && t <= 3.45;
    const burstEnv = smootherstep(2.00, 2.24, t) * (1.0 - smootherstep(3.05, 3.45, t));
    const postShake = t >= 3.35;

    for (let i = 0; i < COUNT; i++) {
      const i3 = i * 3;
      const i4 = i * 4;
      let x = pos[i3], y = pos[i3 + 1], z = pos[i3 + 2];
      let vx = vel[i3], vy = vel[i3 + 1], vz = vel[i3 + 2];
      const ph = meta[i4 + 1];
      const sp = meta[i4 + 2];
      let airborne = meta[i4 + 3];

      if (t < 2.00) {
        // Calm opening (0:00 - 0:02.0): only the 10% initial drifters float lazily down
        if (airborne > 0.5) {
          vx += Math.sin(t * 0.9 + ph + y * 0.4) * 0.14 * dt;
          vz += Math.cos(t * 0.8 + ph + x * 0.4) * 0.14 * dt;
          vy += (-0.22 - vy) * 1.2 * dt;
          x += vx * dt; y += vy * dt; z += vz * dt;
          if (y < GROUND_Y + 0.1) {
            y = 5.5 + sp * 2.5;
            x *= 0.8; z *= 0.8;
          }
        }
      } else if (inExplosion) {
        // 2.00 - 3.45 s: MASSIVE EXPLOSIVE UPWARD SNOWSTORM!
        // Powerful upward buoyant blast fills the entire R=10 dome cleanly inside the 1.5 s shake!
        const wakeThreshold = 2.00 + sp * 0.28;
        if (t >= wakeThreshold) {
          airborne = Math.min(1.0, airborne + dt * 7.5);

          const rHoriz = Math.hypot(x, z) + 0.01;
          const upBlast = (21.5 + sp * 17.5) * burstEnv * (1.0 - clamp((y - GROUND_Y) / 11.2, 0.0, 0.82));
          const swirlStrength = (9.5 + sp * 5.8) * burstEnv;
          const tx = -z / rHoriz;
          const tz =  x / rHoriz;

          vx += (tx * swirlStrength - accX * 0.24 + Math.sin(y * 1.3 + ph + t * 8.0) * 8.0 * burstEnv) * dt;
          vy += (upBlast - accY * 0.28 + Math.cos(x * 1.1 - z * 1.1 + ph + t * 7.0) * 5.2 * burstEnv - 1.1) * dt;
          vz += (tz * swirlStrength - accZ * 0.24 + Math.cos(y * 1.2 + ph * 1.7 + t * 7.5) * 8.0 * burstEnv) * dt;

          const drag = Math.exp(-1.45 * dt);
          vx *= drag; vy *= drag; vz *= drag;
          x += vx * dt; y += vy * dt; z += vz * dt;
        }
      } else if (postShake) {
        // 3.35 - 30.0 s: Real swirling toroidal snowstorm after the shake that gradually slows and settles!
        airborne = 1.0;
        const rHoriz = Math.hypot(x, z) + 0.01;
        const tx = -z / rHoriz;
        const tz =  x / rHoriz;

        // Strong swirl right after shake (3.5-8s) decaying smoothly into serene gentle settling snow!
        const swirlDecay = 0.22 + 2.15 * Math.exp(-(t - 3.35) * 0.19);
        const targetVx = tx * swirlDecay * (0.45 + sp * 0.5) + Math.sin(t * 1.35 + y * 0.65 + ph) * 0.38;
        const targetVz = tz * swirlDecay * (0.45 + sp * 0.5) + Math.cos(t * 1.25 + x * 0.65 + ph) * 0.38;
        const targetVy = -(0.32 + sp * 0.38) + Math.sin(t * 1.8 + ph * 2.0) * 0.12;

        const blend = 1.85 * dt;
        vx += (targetVx - vx) * blend;
        vy += (targetVy - vy) * blend;
        vz += (targetVz - vz) * blend;

        x += vx * dt;
        y += vy * dt;
        z += vz * dt;

        // Recycle flakes uniformly across the full spherical glass dome volume (no conical gap!)
        if (y < GROUND_Y - 0.18) {
          const uSphere = ((i * 0.6180339 + t * 0.03) % 1);
          const vSphere = ((i * 0.3819660 + sp) % 1);
          const rad3 = MAX_R * Math.cbrt(0.28 + uSphere * 0.72);
          const phi = Math.acos(0.15 + vSphere * 0.82); // upper hemisphere spread out toward glass wall
          const theta = ph + t * 0.32;
          x = rad3 * Math.sin(phi) * Math.cos(theta);
          y = rad3 * Math.cos(phi);
          z = rad3 * Math.sin(phi) * Math.sin(theta);
          vy = -(0.22 + sp * 0.30);
        }
      }

      // Hard spherical glass dome wall containment (bouncy smooth slide along curved inner glass!)
      const dist3 = Math.hypot(x, y, z);
      if (dist3 > MAX_R) {
        const inv = MAX_R / dist3;
        const nx = x / dist3, ny = y / dist3, nz = z / dist3;
        x *= inv; y *= inv; z *= inv;
        const vn = vx * nx + vy * ny + vz * nz;
        if (vn > 0) {
          vx -= 1.35 * vn * nx;
          vy -= 1.35 * vn * ny;
          vz -= 1.35 * vn * nz;
        }
      }
      if (y < GROUND_Y - 0.20) {
        y = GROUND_Y - 0.20;
        if (vy < 0) vy *= -0.15;
      }

      pos[i3] = x; pos[i3 + 1] = y; pos[i3 + 2] = z;
      vel[i3] = vx; vel[i3 + 1] = vy; vel[i3 + 2] = vz;
      meta[i4 + 3] = airborne;
    }
  }

  return {
    snowPoints,
    update(frameIdx, t, insideFactor) {
      if (frameIdx < currentSimFrame) {
        initParticles();
      }
      while (currentSimFrame < frameIdx) {
        currentSimFrame++;
        stepOneFrame(currentSimFrame);
      }
      snowGeo.attributes.position.needsUpdate = true;
      snowGeo.attributes.aMeta.needsUpdate = true;
      snowUniforms.uTime.value = t;
      snowUniforms.uInsideBoost.value = insideFactor;
    },
  };
}
