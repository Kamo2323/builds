// ---- the paper plane: analytic triangle intersection and translucent paper shading ----
uniform vec3 uPV0[PLANE_TRIS * 3];
uniform vec3 uPV1[PLANE_TRIS * 3];
uniform vec3 uPlaneC;
uniform float uPlaneR;

// bit k set: edge k (vertex k -> k+1) is an interior fold (crease); unset edges are cut paper borders
const int CREASE[14] = int[14](6, 5, 5, 3, 5, 5, 7, 1, 1, 7, 7, 1, 1, 7);

struct PHit { float t; int tri; vec3 n; vec3 ed; vec2 uv; };

bool hitPlane(vec3 ro, vec3 rd, float tau, float tmax, out PHit h) {
  h.t = tmax; h.tri = -1; h.n = vec3(0, 1, 0); h.ed = vec3(1.0); h.uv = vec2(0.0);
  vec3 oc = ro - uPlaneC;
  float b = dot(oc, rd);
  float c = dot(oc, oc) - uPlaneR * uPlaneR;
  if (b * b - c < 0.0 || (b > 0.0 && c > 0.0)) return false;
  for (int i = 0; i < PLANE_TRIS; i++) {
    vec3 a = mix(uPV0[i * 3], uPV1[i * 3], tau);
    vec3 bb = mix(uPV0[i * 3 + 1], uPV1[i * 3 + 1], tau);
    vec3 cc = mix(uPV0[i * 3 + 2], uPV1[i * 3 + 2], tau);
    vec3 e1 = bb - a, e2 = cc - a;
    vec3 pv = cross(rd, e2);
    float det = dot(e1, pv);
    if (abs(det) < 1e-12) continue;
    float inv = 1.0 / det;
    vec3 tv = ro - a;
    float u = dot(tv, pv) * inv;
    if (u < 0.0 || u > 1.0) continue;
    vec3 qv = cross(tv, e1);
    float v = dot(rd, qv) * inv;
    if (v < 0.0 || u + v > 1.0) continue;
    float t = dot(e2, qv) * inv;
    if (t > 1e-4 && t < h.t) {
      h.t = t; h.tri = i;
      vec3 nn = cross(e1, e2);
      float area2 = length(nn);
      h.n = nn / max(area2, 1e-12);
      float w0 = 1.0 - u - v, w1 = u, w2 = v;
      // distances to the three edges (v0v1, v1v2, v2v0)
      h.ed = vec3(w2 * area2 / max(length(e1), 1e-6), w0 * area2 / max(length(cc - bb), 1e-6), w1 * area2 / max(length(e2), 1e-6));
      h.uv = vec2(w1 * length(e1), w2 * length(e2)) + vec2(float(i) * 1.37, float(i) * 2.11);
    }
  }
  return h.tri >= 0;
}

bool shadowPlane(vec3 ro, vec3 rd, float tau) {
  PHit h;
  return hitPlane(ro, rd, tau, 2.0, h);
}

vec3 shadePlane(in PHit h, vec3 p, vec3 rd, vec3 sunD, float time) {
  vec3 N = h.n;
  if (dot(N, rd) > 0.0) N = -N;
  // slight paper waviness
  vec3 wv = vec3(noise2(h.uv * 55.0), noise2(h.uv * 55.0 + 9.0), noise2(h.uv * 55.0 + 21.0)) - 0.5;
  N = normalize(N + wv * 0.10);
  float NdL = dot(N, sunD);
  Prof P = getProf(p.z);
  vec4 vs = volSample(p + N * 0.04, P);
  float sv = softShadowT(p + sunD * 0.02, sunD, 90.0, 40.0);
  vec3 alb = vec3(0.90, 0.885, 0.855);
  float fiber = noise2(h.uv * 1300.0) * 0.5 + noise2(h.uv * 310.0) * 0.5;
  alb *= 0.95 + 0.10 * fiber;
  vec3 trans = vec3(0.66, 0.44, 0.27);
  float front = max(NdL, 0.0), back = max(-NdL, 0.0);
  vec3 col = alb * front * sv * SUN_COL;
  // translucency: sun behind the sheet shines through, warm and soft; wraps a little around grazing angles
  col += alb * trans * (back + 0.18 * (1.0 - abs(NdL))) * sv * SUN_COL * 1.45;
  // ambient from both sides (sky above, warm rock and teal water below)
  vec3 ambUp = skyAmbient(vec3(0.0, 1.0, 0.0)) * vs.y;
  vec3 ambDown = BOUNCE_COL * SUN_COL * (0.10 + 0.55 * vs.z) * 0.55 + vec3(0.02, 0.07, 0.07);
  float up = N.y * 0.5 + 0.5;
  vec3 amb = mix(ambDown, ambUp, up);
  vec3 ambBack = mix(ambUp, ambDown, up);
  col += alb * (amb * 0.75 + 0.45 * trans * ambBack);
  // creases: soft dark fold lines on interior edges, thin bright lip on borders
  int mk = CREASE[h.tri];
  float cm = 0.0, bm = 0.0;
  for (int k = 0; k < 3; k++) {
    float d = h.ed[k];
    if (((mk >> k) & 1) == 1) cm = max(cm, 1.0 - sstep(0.0, 0.0011, d)); else bm = max(bm, 1.0 - sstep(0.0, 0.0007, d));
  }
  col *= 1.0 - 0.34 * cm;
  col += vec3(0.5, 0.42, 0.34) * bm * (0.15 * front + 0.25 * back) * sv * SUN_COL * 0.3;
  // a hint of specular sheen on the lit side
  vec3 hv = normalize(sunD - rd);
  float nh = max(dot(N, hv), 0.0);
  col += vec3(1.0, 0.9, 0.8) * pow(nh, 40.0) * 0.06 * front * sv * SUN_COL;
  return col;
}
