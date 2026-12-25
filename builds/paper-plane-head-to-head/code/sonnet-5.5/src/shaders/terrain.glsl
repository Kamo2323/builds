// ---- terrain: signed distance field of the canyon (air positive), marching, shadows, materials ----
uniform vec2 uRestXZ;

int lodOct(float t) { return int(clamp(7.6 - log2(1.0 + t * 0.35), 3.0, 7.0)); }

// bed-by-bed recession of the wall: resistant caps overhang weak recessed beds
float strataRec(float yy, float zc, int oct) {
  float a = yy / 2.15 + 0.35 * sin(zc * 0.071);
  float id = floor(a), f = fract(a);
  float hs = hash2i(ivec2(int(id), 11)), hp = hash2i(ivec2(int(id) - 1, 11));
  float rec = 0.12 + 0.55 * hs, recp = 0.12 + 0.55 * hp;
  float r = rec * pow(sstep(0.16, 0.98, f), 1.5) + recp * (1.0 - sstep(0.0, 0.16, f));
  float a2 = yy / 0.47 + 1.7 * sin(zc * 0.13);
  float id2 = floor(a2), f2 = fract(a2);
  float h2 = hash2i(ivec2(int(id2), 29)), h2p = hash2i(ivec2(int(id2) - 1, 29));
  r += (0.03 + 0.10 * h2) * pow(sstep(0.2, 0.98, f2), 1.3) + (0.03 + 0.10 * h2p) * (1.0 - sstep(0.0, 0.2, f2));
  if (oct >= 5) {
    float a3 = yy / 0.092 + 0.8 * sin(zc * 0.31);
    float id3 = floor(a3), f3 = fract(a3);
    float h3 = hash2i(ivec2(int(id3), 53)), h3p = hash2i(ivec2(int(id3) - 1, 53));
    r += 0.014 * h3 * sstep(0.25, 0.95, f3) + 0.014 * h3p * (1.0 - sstep(0.0, 0.25, f3));
  }
  return r;
}

// half width of the canyon at height y for one side (wall surface = |u| = W)
float wallW(float z, float y, float side, in Prof P, int oct) {
  float hh = max(y - P.fl, 0.0);
  float W = P.w0 + P.taper * min(hh, 32.0);
  float s7 = side * 7.31;
  float amp1 = mix(0.9, 3.0, P.open);
  W += (noise2(vec2(z * 0.052 + s7, y * 0.045 + 3.1)) - 0.5) * 2.0 * amp1;
  float warp = (noise2(vec2(z * 0.11 + s7, y * 0.2)) - 0.5) * 2.0;
  float amp2 = mix(0.55, 1.5, P.open);
  W += (fbm2(vec2(z * 0.33 + warp * 0.9 + s7 * 3.0, y * 0.75), max(oct - 1, 2)) - 0.5) * 2.0 * amp2;
  float yy = y + (noise2(vec2(z * 0.035 + s7, 1.7)) - 0.5) * 3.0;
  W += mix(0.85, 1.35, P.open) * strataRec(yy, z + s7 * 13.0, oct);
  return 0.9 + smax(W - 0.9, 0.0, 0.25);
}

float topH(vec2 xz, float uAbs, int oct) {
  float sw = (noise2(xz * 0.017) - 0.5) * 3.6 + (noise2(xz * 0.061 + 4.0) - 0.5) * 1.1;
  float farM = sstep(55.0, 140.0, uAbs);
  float b = noise2(xz * 0.0052 + vec2(3.3, 9.1));
  sw += farM * (sstep(0.52, 0.66, b) * 26.0 + (b - 0.5) * 14.0);
  float pad = 1.0 - sstep(0.9, 4.8, length(xz - uRestXZ));
  float h = TOP_Y + sw * (1.0 - pad);
  h += (fbm2(xz * 1.7, max(oct - 2, 1)) - 0.5) * 0.10 * (1.0 - 0.6 * pad);
  if (oct >= 5) {
    h += (fbm2(xz * 9.0, max(oct - 3, 1)) - 0.5) * 0.014;
    // wind ripples in the sand drift around the ledge
    float sand = sstep(0.50, 0.72, noise2(xz * 0.7 + 2.0)) * (0.25 + 0.75 * pad);
    float rp = sin((dot(xz, vec2(0.93, 0.36)) + 0.5 * noise2(xz * 1.1)) * 120.0);
    h += sand * 0.0016 * (rp * 0.5 + 0.5);
  }
  return h;
}

