import * as THREE from 'three';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

// Cinema-Grade Finish ShaderPass (runs cleanly after ACES OutputPass in sRGB space):
// 1. True Depth-Buffer Depth of Field (soft bokeh on foreground desk props & far wall while globe stays razor sharp!)
// 2. True Per-Pixel Camera Velocity Motion Blur (subtle 180-degree cinema shutter blur during camera sweeps!)
// 3. Optical-Silk Glass-Crossing Refraction Shimmer & Micro-Dispersion
// 4. High-Contrast Filmic Split Grade (deep true blacks, cold cobalt-blue shadows, warm amber-gold highlights!)
// 5. Organic Cinema Vignette + Fine Deterministic 35mm Film Grain + Cosine Fade-to-Black (28.0 -> 30.0 s)
export function createCinematicFinishPass() {
  const shader = {
    uniforms: {
      tDiffuse: { value: null },
      tDepth: { value: null },
      uResolution: { value: new THREE.Vector2(1920, 1080) },
      uTime: { value: 0.0 },
      uGlassCross: { value: 0.0 },
      uFade: { value: 1.0 },
      uVignette: { value: 0.42 },
      uGrain: { value: 0.013 },
      // Depth of Field
      uCameraNear: { value: 0.16 },
      uCameraFar: { value: 180.0 },
      uFocusDist: { value: 30.0 },
      uAperture: { value: 0.0 },
      // Per-pixel Camera Velocity Motion Blur
      uInvViewProj: { value: new THREE.Matrix4() },
      uPrevViewProj: { value: new THREE.Matrix4() },
      uMotionBlur: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D tDiffuse;
      uniform sampler2D tDepth;
      uniform vec2 uResolution;
      uniform float uTime;
      uniform float uGlassCross;
      uniform float uFade;
      uniform float uVignette;
      uniform float uGrain;
      uniform float uCameraNear;
      uniform float uCameraFar;
      uniform float uFocusDist;
      uniform float uAperture;
      uniform mat4 uInvViewProj;
      uniform mat4 uPrevViewProj;
      uniform float uMotionBlur;
      varying vec2 vUv;

      float hash12(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * 0.1031);
        p3 += dot(p3, p3.yzx + 33.33);
        return fract((p3.x + p3.y) * p3.z);
      }

      float linearizeDepth(float d) {
        float z = d * 2.0 - 1.0;
        return (2.0 * uCameraNear * uCameraFar) / max(uCameraFar + uCameraNear - z * (uCameraFar - uCameraNear), 0.0001);
      }

      vec3 sampleScene(vec2 uv) {
        return texture2D(tDiffuse, clamp(uv, 0.001, 0.999)).rgb;
      }

      void main() {
        vec2 centered = vUv - 0.5;
        float r2 = dot(centered, centered);
        float r = sqrt(r2);
        vec2 texel = 1.0 / uResolution;

        // 1. Optical-Silk Glass-Crossing Lens Shimmer & Micro-Dispersion
        vec2 baseUV = vUv;
        vec3 col;
        if (uGlassCross > 0.001) {
          float wave = sin(r * 16.0 - uGlassCross * 5.0) * 0.0038 * uGlassCross;
          vec2 dir = r > 0.0001 ? centered / r : vec2(0.0);
          baseUV += dir * (wave + r2 * 0.013 * uGlassCross);

          float chroma = 0.0024 * uGlassCross * (0.25 + r * 1.1);
          col = vec3(
            sampleScene(baseUV + dir * chroma).r,
            sampleScene(baseUV).g,
            sampleScene(baseUV - dir * chroma).b
          );
          float edgeGlow = smoothstep(0.28, 0.74, r) * uGlassCross;
          col += mix(vec3(0.45, 0.74, 1.05), vec3(1.0, 0.86, 0.58), 0.42) * edgeGlow * 0.14;
        } else {
          col = sampleScene(baseUV);
        }

        // Read hardware depth buffer for true Depth of Field & Camera Motion Blur!
        float rawDepth = texture2D(tDepth, clamp(baseUV, 0.001, 0.999)).x;
        float viewZ = linearizeDepth(rawDepth);

        // 2. TRUE DEPTH OF FIELD (12-tap Golden-Angle Circular Bokeh Disk!)
        // Softly blurs out-of-focus foreground desk props (books/watch/pen) & distant study backdrop
        // while keeping the focal subject (snow globe, brass plaque, city & crisp falling snow!) razor-sharp!
        if (uAperture > 0.0001 && rawDepth < 0.9985) {
          float coc = abs(viewZ - uFocusDist) / max(viewZ, 0.5);
          // Generous sharp focal zone (0.24) so the entire snow globe + brass plaque stays 100% crisp,
          // while foreground books/watch & far study wall/window melt into creamy cinema bokeh!
          float nearBoost = viewZ < uFocusDist ? 1.45 : 0.72;
          float blurPx = clamp((coc - 0.24) * uAperture * nearBoost, 0.0, 7.0);
          if (blurPx > 0.35) {
            vec3 acc = col;
            float wSum = 1.0;
            for (int k = 1; k <= 12; k++) {
              float fk = float(k);
              float ang = fk * 2.3999632;
              float rad = sqrt(fk / 12.0) * blurPx;
              vec2 off = vec2(cos(ang), sin(ang)) * rad * texel;
              vec2 sUV = clamp(baseUV + off, 0.001, 0.999);
              float sZ = linearizeDepth(texture2D(tDepth, sUV).x);
              float sCoc = abs(sZ - uFocusDist) / max(sZ, 0.5);
              float w = (sZ >= viewZ - 0.5 || sCoc > 0.24) ? 1.0 : 0.16;
              acc += sampleScene(sUV) * w;
              wSum += w;
            }
            col = acc / wSum;
          }
        }

        // 3. TRUE PER-PIXEL CAMERA VELOCITY MOTION BLUR (Ultra-Silky 180-degree Cinema Shutter!)
        // Skips far sky/snow-only pixels (rawDepth >= 0.995) so crisp falling snowflakes never streak into dots!
        if (uMotionBlur > 0.001 && rawDepth < 0.994) {
          vec4 ndc = vec4(baseUV * 2.0 - 1.0, rawDepth * 2.0 - 1.0, 1.0);
          vec4 worldPos = uInvViewProj * ndc;
          worldPos /= max(worldPos.w, 0.0001);
          vec4 prevClip = uPrevViewProj * worldPos;
          vec2 prevUV = (prevClip.xy / max(prevClip.w, 0.0001)) * 0.5 + 0.5;
          vec2 vel = (baseUV - prevUV) * uMotionBlur;
          float vLen = length(vel);
          if (vLen > 0.0003) {
            // Subtle silky film shutter clamp (max ~5-6px) — smooth motion without double-image ghosting!
            if (vLen > 0.0030) vel *= (0.0030 / vLen);
            vec3 mbAcc = col * 1.8;
            float mbW = 1.8;
            for (int m = -4; m <= 4; m++) {
              if (m == 0) continue;
              float fm = float(m) / 4.0;
              float wt = 1.0 - abs(fm) * 0.45;
              mbAcc += sampleScene(baseUV + vel * fm * 0.5) * wt;
              mbW += wt;
            }
            col = mbAcc / mbW;
          }
        }

        // 4. HIGH-CONTRAST CINEMA SPLIT GRADE:
        // Deep rich velvet blacks, cool cobalt-blue nocturnal shadows cleanly separated from warm amber tungsten highs!
        // Gentle toe crush for deep true blacks (eliminates hazy lifted greys!)
        col = max(col - vec3(0.007, 0.006, 0.004), 0.0) / 0.993;

        float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
        vec3 coldShadow = vec3(0.90, 0.96, 1.10);
        vec3 warmHigh   = vec3(1.06, 1.00, 0.92);
        col *= mix(coldShadow, warmHigh, smoothstep(0.06, 0.62, luma));

        // Rich cinema S-curve contrast punch + subtle saturation lift
        vec3 sCurve = col * col * (3.0 - 2.0 * col);
        col = mix(col, sCurve, 0.24);
        float luma2 = dot(col, vec3(0.2126, 0.7152, 0.0722));
        col = mix(vec3(luma2), col, 1.12);

        // 5. Organic Cinema Lens Vignette
        float vig = 1.0 - r2 * uVignette * 1.68;
        col *= clamp(vig, 0.40, 1.0);

        // 6. Ultra-Fine Deterministic 35mm Film Grain
        float g = (hash12(gl_FragCoord.xy + fract(uTime * 17.31) * 512.0) - 0.5) * uGrain;
        col = max(col + g, 0.0);

        // 7. Smooth Cosine Fade-to-Black (28.00 s -> 30.00 s)
        col *= uFade;

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  };

  return new ShaderPass(shader);
}
