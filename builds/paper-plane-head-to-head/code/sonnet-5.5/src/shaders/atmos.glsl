// ---- atmosphere: sky, clouds, baked-volume access, dust / haze integration ----
uniform float uTime0;
uniform float uShutterDt;

const vec3 SUN_COL = vec3(1.0, 0.70, 0.40) * 3.6;    // radiance scale of sun-lit Lambert (albedo * NdotL * SUN_COL)
const float SUN_COS = 0.99996;                         // cos of the sun's visible angular radius (about 0.5 degree)

uniform float uHazeK;
float hg(float g, float c) { float g2 = g * g; return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * c, 1.5)); }
float phaseSun(float c) { return 0.56 * hg(0.70, c) + 0.44 * hg(-0.18, c); }

vec3 skyBase(vec3 rd) {
  float y = max(rd.y, 0.0);
  float sa = clamp(dot(rd, uSunDir), -1.0, 1.0);
  vec3 zenith = vec3(0.05, 0.12, 0.33);
  vec3 midc = vec3(0.26, 0.31, 0.50);
  vec3 horizon = vec3(0.78, 0.38, 0.20);
  float h = pow(1.0 - y, 3.2);
  vec3 col = mix(zenith, midc, pow(1.0 - y, 2.0));
  float sunSide = 0.45 + 0.55 * smoothstep(-0.4, 1.0, sa);
  col = mix(col, horizon * sunSide + vec3(0.12, 0.10, 0.20) * (1.0 - sunSide), h);
  float sg = max(sa, 0.0);
  col += vec3(1.0, 0.50, 0.20) * (0.16 * pow(sg, 5.0) + 0.30 * pow(sg, 24.0) + 0.9 * pow(sg, 200.0));
  return col;
}

vec4 cloudLayer(vec3 ro, vec3 rd, float time) {
  if (rd.y < 0.015) return vec4(0.0);
  float t = (1700.0 - ro.y) / rd.y;
  vec2 p = ro.xz + rd.xz * t;
  vec2 q = p * 0.00055 + vec2(time * 0.0009, 0.0);
  float n1 = fbm2(q * vec2(1.0, 1.9) + 4.0, 5);
  vec2 sh = normalize(uSunDir.xz) * 0.012;
  float n2 = fbm2((q + sh) * vec2(1.0, 1.9) + 4.0, 5);
  float dens = sstep(0.50, 0.74, n1);
  float shade = clamp(0.55 + (n1 - n2) * 7.0, 0.0, 1.0);
  float sa = max(dot(rd, uSunDir), 0.0);
  vec3 lit = vec3(1.0, 0.58, 0.34) * 1.7 + vec3(1.0, 0.7, 0.4) * pow(sa, 6.0) * 1.6;
  vec3 dark = vec3(0.30, 0.22, 0.34);
  vec3 col = mix(dark, lit, shade);
  col += vec3(1.0, 0.7, 0.42) * pow(sa, 10.0) * (1.0 - dens) * dens * 3.0;
  float a = dens * sstep(0.015, 0.20, rd.y) * 0.92;
  return vec4(col * a, a);
}

vec3 skyColor(vec3 ro, vec3 rd, bool disc, float time) {
  vec3 col = skyBase(rd);
  vec4 cl = cloudLayer(ro, rd, time);
  col = col * (1.0 - cl.a) + cl.rgb;
  if (disc) {
    float cs = dot(rd, uSunDir);
    float k = (1.0 - cs) / (1.0 - SUN_COS);
    float d = 1.0 - sstep(0.75, 1.0, k);
    float limb = 0.62 + 0.38 * sqrt(max(1.0 - k, 0.0));
    col += vec3(1.0, 0.80, 0.52) * 26.0 * d * limb * (1.0 - 0.8 * cl.a);
  }
  return col;
}

// colour of far haze: low sky in the view direction
vec3 hazeColor(vec3 rd) {
  return skyBase(normalize(vec3(rd.x, abs(rd.y) * 0.35 + 0.015, rd.z)));
}

// ambient light helpers
vec3 skyAmbient(vec3 n) {
  float w = n.y * 0.5 + 0.5;
  vec3 up = vec3(0.30, 0.40, 0.66) * 0.62;
  vec3 hor = vec3(0.90, 0.55, 0.36) * 0.50;
  vec3 c = mix(hor, up, w * w);
  c += vec3(1.0, 0.50, 0.24) * 0.22 * max(dot(n, uSunDir) * 0.5 + 0.5, 0.0);
  return c;
}
const vec3 BOUNCE_COL = vec3(0.95, 0.40, 0.17);

