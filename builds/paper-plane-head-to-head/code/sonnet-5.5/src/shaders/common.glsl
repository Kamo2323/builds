// ---- common: constants, hashing, noise, profile table access ----
#define PI 3.14159265359
#define TAU 6.28318530718

uniform sampler2D uProf;
uniform sampler3D uVol;
uniform vec3 uSunDir;

// ---------- hashing (PCG) ----------
uint pcg(uint v) {
  uint s = v * 747796405u + 2891336453u;
  uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
  return (w >> 22u) ^ w;
}
float hash2i(ivec2 p) { uvec2 q = uvec2(p); return float(pcg(q.x + pcg(q.y + 1013904223u))) * (1.0 / 4294967295.0); }
float hash3i(ivec3 p) { uvec3 q = uvec3(p); return float(pcg(q.x + pcg(q.y + pcg(q.z + 374761393u)))) * (1.0 / 4294967295.0); }
float hashf(uint s) { return float(pcg(s)) * (1.0 / 4294967295.0); }
vec2 hash22u(uint s) { uint a = pcg(s); uint b = pcg(a ^ 0x68bc21ebu); return vec2(float(a), float(b)) * (1.0 / 4294967295.0); }

float saturate(float x) { return clamp(x, 0.0, 1.0); }
vec3 saturate3(vec3 x) { return clamp(x, 0.0, 1.0); }
float sstep(float a, float b, float x) { float t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25; }
float smax(float a, float b, float k) { float h = max(k - abs(a - b), 0.0) / k; return max(a, b) + h * h * k * 0.25; }

// ---------- value noise ----------
float noise2(vec2 p) {
  vec2 i = floor(p); vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  ivec2 ii = ivec2(i);
  float a = hash2i(ii), b = hash2i(ii + ivec2(1, 0)), c = hash2i(ii + ivec2(0, 1)), d = hash2i(ii + ivec2(1, 1));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float noise3(vec3 p) {
  vec3 i = floor(p); vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  ivec3 ii = ivec3(i);
  float a = hash3i(ii), b = hash3i(ii + ivec3(1, 0, 0)), c = hash3i(ii + ivec3(0, 1, 0)), d = hash3i(ii + ivec3(1, 1, 0));
  float e = hash3i(ii + ivec3(0, 0, 1)), g = hash3i(ii + ivec3(1, 0, 1)), h = hash3i(ii + ivec3(0, 1, 1)), k = hash3i(ii + ivec3(1, 1, 1));
  return mix(mix(mix(a, b, f.x), mix(c, d, f.x), f.y), mix(mix(e, g, f.x), mix(h, k, f.x), f.y), f.z);
}
const mat2 ROT2 = mat2(0.8, -0.6, 0.6, 0.8);
float fbm2(vec2 p, int oct) {
  float a = 0.5, s = 0.0, n = 0.0;
  for (int i = 0; i < 8; i++) {
    if (i >= oct) break;
    s += a * noise2(p); n += a;
    p = ROT2 * p * 2.03 + 17.13; a *= 0.5;
  }
  return s / max(n, 0.001);
}
float fbm3(vec3 p, int oct) {
  float a = 0.5, s = 0.0, n = 0.0;
  for (int i = 0; i < 6; i++) {
    if (i >= oct) break;
    s += a * noise3(p); n += a;
    p = p * 2.01 + vec3(11.7, 3.1, 7.3); a *= 0.5;
  }
  return s / max(n, 0.001);
}

// ---------- canyon profile table ----------
struct Prof { float xc, w0, taper, fl, rq, rw, bankH, dust, dxc, slot, open; };
vec4 profTex(int row, float z) {
  float f = clamp((z - PROF_Z0) / PROF_DZ, 0.0, PROF_N - 1.002);
  int i = int(f); float t = f - float(i);
  return mix(texelFetch(uProf, ivec2(i, row), 0), texelFetch(uProf, ivec2(i + 1, row), 0), t);
}
Prof getProf(float z) {
  vec4 a = profTex(0, z), b = profTex(1, z), c = profTex(2, z);
  return Prof(a.x, a.y, a.z, a.w, b.x, b.y, b.z, b.w, c.x, c.y, c.z);
}

// ---------- orthonormal basis ----------
void basis(vec3 n, out vec3 t, out vec3 b) {
  vec3 up = abs(n.y) < 0.99 ? vec3(0, 1, 0) : vec3(1, 0, 0);
  t = normalize(cross(up, n)); b = cross(n, t);
}
