// ---- scene pass: one accumulation sample per pixel (jittered position, lens, shutter time) ----
uniform vec2 uRes;
uniform vec3 uCam0P, uCam0F, uCam0R, uCam0U;
uniform vec3 uCam1P, uCam1F, uCam1R, uCam1U;
uniform float uTanH, uFocus, uAperture;
uniform float uPass, uNPass, uFrame, uDbg;
uniform vec2 uJitSeq, uLensSeq;

out vec4 fragColor;

float rnd(inout uint s) { s = pcg(s); return float(s) * (1.0 / 4294967295.0); }

vec2 hexSample(vec2 u) {
  float s = floor(u.x * 6.0);
  float fx = fract(u.x * 6.0);
  float a0 = s * (TAU / 6.0), a1 = (s + 1.0) * (TAU / 6.0);
  vec2 v0 = vec2(cos(a0), sin(a0)), v1 = vec2(cos(a1), sin(a1));
  return sqrt(fx) * ((1.0 - u.y) * v0 + u.y * v1);
}

vec3 shadeLite(vec3 p, vec3 n, vec3 albedo) {
  Prof P = getProf(p.z);
  vec4 vs = volSample(p + n * 0.35, P);
  float ndl = max(dot(n, uSunDir), 0.0);
  return albedo * (SUN_COL * ndl * vs.x + skyAmbient(n) * vs.y * 0.85 + BOUNCE_COL * SUN_COL * vs.z * 0.42);
}

vec3 fogLite(vec3 col, float dist, vec3 rd) {
  float a = 1.0 - exp(-dist * 0.0042);
  return mix(col, hazeColor(rd) * 0.9, a);
}

// full-quality shading of a rock / sand / wet-rock surface
vec3 shadeTerrain(vec3 p, vec3 rd, float t, vec3 sunD, float tau, float time) {
  int oct = lodOct(t);
  float neps = 0.0003 + t * 0.0005;
  vec3 n = calcNormal(p, neps, min(oct + 1, 7));
  Mat mat = materialT(p, n, t, oct);
  vec3 nm = bumpNormal(p, n, t, mat.sandy);
  float ao = calcAO(p + n * 0.003, n);
  if (distance(p, uPlaneC) < 0.55) {
    // contact occlusion under the paper: a few short rays towards the plane ground it on the rock
    float occ = 0.0;
    vec3 t1 = normalize(cross(n, vec3(0.0, 0.0, 1.0)) + vec3(0.0, 0.001, 0.0));
    vec3 t2 = cross(n, t1);
    for (int k = 0; k < 8; k++) {
      float a = 6.2831853 * (float(k) + 0.31) / 8.0;
      float e = 0.30 + 0.55 * fract(float(k) * 0.618 + 0.2);
      vec3 dir = normalize(n * e + (t1 * cos(a) + t2 * sin(a)) * (1.0 - 0.5 * e));
      PHit hh;
      if (hitPlane(p + n * 0.004, dir, tau, 0.32, hh)) occ += 1.0;
    }
    ao *= 1.0 - 0.65 * occ / 8.0;
  }
  float ndl = max(dot(nm, sunD), 0.0);
  float sh = 0.0;
  if (dot(n, sunD) > -0.15) sh = softShadowT(p + n * (0.004 + t * 0.0008), sunD, 130.0, 15.0);
  if (distance(p, uPlaneC) < 5.0 && sh > 0.0) {
    if (shadowPlane(p + n * 0.004, sunD, tau)) sh *= 0.30;
  }
  Prof P = getProf(p.z);
  vec4 vs = volSample(p + n * 0.5, P);
  vec3 skyL = skyAmbient(nm) * vs.y;
  vec3 bounceL = BOUNCE_COL * SUN_COL * vs.z * 0.44 * (0.65 + 0.35 * (1.0 - nm.y * 0.5));
  if (uDbg > 0.5) {
    if (uDbg < 1.5) return mat.albedo;
    if (uDbg < 2.5) return vec3(sh);
    if (uDbg < 3.5) return vec3(ao);
    if (uDbg < 4.5) return vs.xyz;
    return nm * 0.5 + 0.5;
  }
  // bounce from the lit walls opposite fills the cast shadows with warm light
  vec3 sunTerm = SUN_COL * ndl * (vec3(sh) + (1.0 - sh) * 0.10 * vec3(1.0, 0.66, 0.44));
  vec3 diff = mat.albedo * (sunTerm + (skyL * 0.85 + bounceL) * ao);
  // GGX sun highlight
  vec3 hv = normalize(sunD - rd);
  float nh = max(dot(nm, hv), 0.0), nv = max(dot(nm, -rd), 0.05), vh = max(dot(-rd, hv), 0.0);
  float a = mat.rough * mat.rough, a2 = a * a;
  float dd = nh * nh * (a2 - 1.0) + 1.0;
  float D = a2 / (PI * dd * dd);
  float F = 0.04 + 0.96 * pow(1.0 - vh, 5.0);
  float k = a * 0.5;
  float G = (1.0 / (nv * (1.0 - k) + k)) * 0.5 / 0.5;
  vec3 spec = vec3(D * F * min(G, 6.0) * 0.25) * PI * SUN_COL * sh * ndl;
  // sky sheen on wet rock
  vec3 rr = reflect(rd, nm);
  float fr = 0.03 + 0.97 * pow(1.0 - nv, 5.0);
  vec3 sheen = skyAmbient(rr) * fr * (mat.wet * 1.5 + 0.15) * vs.y * ao;
  return diff + spec + sheen;
}

