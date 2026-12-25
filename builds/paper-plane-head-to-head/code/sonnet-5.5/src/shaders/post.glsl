// ---- post: bloom pyramid, lens effects, AgX tonemap + grade, filtered downscale, grain ----
out vec4 fragColor;

uint pcgp(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float hashp(uvec3 q) { return float(pcgp(q.x + pcgp(q.y + pcgp(q.z)))) * (1.0 / 4294967295.0); }
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

#ifdef PASS_DOWN
uniform sampler2D uSrc;
uniform vec2 uTexel;
uniform float uLevel;
void main() {
  vec2 uv = gl_FragCoord.xy * uTexel * 2.0;
  vec2 t = uTexel;
  vec3 a = texture(uSrc, uv + t * vec2(-2, 2)).rgb, b = texture(uSrc, uv + t * vec2(0, 2)).rgb, c = texture(uSrc, uv + t * vec2(2, 2)).rgb;
  vec3 d = texture(uSrc, uv + t * vec2(-2, 0)).rgb, e = texture(uSrc, uv).rgb, f = texture(uSrc, uv + t * vec2(2, 0)).rgb;
  vec3 g = texture(uSrc, uv + t * vec2(-2, -2)).rgb, h = texture(uSrc, uv + t * vec2(0, -2)).rgb, i = texture(uSrc, uv + t * vec2(2, -2)).rgb;
  vec3 j = texture(uSrc, uv + t * vec2(-1, 1)).rgb, k = texture(uSrc, uv + t * vec2(1, 1)).rgb;
  vec3 l = texture(uSrc, uv + t * vec2(-1, -1)).rgb, m = texture(uSrc, uv + t * vec2(1, -1)).rgb;
  vec3 col;
  if (uLevel < 0.5) {
    // Karis average on the first level to tame fireflies
    vec3 g0 = (a + b + d + e) * 0.25, g1 = (b + c + e + f) * 0.25, g2 = (d + e + g + h) * 0.25, g3 = (e + f + h + i) * 0.25, g4 = (j + k + l + m) * 0.25;
    float w0 = 1.0 / (1.0 + luma(g0)), w1 = 1.0 / (1.0 + luma(g1)), w2 = 1.0 / (1.0 + luma(g2)), w3 = 1.0 / (1.0 + luma(g3)), w4 = 1.0 / (1.0 + luma(g4));
    col = (0.125 * (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3) + 0.5 * g4 * w4) / (0.125 * (w0 + w1 + w2 + w3) + 0.5 * w4);
  } else {
    col = (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + e * 0.125 + (j + k + l + m) * 0.125;
  }
  fragColor = vec4(col, 1.0);
}
#endif

#ifdef PASS_UP
uniform sampler2D uSrc;   // down level i
uniform sampler2D uSrc2;  // up level i+1 (or down 5 at the top)
uniform vec2 uTexel;
uniform float uTop;
uniform float uLevel;
void main() {
  vec2 uv = gl_FragCoord.xy * uTexel;
  vec3 cur = texture(uSrc, uv).rgb;
  if (uTop > 0.5) { fragColor = vec4(cur, 1.0); return; }
  // 9-tap tent from the coarser level
  vec2 t = uTexel * 0.5;
  vec3 s = texture(uSrc2, uv).rgb * 4.0;
  s += texture(uSrc2, uv + t * vec2(1, 0)).rgb * 2.0 + texture(uSrc2, uv + t * vec2(-1, 0)).rgb * 2.0 + texture(uSrc2, uv + t * vec2(0, 1)).rgb * 2.0 + texture(uSrc2, uv + t * vec2(0, -1)).rgb * 2.0;
  s += texture(uSrc2, uv + t * vec2(1, 1)).rgb + texture(uSrc2, uv + t * vec2(-1, 1)).rgb + texture(uSrc2, uv + t * vec2(1, -1)).rgb + texture(uSrc2, uv + t * vec2(-1, -1)).rgb;
  s *= 1.0 / 16.0;
  fragColor = vec4(mix(cur, s, 0.62), 1.0);
}
#endif

#if defined(PASS_COMP)
uniform sampler2D uHdr;
uniform sampler2D uBloom;
uniform vec2 uRes;
uniform vec3 uSunScreen;
uniform float uFrame, uTime, uFade, uInvPass;
uniform float uExposure;

const vec3 AGX_IN_X = vec3(0.842479062253094, 0.0423282422610123, 0.0423756549057051);
const vec3 AGX_IN_Y = vec3(0.0784335999999992, 0.878468636469772, 0.0784336);
const vec3 AGX_IN_Z = vec3(0.0792237451477643, 0.0791661274605434, 0.879142973793104);
const vec3 AGX_OUT_X = vec3(1.19687900512017, -0.0528968517574562, -0.0529716355144438);
const vec3 AGX_OUT_Y = vec3(-0.0980208811401368, 1.15190312990417, -0.0980434501171241);
const vec3 AGX_OUT_Z = vec3(-0.0990297440797205, -0.0989611768448433, 1.15107367264116);
const float AGX_EV_LO = -12.47393;
const float AGX_EV_HI = 4.026069;
vec3 agxSigmoid(vec3 x) {
  vec3 y = 15.5 * x - 40.14;
  y = y * x + 31.96; y = y * x - 6.868; y = y * x + 0.4298; y = y * x + 0.1191;
  return y * x - 0.00232;
}
vec3 tonemapAgX(vec3 c) {
  vec3 v = mat3(AGX_IN_X, AGX_IN_Y, AGX_IN_Z) * max(c, vec3(0.0));
  vec3 ev = log2(max(v, vec3(1e-10)));
  v = agxSigmoid(clamp((ev - AGX_EV_LO) / (AGX_EV_HI - AGX_EV_LO), 0.0, 1.0));
  v = mat3(AGX_OUT_X, AGX_OUT_Y, AGX_OUT_Z) * v;
  return pow(max(v, vec3(0.0)), vec3(2.2));
}
vec3 linearToSrgb(vec3 c) {
  c = clamp(c, 0.0, 1.0);
  vec3 curve = 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055;
  return mix(curve, 12.92 * c, vec3(lessThan(c, vec3(0.0031308))));
}
float hexMask(vec2 p, float r) {
  p = abs(p);
  float d = max(p.x * 0.8660254 + p.y * 0.5, p.y);
  return smoothstep(r, r * 0.78, d);
}

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 c = uv - 0.5;
  float asp = uRes.x / uRes.y;
  vec2 ca = vec2(c.x * asp, c.y);
  float r2 = dot(ca, ca);
  vec2 off = c * (0.0010 + 0.0040 * r2);
  vec3 hdr = vec3(texture(uHdr, uv - off).r, texture(uHdr, uv).g, texture(uHdr, uv + off).b);
  vec3 bloom = texture(uBloom, uv).rgb;
  vec3 col = hdr + bloom * 0.085;
  // sun glare: veiling glow + faint ghosts along the line through the image centre
  vec2 sp = uSunScreen.xy;
  float facing = smoothstep(0.0, 0.25, uSunScreen.z);
  vec2 sUV = clamp(sp * 0.5 + 0.5, 0.01, 0.99);
  float sunSeen = clamp(luma(texture(uBloom, sUV).rgb) * 0.06, 0.0, 1.0) * facing;
  vec2 pa = vec2((uv.x - 0.5) * asp, uv.y - 0.5);
  vec2 sa = vec2(sp.x * 0.5 * asp, sp.y * 0.5);
  float dsun = length(pa - sa);
  col += vec3(1.0, 0.62, 0.34) * sunSeen * (0.16 * exp(-dsun * 3.2) + 0.05 * exp(-dsun * 1.1));
  for (int k = 0; k < 4; k++) {
    float kk = float(k);
    float s = mix(-0.55, 0.9, kk / 3.0);
    vec2 gp = sa * (-s) ;
    float sz = 0.045 + 0.03 * fract(kk * 0.618 + 0.3);
    float m = hexMask(pa - gp, sz) * 0.5 + 0.5 * smoothstep(sz, sz * 0.2, length(pa - gp));
    vec3 tint = mix(vec3(1.0, 0.6, 0.3), vec3(0.4, 0.7, 1.0), fract(kk * 0.37 + 0.2));
    col += tint * m * sunSeen * 0.018;
  }
  // subtle anamorphic streak from the brightest areas
  vec3 streak = vec3(0.0);
  for (int k = -6; k <= 6; k++) {
    float w = exp(-abs(float(k)) * 0.34);
    vec3 b = texture(uBloom, uv + vec2(float(k) * 0.012, 0.0)).rgb;
    streak += w * max(b - vec3(2.5), vec3(0.0));
  }
  col += streak * vec3(0.55, 0.62, 0.9) * 0.006;
  // vignette (optical falloff)
  float vig = 1.0 - 0.34 * smoothstep(0.12, 0.62, r2 * 1.5);
  col *= vig;
  col *= uExposure;
  // tonemap and grade
  vec3 tm = tonemapAgX(col);
  float l = luma(tm);
  tm = mix(vec3(l), tm, 1.16);                                  // saturation lift
  tm = tm * mix(vec3(0.97, 1.0, 1.06), vec3(1.05, 1.0, 0.93), smoothstep(0.05, 0.75, l)); // cool shadows, warm highlights
  tm = clamp((tm - 0.5) * 1.08 + 0.5, 0.0, 1.0);                 // a touch more contrast
  vec3 outc = linearToSrgb(tm);
  outc = mix(outc, outc * outc * (3.0 - 2.0 * outc), 0.42);      // filmic S-curve: deeper shadows, cleaner highlights
  outc *= uFade;
  fragColor = vec4(outc, 1.0);
}
#endif

#ifdef PASS_FINAL
uniform sampler2D uDisp;
uniform vec2 uInTexel;
uniform vec2 uOutRes;
uniform float uFrame;
uniform float uScale;

float mitchell(float x) {
  x = abs(x);
  const float B = 1.0 / 3.0, C = 1.0 / 3.0;
  if (x < 1.0) return ((12.0 - 9.0 * B - 6.0 * C) * x * x * x + (-18.0 + 12.0 * B + 6.0 * C) * x * x + (6.0 - 2.0 * B)) / 6.0;
  if (x < 2.0) return ((-B - 6.0 * C) * x * x * x + (6.0 * B + 30.0 * C) * x * x + (-12.0 * B - 48.0 * C) * x + (8.0 * B + 24.0 * C)) / 6.0;
  return 0.0;
}
float vn(vec2 p, uint fs) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  uvec2 q = uvec2(ivec2(i));
  float a = hashp(uvec3(q, fs)), b = hashp(uvec3(q + uvec2(1u, 0u), fs)), c = hashp(uvec3(q + uvec2(0u, 1u), fs)), d = hashp(uvec3(q + uvec2(1u, 1u), fs));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
void main() {
  vec2 hp = gl_FragCoord.xy * uScale;
  ivec2 base = ivec2(floor(hp));
  vec3 acc = vec3(0.0); float ws = 0.0;
  ivec2 hiSize = textureSize(uDisp, 0);
  int R = int(uScale) * 2;
  for (int dy = -R; dy < R; dy++) {
    float wy = mitchell((float(base.y + dy) + 0.5 - hp.y) / uScale);
    for (int dx = -R; dx < R; dx++) {
      float wx = mitchell((float(base.x + dx) + 0.5 - hp.x) / uScale);
      float w = wx * wy;
      ivec2 q = clamp(base + ivec2(dx, dy), ivec2(0), hiSize - 1);
      acc += texelFetch(uDisp, q, 0).rgb * w;
      ws += w;
    }
  }
  vec3 col = acc / ws;
  // film grain: luminance dependent, slightly clumped, new pattern every frame
  uint fs = uint(uFrame);
  float l = luma(col);
  float n1 = hashp(uvec3(uvec2(gl_FragCoord.xy), fs * 3u + 1u));
  float n2 = vn(gl_FragCoord.xy * 0.62 + vec2(float(fs) * 3.7, float(fs) * 1.3), fs + 11u);
  float n3 = hashp(uvec3(uvec2(gl_FragCoord.xy) + uvec2(7u, 3u), fs * 3u + 2u));
  float g = (n1 + n2 + n3) * (1.0 / 3.0) - 0.5;
  float amp = 0.040 * (0.30 + 0.70 * 4.0 * l * (1.0 - l));
  col += vec3(g) * amp * vec3(1.0, 0.98, 1.02);
  // triangular dither to avoid banding
  float d1 = hashp(uvec3(uvec2(gl_FragCoord.xy), fs * 5u + 3u)), d2 = hashp(uvec3(uvec2(gl_FragCoord.xy), fs * 5u + 4u));
  col += (d1 + d2 - 1.0) / 255.0;
  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
#endif