float floorH(float u, float z, in Prof P, int oct) {
  float q = u - P.rq;
  float rw = max(P.rw, 0.001);
  float ch = P.rw > 0.5 ? sstep(rw * 0.55, rw * 1.18, abs(q)) : 1.0;
  float depth = -0.20 - 1.55 * (1.0 - sstep(0.0, rw * 0.95, abs(q)));
  float bankTop = P.fl + 0.035 * max(abs(u) - 2.0, 0.0);
  float h = mix(depth, bankTop, ch);
  float calm = 1.0 - 0.85 * exp(-(((z - SLAB_Z) * (z - SLAB_Z)) / 40.0 + ((u - SLAB_U) * (u - SLAB_U)) / 30.0));
  h += (fbm2(vec2(u, z) * 0.9, max(oct - 2, 1)) - 0.5) * 0.35 * (0.4 + 0.6 * ch) * calm;
  if (oct >= 4) {
    h += (noise2(vec2(u, z) * 9.0) - 0.5) * 0.012;
    float rp = sin((z + 0.6 * noise2(vec2(u, z) * 0.7)) * 55.0 + u * 6.0);
    h += ch * 0.0045 * rp * (0.5 + 0.5 * noise2(vec2(u, z) * 0.5));
  }
  return h;
}

float slabD(vec3 p, in Prof P) {
  float u = p.x - P.xc;
  vec2 d = vec2(u - SLAB_U, p.z - SLAB_Z);
  vec2 r = vec2(0.8192 * d.x - 0.5736 * d.y, 0.5736 * d.x + 0.8192 * d.y);
  // irregular, weathered outline: low-frequency lobes plus a little roughness
  float ang = atan(r.y, r.x);
  float lobe = (noise2(vec2(ang * 1.7, 3.0)) - 0.5) * 0.85 + (noise2(vec2(ang * 5.0, 9.0)) - 0.5) * 0.22;
  vec3 b = vec3(SLAB_HU + lobe, 0.30, SLAB_HZ + lobe * 0.8);
  // top surface tilts very slightly towards the water and has a few shallow pits
  vec3 q = vec3(r.x, p.y - (SLAB_TOP - 0.30) - 0.012 * r.x - (noise2(r * 5.0) - 0.5) * 0.006, r.y);
  vec3 e = abs(q) - b + 0.20;
  float dd = length(max(e, 0.0)) + min(max(e.x, max(e.y, e.z)), 0.0) - 0.20;
  dd += (noise2(r * 11.0 + p.y * 4.0) - 0.5) * 0.012;
  return dd * 0.85;
}