vec3 reflectedScene(vec3 ro, vec3 rd, float tau, float time) {
  // light-weight trace used by water reflections
  PHit ph;
  bool hp = hitPlane(ro, rd, tau, 60.0, ph);
  float tm = hp ? ph.t : 420.0;
  float t = marchT(ro, rd, 0.03, tm, 80, 0.75);
  if (hp && (t < 0.0 || ph.t < t)) {
    vec3 pp = ro + rd * ph.t;
    return shadePlane(ph, pp, rd, uSunDir, time);
  }
  if (t < 0.0) return skyColor(ro, rd, false, time);
  vec3 p = ro + rd * t;
  int oct = min(lodOct(t), 5);
  vec3 n = calcNormal(p, 0.002 + t * 0.002, oct);
  Mat m = materialT(p, n, t, oct);
  float sh = softShadowT(p + n * 0.01, uSunDir, 90.0, 16.0);
  Prof P = getProf(p.z);
  vec4 vs = volSample(p + n * 0.4, P);
  vec3 c = m.albedo * (SUN_COL * max(dot(n, uSunDir), 0.0) * sh + skyAmbient(n) * vs.y * 0.85 + BOUNCE_COL * SUN_COL * vs.z * 0.44);
  return fogLite(c, t, rd);
}

vec3 waterNormal(vec3 p, float dist, float time) {
  Prof P = getProf(p.z);
  vec2 fl = normalize(vec2(P.dxc, 1.0));
  vec2 cr = vec2(fl.y, -fl.x);
  float s = dot(p.xz, fl), c = dot(p.xz, cr);
  float speed = 0.9;
  float gs = 0.0, gc = 0.0;
  float fr[4] = float[4](0.85, 2.1, 5.2, 12.5);
  float am[4] = float[4](0.050, 0.022, 0.0095, 0.0042);
  for (int i = 0; i < 4; i++) {
    float f = fr[i];
    float w = am[i] / (1.0 + dist * f * 0.012);
    vec2 q = vec2((s - speed * time * (1.0 + 0.17 * float(i))) * f * 0.5, c * f) + vec2(float(i) * 7.3, float(i) * 3.1);
    float n0 = noise2(q);
    float ns = noise2(q + vec2(0.07, 0.0));
    float nc = noise2(q + vec2(0.0, 0.07));
    gs += w * (ns - n0) / 0.07 * f * 0.5;
    gc += w * (nc - n0) / 0.07 * f;
  }
  vec2 g = gs * fl + gc * cr;
  return normalize(vec3(-g.x * 6.0, 1.0, -g.y * 6.0));
}

vec3 shadeWater(vec3 ro, vec3 rd, float tw, float tau, float time, vec3 sunD) {
  vec3 p = vec3(ro.x + rd.x * tw, 0.0, ro.z + rd.z * tw);
  vec3 n = waterNormal(p, tw, time);
  float cosi = clamp(dot(n, -rd), 0.02, 1.0);
  float F = 0.02 + 0.98 * pow(1.0 - cosi, 5.0);
  vec3 rr = reflect(rd, n);
  rr.y = max(rr.y, 0.01);
  rr = normalize(rr);
  vec3 refl = reflectedScene(p + vec3(0.0, 0.01, 0.0), rr, tau, time);
  // refraction through the water column to the river bed
  vec3 rf = refract(rd, n, 1.0 / 1.33);
  Prof P = getProf(p.z);
  vec4 vsW = volSample(p + vec3(0.0, 0.3, 0.0), P);
  // the plane's shadow falls on the river bed and kills the glints it covers
  float plSh = 1.0;
  if (distance(p, uPlaneC) < 6.0 && shadowPlane(p + vec3(0.0, 0.01, 0.0), sunD, tau)) plSh = 0.25;
  vsW.x *= plSh;
  float tb = marchT(p, rf, 0.004, 16.0, 64, 0.8);
  vec3 bed = vec3(0.0);
  float depth = 14.0;
  if (tb > 0.0) {
    vec3 pb = p + rf * tb;
    vec3 nb = calcNormal(pb, 0.01, 4);
    Mat mb = materialT(pb, nb, tw + tb, 4);
    vec3 alb = mix(vec3(0.50, 0.37, 0.24), mb.albedo, 0.35);
    float shb = vsW.x * (0.4 + 0.6 * noise2(pb.xz * 3.0 - vec2(0.0, time * 0.9)));
    bed = alb * (SUN_COL * max(nb.y, 0.0) * shb + skyAmbient(nb) * vsW.y * 0.7);
    depth = tb;
  }
  vec3 absorb = vec3(1.05, 0.24, 0.16);
  vec3 trn = exp(-absorb * depth * 1.15);
  vec3 body = vec3(0.022, 0.20, 0.17) * (SUN_COL * 0.16 * vsW.x + skyAmbient(vec3(0, 1, 0)) * 0.5 * vsW.y);
  vec3 refr = bed * trn + body * (1.0 - exp(-depth * 0.55));
  vec3 col = mix(refr, refl, F);
  // sun glints
  vec3 hv = normalize(sunD - rd);
  float nh = max(dot(n, hv), 0.0);
  float a2 = 0.0016;
  float dd = nh * nh * (a2 - 1.0) + 1.0;
  float D = a2 / (PI * dd * dd);
  col += SUN_COL * vsW.x * D * F * 0.9 * min(1.0 / max(cosi, 0.15), 4.0) * 0.5;
  // foam hugging the rocks
  float dT = mapT(vec3(p.x, 0.03, p.z), 4);
  float fn = noise2(vec2(dot(p.xz, normalize(vec2(P.dxc, 1.0))) - 0.9 * time, dot(p.xz, vec2(1.0, -P.dxc)) * 0.9) * 5.0);
  float fm = (1.0 - sstep(0.02, 0.34 + 0.2 * fn, dT)) * sstep(0.30, 0.62, fn + (1.0 - sstep(0.0, 0.12, dT)) * 0.55);
  vec3 foamC = vec3(0.86, 0.88, 0.84) * (SUN_COL * 0.30 * vsW.x + skyAmbient(vec3(0, 1, 0)) * 0.9 * vsW.y);
  col = mix(col, foamC, clamp(fm, 0.0, 1.0) * 0.85);
  return col;
}