// baked volume: R sun visibility, G sky visibility, B bounce-lit amount, A rock flag (canyon coordinates u,y,z)
vec4 volSample(vec3 p, in Prof P) {
  float u = p.x - P.xc;
  vec3 uvw = vec3((u - VB_U0) / (VB_U1 - VB_U0), (p.y - VB_Y0) / (VB_Y1 - VB_Y0), (p.z - VB_Z0) / (VB_Z1 - VB_Z0));
  if (any(lessThan(uvw, vec3(0.0))) || any(greaterThan(uvw, vec3(1.0)))) {
    // outside the baked box: open sky above the plateau, otherwise assume lit haze
    return vec4(1.0, 1.0, 0.0, 0.0);
  }
  vec4 v = textureLod(uVol, uvw, 0.0);
  return vec4(v.x, v.y, v.z * 0.5, v.w);
}

const vec3 DUST_WIND = vec3(0.32, 0.05, 0.22);
float hazeDensity(vec3 p, float time, in Prof P) {
  float base = 0.0014 * exp(-max(p.y, 0.0) / 22.0) + 0.0005;
  float n = noise3(p * 0.28 + DUST_WIND * time);
  float n2 = noise3(p * 1.05 - DUST_WIND * time * 0.7);
  float cloud = sstep(0.36, 0.78, n * 0.7 + n2 * 0.3);
  float vertical = sstep(TOP_Y - 0.2, TOP_Y - 5.0, p.y);
  float amp = mix(0.0021, 0.019, P.slot);
  // mist near the water
  float mist = exp(-max(p.y, 0.0) / 0.9) * 0.005 * P.open * sstep(46.0, 70.0, p.z);
  return (base + amp * (0.22 + 0.95 * cloud) * vertical + mist * (0.4 + 0.6 * n2)) * uHazeK;
}

// single-scattering integration of haze + dust + sun shafts along a primary ray
void integrateVolume(vec3 ro, vec3 rd, float tEnd, float jit, float time, out vec3 L, out float T) {
  float tMax = min(tEnd, 105.0);
  L = vec3(0.0); T = 1.0;
  float cs = dot(rd, uSunDir);
  float ph = phaseSun(cs);
  vec3 sunL = SUN_COL * PI * ph;
  float invN = 1.0 / float(VOL_STEPS);
  for (int i = 0; i < VOL_STEPS; i++) {
    float sj = (float(i) + jit) * invN;
    float t = tMax * sj * sj;
    float dt = tMax * 2.0 * sj * invN;
    vec3 p = ro + rd * t;
    Prof P = getProf(p.z);
    float dens = hazeDensity(p, time, P);
    vec4 vs = volSample(p, P);
    vec3 amb = skyAmbient(vec3(0.0, 1.0, 0.0)) * vs.y * 0.9 + BOUNCE_COL * SUN_COL * vs.z * 0.42;
    vec3 Ls = (sunL * vs.x + amb) * 0.92;
    float a = 1.0 - exp(-dens * dt);
    L += T * Ls * a;
    T *= 1.0 - a;
  }
  if (tEnd > tMax) {
    // analytic far haze: exponential height fog, coloured by the low sky
    float s0 = 0.0014 + 0.0005, H = 22.0;
    float ya = ro.y + rd.y * tMax, yb = ro.y + rd.y * min(tEnd, 2600.0);
    float dtf = min(tEnd, 2600.0) - tMax;
    float tau;
    if (abs(rd.y) > 0.002) tau = s0 * H / rd.y * (exp(-max(ya, 0.0) / H) - exp(-max(yb, 0.0) / H)); else tau = s0 * exp(-max(ya, 0.0) / H) * dtf;
    tau = abs(tau) * uHazeK;
    if (tEnd < 2000.0) tau += 0.00035 * dtf;
    float a = 1.0 - exp(-tau);
    vec3 fc = hazeColor(rd) * 0.70 + SUN_COL * PI * ph * 0.012;
    L += T * fc * a;
    T *= 1.0 - a;
  }
}