// scattered boulders in the river reach (canyon coordinates, 5 m cells, flattened noisy spheres)
float boulderD(vec3 p, in Prof P, float u) {
  float zr = sstep(56.0, 66.0, p.z) * (1.0 - sstep(180.0, 220.0, p.z));
  if (zr <= 0.0) return 1e3;
  vec2 g = vec2(u, p.z) / 5.0;
  vec2 base = floor(g - 0.5);
  float d = 1e3;
  for (int j = 0; j < 2; j++) {
    for (int i = 0; i < 2; i++) {
      ivec2 c = ivec2(base) + ivec2(i, j);
      float h0 = hash2i(c + ivec2(101, 7));
      if (h0 > 0.40) continue;
      vec2 jit = vec2(hash2i(c + ivec2(5, 31)), hash2i(c + ivec2(77, 13))) - 0.5;
      vec2 ctr = (vec2(c) + 0.5 + jit * 0.7) * 5.0;
      float r = 0.28 + 0.62 * hash2i(c + ivec2(9, 2));
      // keep the flight lane, the camera station and the landing slab clear of boulders
      if (ctr.y > 52.0 && ctr.y < 96.0 && abs(ctr.x - (P.rq - 0.55)) < 1.9 + r * 1.4) continue;
      if (length(ctr - vec2(-1.9, 88.0)) < 3.8 + r * 1.4) continue;
      float inR = 1.0 - sstep(P.rw * 0.8, P.rw * 1.1, abs(ctr.x - P.rq));
      float topY = mix(P.bankH + 0.15, -0.35 + 1.05 * hash2i(c + ivec2(3, 3)), inR);
      vec3 dp = vec3(u, p.y, p.z) - vec3(ctr.x, topY - r * 0.62, ctr.y);
      float ang = 6.2831853 * hash2i(c + ivec2(41, 17));
      float ca = cos(ang), sa = sin(ang);
      dp.xz = vec2(ca * dp.x - sa * dp.z, sa * dp.x + ca * dp.z);
      dp *= vec3(1.0 / (1.0 + 0.28 * hash2i(c + ivec2(8, 8))), 1.35, 1.0 / (0.85 + 0.15 * hash2i(c + ivec2(2, 6))));
      float n = (noise3(dp * (1.1 / r) + float(c.x) * 3.1) - 0.5) * 0.85 * r + (noise3(dp * (5.0 / r) + 7.0) - 0.5) * 0.16 * r;
      d = min(d, (length(dp) - r) * 0.6 + n);
    }
  }
  return d;
}

float mapT(vec3 p, int oct) {
  Prof P = getProf(p.z);
  float u = p.x - P.xc;
  float sc = inversesqrt(1.0 + P.dxc * P.dxc);
  float W;
  if (abs(u) < 0.8) {
    // blend the two wall profiles across the centreline so the field has no seam at u = 0
    W = mix(wallW(p.z, p.y, -1.0, P, oct), wallW(p.z, p.y, 1.0, P, oct), sstep(-0.8, 0.8, u));
  } else {
    W = wallW(p.z, p.y, u < 0.0 ? -1.0 : 1.0, P, oct);
  }
  float dWall = (W - abs(u)) * sc;
  float dFar = (0.9 + abs(u)) * sc;
  float F = floorH(u, p.z, P, oct);
  float dFloor = (p.y - F) * 0.8;
  float dAir = smin(min(dWall, dFar), dFloor, 0.6);
  float zh = HEAD_Z + 0.07 * u * u;
  dAir = min(dAir, (p.z - zh) * 0.85);
  float top = topH(p.xz, abs(u), oct);
  float d = smax(p.y - top, dAir, 0.5);
  if (p.y < 3.0 && abs(p.z - SLAB_Z) < 3.6) d = min(d, slabD(p, P));
  if (p.y < 3.0) d = min(d, boulderD(p, P, u));
  return d;
}

float marchT(vec3 ro, vec3 rd, float tmin, float tmax, int maxSteps, float stepScale) {
  float t = tmin, tprev = tmin, d = 1.0;
  for (int i = 0; i < 512; i++) {
    if (i >= maxSteps) break;
    vec3 p = ro + rd * t;
    int oct = lodOct(t);
    d = mapT(p, oct);
    float eps = 0.00025 + t * 0.00040;
    if (d < eps) {
      if (d < -eps * 0.5) {
        float a = tprev, b = t;
        for (int k = 0; k < 6; k++) {
          float m = 0.5 * (a + b);
          if (mapT(ro + rd * m, oct) < 0.0) b = m; else a = m;
        }
        return 0.5 * (a + b);
      }
      return t;
    }
    tprev = t;
    t += max(d * stepScale, eps * 0.6);
    if (t > tmax) return -1.0;
  }
  return d < 0.02 * t ? t : -1.0;
}