void main() {
  vec2 frag = gl_FragCoord.xy;
  uvec2 ip = uvec2(frag);
  uint frameS = uint(uFrame);
  uint pix = pcg(ip.x * 1973u + ip.y * 9277u + frameS * 26699u + 17u);
  vec2 off1 = vec2(hashf(pix), hashf(pix + 1u));
  vec2 off2 = vec2(hashf(pix + 2u), hashf(pix + 3u));
  uint seed = pcg(pix ^ (uint(uPass) * 2654435761u + 77u));
  vec2 jit = fract(uJitSeq + off1) - 0.5;
  vec2 lensU = fract(uLensSeq + off2);
  float tau = (uPass + rnd(seed)) / uNPass;

  vec3 cp = mix(uCam0P, uCam1P, tau);
  vec3 cf = normalize(mix(uCam0F, uCam1F, tau));
  vec3 cu = normalize(mix(uCam0U, uCam1U, tau));
  vec3 cr = normalize(cross(cf, cu));
  cu = cross(cr, cf);
  float asp = uRes.x / uRes.y;
  vec2 ndc = ((frag + jit) / uRes) * 2.0 - 1.0;
  vec3 rdp = normalize(cf + ndc.x * asp * uTanH * cr + ndc.y * uTanH * cu);
  vec3 fp = cp + rdp * (uFocus / dot(rdp, cf));
  vec2 lo = hexSample(lensU) * uAperture;
  vec3 ro = cp + cr * lo.x + cu * lo.y;
  vec3 rd = normalize(fp - ro);

  float time = uTime0 + tau * uShutterDt;
  // sun direction jittered over the solar disc (physically soft shadow penumbrae)
  vec3 sb, sc;
  basis(uSunDir, sb, sc);
  vec2 sd2 = hexSample(vec2(rnd(seed), rnd(seed))) * 0.0072;
  vec3 sunD = normalize(uSunDir + sb * sd2.x + sc * sd2.y);

  PHit ph;
  bool hp = hitPlane(ro, rd, tau, 600.0, ph);
  float tmaxT = hp ? ph.t : 700.0;
  float tT = marchT(ro, rd, 0.0, tmaxT, MAX_STEPS, 0.62);
  float tW = (rd.y < -1e-4 && ro.y > 0.0) ? (0.0 - ro.y) / rd.y : -1.0;

  vec3 col;
  float tEnd;
  if (hp && (tT < 0.0 || ph.t <= tT) && (tW < 0.0 || ph.t <= tW)) {
    vec3 pp = ro + rd * ph.t;
    col = shadePlane(ph, pp, rd, sunD, time);
    tEnd = ph.t;
  } else if (tW > 0.0 && (tT < 0.0 || tW < tT)) {
    col = shadeWater(ro, rd, tW, tau, time, sunD);
    tEnd = tW;
  } else if (tT > 0.0) {
    vec3 p = ro + rd * tT;
    col = shadeTerrain(p, rd, tT, sunD, tau, time);
    tEnd = tT;
  } else {
    col = skyColor(ro, rd, true, time);
    tEnd = 3000.0;
  }
  vec3 L; float T;
  integrateVolume(ro, rd, tEnd, rnd(seed), time, L, T);
  col = col * T + L + moteField(ro, rd, tEnd, time, sunD);
  float m = max(col.r, max(col.g, col.b));
  if (m > 24.0) col *= 24.0 / m;
  col = max(col, vec3(0.0));
  fragColor = vec4(col / uNPass, 1.0);
}