// ---------- drifting dust motes and water spray: tiny lit spheres found by walking a 3D grid along the ray ----------
vec3 moteField(vec3 ro, vec3 rd, float tEnd, float time, vec3 sunD) {
  float tMax = min(tEnd, 15.0);
  vec3 drift = vec3(0.26, 0.035, 0.19) * time + vec3(0.05 * sin(time * 0.7), 0.04 * sin(time * 0.43 + 1.0), 0.05 * cos(time * 0.55));
  float gust = exp(-pow((time - 1.75) / 0.8, 2.0));
  drift += vec3(0.35, 0.18, 1.0) * 1.4 * sstep(1.0, 2.8, time);
  vec3 o = ro - drift;
  const float cs = 0.50;
  vec3 sgn = vec3(rd.x >= 0.0 ? 1.0 : -1.0, rd.y >= 0.0 ? 1.0 : -1.0, rd.z >= 0.0 ? 1.0 : -1.0);
  vec3 inv = 1.0 / (abs(rd) + 1e-9) * sgn;
  ivec3 cell = ivec3(floor(o / cs));
  ivec3 stp = ivec3(sgn);
  vec3 tDelta = abs(cs * inv);
  vec3 nextB = (vec3(cell) + max(sgn, 0.0)) * cs;
  vec3 tNext = (nextB - o) * inv;
  vec3 acc = vec3(0.0);
  float cs_ = dot(rd, uSunDir);
  float ph = phaseSun(cs_);
  for (int i = 0; i < 44; i++) {
    uint h = pcg(uint(cell.x) * 73856093u ^ pcg(uint(cell.y) * 19349663u ^ pcg(uint(cell.z) * 83492791u + 5u)));
    float pres = float(h & 1023u) * (1.0 / 1023.0);
    vec3 c = (vec3(cell) + vec3(float((h >> 10u) & 1023u), float((h >> 20u) & 1023u), float(pcg(h) & 1023u)) * (1.0 / 1023.0)) * cs;
    if (pres < 0.55) {
      vec3 wp = c + drift;
      Prof P = getProf(wp.z);
      float spray = exp(-max(wp.y, 0.0) / 0.9) * P.open * sstep(50.0, 70.0, wp.z) * step(wp.y, 2.5) * step(-0.2, wp.y);
      float ledge = gust * exp(-max(wp.y - TOP_Y, 0.0) / 0.30) * step(TOP_Y - 0.06, wp.y) * (1.0 - sstep(3.0, 7.0, abs(wp.z - 2.0)));
      float pp = 0.05 + 0.22 * P.slot + 0.30 * spray + 0.55 * ledge;
      float inside = sstep(TOP_Y - 0.2, TOP_Y - 3.0, wp.y);
      if (pres < pp * inside) {
        float tc = dot(c - o, rd);
        if (tc > 0.04 && tc < tMax) {
          float d = length(o + rd * tc - c);
          float rr = mix(0.0030, 0.0085, float(pcg(h + 7u) & 255u) * (1.0 / 255.0)) * (1.0 + 1.2 * spray);
          float foot = tc * 0.0007;
          float re = max(rr, foot);
          if (d < re) {
            float cover = (rr * rr) / (re * re);
            float edge = 1.0 - sstep(0.55, 1.0, d / re);
            vec4 vs = volSample(wp, P);
            vec3 lit = SUN_COL * vs.x * (0.18 + 2.2 * ph) + skyAmbient(vec3(0.0, 1.0, 0.0)) * vs.y * 0.35;
            vec3 tint = mix(mix(vec3(1.0, 0.86, 0.68), vec3(0.95, 0.66, 0.40), clamp(ledge * 4.0, 0.0, 1.0)), vec3(0.85, 0.95, 1.0), spray);
            float twinkle = 0.65 + 0.35 * sin(time * (4.0 + float(h & 7u)) + float(h & 255u));
            acc += tint * lit * cover * edge * twinkle * exp(-0.012 * tc) * (1.0 + 1.5 * spray);
          }
        }
      }
    }
    float tn = min(tNext.x, min(tNext.y, tNext.z));
    if (tn > tMax) break;
    if (tNext.x <= tNext.y && tNext.x <= tNext.z) { cell.x += stp.x; tNext.x += tDelta.x; }
    else if (tNext.y <= tNext.z) { cell.y += stp.y; tNext.y += tDelta.y; }
    else { cell.z += stp.z; tNext.z += tDelta.z; }
  }
  return acc;
}