vec3 calcNormal(vec3 p, float eps, int oct) {
  vec2 e = vec2(1.0, -1.0) * 0.5773 * eps;
  return normalize(e.xyy * mapT(p + e.xyy, oct) + e.yyx * mapT(p + e.yyx, oct) + e.yxy * mapT(p + e.yxy, oct) + e.xxx * mapT(p + e.xxx, oct));
}

float softShadowT(vec3 ro, vec3 rd, float tmax, float k) {
  float res = 1.0, t = 0.03;
  for (int i = 0; i < 56; i++) {
    float h = mapT(ro + rd * t, 4);
    res = min(res, k * h / t);
    t += clamp(h * 0.8, 0.02, 6.0);
    if (res < 0.002 || t > tmax) break;
  }
  res = clamp(res, 0.0, 1.0);
  return res * res * (3.0 - 2.0 * res);
}

float calcAO(vec3 p, vec3 n) {
  float occ = 0.0, sca = 1.0;
  for (int i = 0; i < 5; i++) {
    float h = 0.012 + 0.11 * float(i) * float(i) * 0.5;
    float d = mapT(p + n * h, 4);
    occ += (h - d) * sca;
    sca *= 0.82;
  }
  float fine = clamp(1.0 - 2.2 * occ, 0.0, 1.0);
  // wide-range occlusion for crevices
  float o2 = 0.0;
  for (int i = 0; i < 3; i++) {
    float h = 0.7 * pow(2.2, float(i));
    float d = mapT(p + n * h, 3);
    o2 += clamp((h - d) / h, 0.0, 1.0) * (0.45 - 0.1 * float(i));
  }
  return fine * clamp(1.0 - o2 * 0.9, 0.12, 1.0);
}

// ---------------- materials ----------------
struct Mat { vec3 albedo; float rough; float wet; float sandy; };

