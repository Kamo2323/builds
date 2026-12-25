// ---- bake the canyon lighting volume: sun visibility, sky visibility, bounce from sunlit rock ----
uniform vec3 uVolDim;
uniform float uSlice;
out vec4 fragColor;

vec3 fib(int i, int n, float rot) {
  float k = (float(i) + 0.5) / float(n);
  float ph = acos(1.0 - 2.0 * k);
  float th = float(i) * 2.39996323 + rot;
  return vec3(cos(th) * sin(ph), cos(ph), sin(th) * sin(ph));
}

void main() {
  vec3 uvw = (vec3(gl_FragCoord.xy, uSlice) + 0.5) / uVolDim;
  float zw = mix(VB_Z0, VB_Z1, uvw.z), yw = mix(VB_Y0, VB_Y1, uvw.y), uu = mix(VB_U0, VB_U1, uvw.x);
  Prof P = getProf(zw);
  vec3 p = vec3(P.xc + uu, yw, zw);
  if (yw > TOP_Y + 4.0) { fragColor = vec4(1.0, 1.0, 0.0, 0.0); return; }
  float d0 = mapT(p, 4);
  if (d0 < 0.0) { fragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
  float sun = softShadowT(p, uSunDir, 170.0, 36.0);
  float rot = hash3i(ivec3(gl_FragCoord.xy, int(uSlice))) * 6.2831;
  float sky = 0.0, nUp = 0.0, bounce = 0.0;
  const int NR = 12;
  for (int i = 0; i < NR; i++) {
    vec3 d = fib(i, NR, rot);
    bool up = d.y > 0.05;
    if (up) nUp += 1.0;
    float t = marchT(p, d, 0.08, 120.0, 56, 0.85);
    if (t < 0.0) {
      if (up) sky += 1.0;
    } else {
      vec3 ph = p + d * (t - 0.07);
      bounce += softShadowT(ph, uSunDir, 150.0, 20.0) * (1.0 / (1.0 + 0.012 * t));
    }
  }
  sky = nUp > 0.0 ? sky / nUp : 1.0;
  bounce = bounce / float(NR);
  fragColor = vec4(sun, sky, clamp(bounce * 2.0, 0.0, 1.0), 0.0);
}