Mat materialT(vec3 p, vec3 n, float t, int oct) {
  Prof P = getProf(p.z);
  float u = p.x - P.xc;
  float s7 = 7.31 * (2.0 * sstep(-0.8, 0.8, u) - 1.0);   // smooth across the centreline: no colour seam
  float yy = p.y + (noise2(vec2(p.z * 0.035 + s7, 1.7)) - 0.5) * 3.0;
  float a = yy / 2.15 + 0.35 * sin((p.z + s7 * 13.0) * 0.071);
  float id = floor(a);
  float a2 = yy / 0.47 + 1.7 * sin((p.z + s7 * 13.0) * 0.13);
  float id2 = floor(a2);
  float h1 = hash2i(ivec2(int(id), 3)), h2 = hash2i(ivec2(int(id), 5)), h3 = hash2i(ivec2(int(id), 7)), h4 = hash2i(ivec2(int(id), 9));
  vec3 cRed = vec3(0.36, 0.112, 0.052), cOra = vec3(0.54, 0.205, 0.075), cSal = vec3(0.60, 0.30, 0.19), cCre = vec3(0.70, 0.49, 0.32), cDrk = vec3(0.19, 0.062, 0.045);
  vec3 c = mix(cRed, cOra, h1);
  c = mix(c, cSal, sstep(0.68, 0.95, h2));
  c = mix(c, cCre, sstep(0.86, 1.0, h3) * 0.85);
  c = mix(c, cDrk, sstep(0.72, 0.95, h4) * 0.65);
  float sub = hash2i(ivec2(int(id2), 41));
  c *= 0.86 + 0.28 * sub;
  float lam = sin(yy * 52.0 + noise2(vec2(p.z * 3.0, yy * 5.0)) * 5.0) * 0.5 + 0.5;
  c *= 0.93 + 0.14 * lam * sstep(5.0, 1.0, t * 0.3);
  // broad colour drift along the wall
  c *= 0.9 + 0.2 * noise2(vec2(p.z * 0.06 + s7, p.y * 0.05));
  // flat tops (plateau, benches, banks): no bedding colours, one broad slickrock tone with slow variation
  float flatTop = sstep(0.62, 0.86, n.y);
  vec3 topC = mix(vec3(0.44, 0.165, 0.07), vec3(0.58, 0.27, 0.13), noise2(p.xz * 0.35 + 5.0)) * (0.86 + 0.28 * noise2(p.xz * 1.9));
  c = mix(c, topC, flatTop);
  // desert varnish streaks run down the wall
  float vs = sstep(0.60, 0.80, noise2(vec2((p.z + s7 * 13.0) * 1.15, p.y * 0.065 + 1.3)));
  vs *= sstep(0.55, 0.15, abs(n.y));
  c = mix(c, vec3(0.045, 0.034, 0.030), vs * 0.78);
  // sand on flat surfaces
  float sandAmt0 = sstep(0.62, 0.92, n.y) * sstep(0.50, 0.72, noise2(p.xz * 0.7 + 2.0)) * (0.55 + 0.45 * noise2(p.xz * 5.0));
  float sandAmt = sandAmt0;
  vec3 sandC = vec3(0.64, 0.41, 0.23) * (0.9 + 0.2 * noise2(p.xz * 14.0));
  c = mix(c, sandC, sandAmt);
  // the landing slab: smooth pale slickrock
  if (p.y < 1.2 && abs(p.z - SLAB_Z) < 3.0) {
    float sd = slabD(p, P);
    float onSlab = 1.0 - sstep(0.0, 0.05, sd);
    vec3 slabC = mix(vec3(0.27, 0.185, 0.15), vec3(0.36, 0.24, 0.18), noise2(p.xz * 2.2)) * (0.85 + 0.3 * noise2(p.xz * 7.0)) * (0.92 + 0.08 * sin(p.y * 90.0 + noise2(p.xz * 2.0) * 3.0));
    c = mix(c, slabC, onSlab);
  }
  // sparkling grain at close range
  float grainFade = sstep(4.0, 0.4, t);
  float g = noise3(p * 520.0);
  c *= 1.0 + (g - 0.5) * 0.18 * grainFade;
  c *= 1.0 + (noise3(p * 80.0) - 0.5) * 0.16 * sstep(10.0, 1.0, t);
  // wet band near the waterline
  float wetN = noise2(p.xz * 3.0 + 9.0);
  float wet = (1.0 - sstep(0.0, 0.55 + 0.35 * wetN, p.y)) * sstep(40.0, 52.0, p.z + 2.0 * u) * 0.0;
  wet = (1.0 - sstep(0.02, 0.50 + 0.25 * wetN, p.y)) * step(-0.2, p.y);
  if (P.rw > 0.5) wet *= 1.0 - sstep(0.25, 1.3, abs(u - P.rq) - P.rw);
  c *= mix(1.0, 0.52, wet);
  Mat m; m.albedo = c; m.rough = mix(0.88, 0.28, wet) * mix(1.0, 0.8, sandAmt * 0.0); m.wet = wet; m.sandy = sandAmt;
  return m;
}

// micro relief: perturb the macro normal with cheap noise gradients (grains, pits)
vec3 bumpNormal(vec3 p, vec3 n, float t, float sandy) {
  float fade = sstep(14.0, 1.5, t);
  if (fade <= 0.001) return n;
  const float e = 0.0035;
  float f1 = 22.0, f2 = 95.0;
  float c1 = noise3(p * f1);
  vec3 g1 = vec3(noise3((p + vec3(e, 0.0, 0.0)) * f1) - c1, noise3((p + vec3(0.0, e, 0.0)) * f1) - c1, noise3((p + vec3(0.0, 0.0, e)) * f1) - c1) / e;
  float c2 = noise3(p * f2);
  vec3 g2 = vec3(noise3((p + vec3(e, 0.0, 0.0)) * f2) - c2, noise3((p + vec3(0.0, e, 0.0)) * f2) - c2, noise3((p + vec3(0.0, 0.0, e)) * f2) - c2) / e;
  vec3 g = g1 * 0.0028 + g2 * 0.0008 * sstep(5.0, 0.8, t);
  g -= n * dot(g, n);
  return normalize(n - g * fade * (1.0 - 0.5 * sandy));
}
