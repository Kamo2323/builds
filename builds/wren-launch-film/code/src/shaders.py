"""GLSL sources for the sand renderer (OpenGL 4.6)."""

COMMON = """
uint pcg(uint v){ uint s=v*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float h1(uint v){ return float(pcg(v))*(1.0/4294967295.0); }
vec3 h3(uint v){ return vec3(h1(v), h1(v+101u), h1(v+7919u)); }
"""

GRAIN_VS = """
#version 460
layout(std430, binding=0) readonly buffer P { vec4 pos[]; };
layout(std430, binding=1) readonly buffer Q { vec4 prv[]; };
layout(std430, binding=2) readonly buffer A { vec4 attr[]; };
uniform mat4 V, Pm;
uniform float u_shutter;
uniform float u_height;
uniform float u_aperture, u_focus;
uniform uint u_sample;
out vec3 v_vpos;
out float v_radius;
out float v_glow;
out float v_tint;
flat out uint v_id;
flat out float v_code;
void main(){
    uint i = uint(gl_VertexID);
    vec3 p = mix(prv[i].xyz, pos[i].xyz, u_shutter);
    float r = pos[i].w;
    vec4 vp = V * vec4(p, 1.0);
    // thin lens: every grain picks its own point on the aperture each sample
    uint h = i*2654435761u + 17u;
    h = (h ^ (h >> 15u)) * 2246822519u; h = (h ^ (h >> 13u)) * 3266489917u; h ^= h >> 16u;
    float ja = fract(float(h & 65535u) / 65536.0 + float(u_sample) * 0.7548776662);
    float jb = fract(float(h >> 16u) / 65536.0 + float(u_sample) * 0.5698402909);
    float lr = sqrt(ja) * u_aperture;
    float lt = jb * 6.2831853;
    float d = max(-vp.z, 0.05);
    vp.xy -= vec2(cos(lt), sin(lt)) * lr * (1.0 - d / u_focus);
    v_vpos = vp.xyz;
    v_radius = r;
    v_glow = attr[i].z;
    v_tint = attr[i].y;
    v_id = i;
    v_code = float(int(attr[i].w + 0.5) % 16);
    gl_Position = Pm * vp;
    float px = r * Pm[1][1] * u_height * 0.5 / max(gl_Position.w, 1e-4);
    gl_PointSize = clamp(2.0 * px * 1.12, 1.0, 512.0);
    if (r <= 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
"""

GRAIN_FS = """
#version 460
""" + COMMON + """
uniform mat4 V, Pm;
in vec3 v_vpos;
in float v_radius;
in float v_glow;
in float v_tint;
flat in uint v_id;
flat in float v_code;
layout(location=0) out vec4 o_albedo;
layout(location=1) out vec4 o_normal;
layout(location=2) out vec4 o_world;
uniform vec3 u_eye;
void main(){
    vec2 c = gl_PointCoord * 2.0 - 1.0;
    c.y = -c.y;
    c *= 1.12;
    uint s = v_id * 13u + 5u;
    vec3 k = h3(s);
    float a = atan(c.y, c.x);
    float edge = 0.93 + 0.09*sin(a*2.0 + k.x*6.283) + 0.07*sin(a*3.0 + k.y*6.283) + 0.04*sin(a*5.0+k.z*6.283);
    float r2 = dot(c, c) / (edge*edge);
    if (r2 > 1.0) discard;
    vec3 n = vec3(c / edge, sqrt(max(1.0 - r2, 0.0)));
    // crystalline facets: snap the normal to one of a few random planes
    float best = -2.0; vec3 facet = n;
    for (uint j = 0u; j < 6u; ++j) {
        vec3 d = normalize(h3(s + 31u*j) * 2.0 - 1.0);
        d.z = abs(d.z);
        float q = dot(n, d);
        if (q > best) { best = q; facet = d; }
    }
    vec3 nn = normalize(mix(n, facet, 0.62));
    vec3 surf = v_vpos + vec3(n.xy, n.z) * v_radius;
    vec4 clip = Pm * vec4(surf, 1.0);
    gl_FragDepth = clip.z / clip.w * 0.5 + 0.5;
    vec3 nw = transpose(mat3(V)) * nn;
    o_albedo = vec4(v_tint, v_glow, h1(s+77u), v_code / 16.0);
    o_normal = vec4(nw * 0.5 + 0.5, 0.25);
    o_world = vec4(u_eye + transpose(mat3(V)) * surf, 1.0);
}
"""

SHADOW_VS = """
#version 460
layout(std430, binding=0) readonly buffer P { vec4 pos[]; };
layout(std430, binding=1) readonly buffer Q { vec4 prv[]; };
uniform mat4 VP;
uniform float u_shutter;
uniform float u_pxPerUnit;
void main(){
    uint i = uint(gl_VertexID);
    vec3 p = mix(prv[i].xyz, pos[i].xyz, u_shutter);
    float r = pos[i].w;
    gl_Position = VP * vec4(p, 1.0);
    gl_PointSize = clamp(1.8 * r * u_pxPerUnit, 1.0, 256.0);
    if (r <= 0.0) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
"""

SHADOW_FS = """
#version 460
void main(){
    vec2 c = gl_PointCoord * 2.0 - 1.0;
    if (dot(c, c) > 1.0) discard;
}
"""

MESH_VS = """
#version 460
in vec3 in_pos;
in vec3 in_nrm;
in vec2 in_uv;
uniform mat4 M, V, Pm;
out vec3 v_n;
out vec2 v_uv;
out vec3 v_w;
void main(){
    v_n = mat3(M) * in_nrm;
    v_uv = in_uv;
    v_w = (M * vec4(in_pos, 1.0)).xyz;
    gl_Position = Pm * V * M * vec4(in_pos, 1.0);
}
"""

MESH_FS = """
#version 460
in vec3 v_n;
in vec2 v_uv;
in vec3 v_w;
uniform sampler2D u_legend;
uniform float u_press;
layout(location=0) out vec4 o_albedo;
layout(location=1) out vec4 o_normal;
layout(location=2) out vec4 o_world;
void main(){
    o_world = vec4(v_w, 1.0);
    float leg = 0.0;
    if (v_uv.x >= 0.0) leg = texture(u_legend, v_uv).r;
    o_albedo = vec4(leg, u_press, 0.0, 1.0);
    o_normal = vec4(normalize(v_n) * 0.5 + 0.5, 0.75);
}
"""

MESH_SHADOW_VS = """
#version 460
in vec3 in_pos;
uniform mat4 M, VP;
void main(){ gl_Position = VP * M * vec4(in_pos, 1.0); }
"""

QUAD_VS = """
#version 460
out vec2 v_uv;
void main(){
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    v_uv = p;
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}
"""

LIGHT_FS = """
#version 460
""" + COMMON + """
in vec2 v_uv;
out vec4 o_col;
uniform sampler2D g_albedo, g_normal, g_depth, g_world;
uniform sampler2D s_key, s_sky;
uniform mat4 invVP, keyVP, skyVP;
uniform vec3 eye;
uniform vec3 keyDir, keyCol, skyDir, skyCol, rimDir, rimCol, violet;
uniform vec3 sandA, sandB, plateCol, bgCol;
uniform float weight, plateRough, plateRadius, glowGain, seed, exposureFog, fogDist;
uniform vec3 ringCenter; uniform float ringRadius, ringGain;
uniform vec4 lampPos[2]; uniform vec3 lampCol[2];

vec3 world(vec2 uv, float d){
    vec4 p = invVP * vec4(uv*2.0-1.0, d*2.0-1.0, 1.0);
    return p.xyz / p.w;
}
float shadow(sampler2D m, mat4 M, vec3 p, float bias){
    vec4 q = M * vec4(p, 1.0);
    vec3 s = q.xyz / q.w * 0.5 + 0.5;
    if (s.x < 0.0 || s.x > 1.0 || s.y < 0.0 || s.y > 1.0) return 1.0;
    return (s.z - bias <= texture(m, s.xy).r) ? 1.0 : 0.0;
}
float ggx(vec3 n, vec3 v, vec3 l, float a){
    vec3 h = normalize(v + l);
    float nh = max(dot(n, h), 0.0), a2 = a*a;
    float d = nh*nh*(a2-1.0)+1.0;
    return a2 / (3.14159*d*d) * max(dot(n,l),0.0) * 0.25;
}
float noise(vec2 p){
    vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
    uint b = uint(int(i.x)*73856093 ^ int(i.y)*19349663);
    uint c = uint(int(i.x+1.0)*73856093 ^ int(i.y)*19349663);
    uint d = uint(int(i.x)*73856093 ^ int(i.y+1.0)*19349663);
    uint e = uint(int(i.x+1.0)*73856093 ^ int(i.y+1.0)*19349663);
    return mix(mix(h1(b), h1(c), f.x), mix(h1(d), h1(e), f.x), f.y);
}
void main(){
    ivec2 px = ivec2(gl_FragCoord.xy);
    float d = texelFetch(g_depth, px, 0).r;
    vec3 ro = eye;
    vec3 far = world(v_uv, 1.0);
    vec3 rd = normalize(far - ro);
    vec3 col = bgCol;
    vec3 p; float dist = 1e9;
    bool hitG = d < 0.999999;
    if (hitG) { p = texelFetch(g_world, px, 0).xyz; dist = length(p - ro); }
    bool plate = false;
    if (rd.y < -1e-4) {
        float tp = -ro.y / rd.y;
        vec3 q = ro + rd*tp;
        if (tp < dist && length(q.xz) < plateRadius) { p = q; dist = tp; plate = true; hitG = false; }
    }
    if (hitG || plate) {
        vec4 al = texelFetch(g_albedo, px, 0);
        vec4 nm = texelFetch(g_normal, px, 0);
        vec3 n = plate ? vec3(0,1,0) : normalize(nm.xyz*2.0-1.0);
        bool mesh = !plate && nm.a > 0.5;
        vec3 v = -rd;
        float bias = 0.0016;
        float ks = shadow(s_key, keyVP, p + n*0.012, bias);
        float ss = shadow(s_sky, skyVP, p + n*0.012, bias);
        float ndk = max(dot(n, keyDir), 0.0);
        float nds = max(dot(n, skyDir), 0.0);
        float ndr = max(dot(n, rimDir), 0.0);
        vec3 alb; float spec = 0.0, rough = 0.35; vec3 emit = vec3(0.0);
        if (plate) {
            float g = noise(p.xz*38.0)*0.55 + noise(p.xz*140.0)*0.45;
            alb = plateCol * (0.85 + 0.3*g);
            rough = plateRough;
            vec3 nb = normalize(vec3((noise(p.xz*95.0)-0.5)*0.05, 1.0, (noise(p.zx*95.0+7.0)-0.5)*0.05));
            spec = ggx(nb, v, keyDir, rough) * ks * 0.035 + ggx(nb, v, rimDir, rough*1.3) * ss * 0.035;
            float pool = exp(-dot(p.xz, p.xz*vec2(0.55, 1.4))/220.0);
            alb *= 0.35 + 1.25*pool;
            float edge = smoothstep(plateRadius-0.12, plateRadius, length(p.xz));
            alb += vec3(0.04, 0.035, 0.08) * edge;
            spec += edge * ks * 0.02;
        } else if (mesh) {
            float leg = al.r;
            alb = mix(vec3(0.0045, 0.0040, 0.0075), vec3(0.85, 0.83, 0.95), leg);
            rough = 0.30;
            spec = ggx(n, v, keyDir, rough)*ks*0.16 + ggx(n, v, rimDir, 0.22)*0.30 + ggx(n, v, skyDir, 0.45)*ss*0.05;
            float fres = pow(1.0 - max(dot(n, v), 0.0), 3.0);
            emit = violet * al.g * (leg * 2.2 + 0.022 + fres * 0.55) + violet * fres * 0.06;
        } else {
            float tint = al.r, speck = al.b;
            int code = int(al.a * 16.0 + 0.5);
            alb = mix(sandA, sandB, tint);
            if (code == 1) alb = vec3(0.115, 0.075, 0.50) * (0.85 + 0.3*tint);
            else if (code == 2) alb = vec3(0.028, 0.022, 0.048);
            else if (code == 3) alb = sandA * 1.08;
            else if (code == 4) alb = vec3(1.05, 1.0, 1.10);
            else if (code == 5) alb = mix(vec3(0.24, 0.19, 0.40), vec3(0.14, 0.10, 0.28), tint);
            alb *= 0.72 + 0.56*speck;
            if (speck > 0.985) alb *= 1.6;
            if (speck < 0.05) alb *= 0.35;
            spec = ggx(n, v, keyDir, 0.22)*ks*(0.10 + 0.6*step(0.93, speck)) + ggx(n, v, rimDir, 0.3)*0.05*ss;
            float glow = al.g;
            vec3 hot = mix(violet, vec3(0.95,0.82,1.0), clamp(glow*glow*0.38, 0.0, 1.0));
            alb = mix(alb, violet*0.8, clamp(glow*1.3, 0.0, 0.85));
            emit = hot * glow * glow * glowGain;
        }
        col = alb * (keyCol*ndk*ks + skyCol*ss*(0.35 + 0.65*nds)) + alb*rimCol*ndr*(0.35+0.65*ss)
              + spec*keyCol + emit;
        for (int i=0;i<2;i++){
            if (lampPos[i].w > 0.0) {
                vec3 L = lampPos[i].xyz - p; float l2 = dot(L,L); L *= inversesqrt(l2);
                col += alb * lampCol[i] * lampPos[i].w * (plate?max(L.y,0.0):max(dot(n,L),0.0)) / (1.0 + l2);
            }
        }
        if (ringGain > 0.0) {
            float rr = length(p.xz - ringCenter.xz);
            float band = exp(-pow((rr - ringRadius)/(0.10 + 0.05*ringRadius), 2.0));
            col += violet * band * ringGain * (plate ? 0.10 : 0.55 * smoothstep(0.9, 0.25, p.y));
        }
        float fog = 1.0 - exp(-max(dist - fogDist, 0.0) * exposureFog);
        col = mix(col, bgCol, fog);
    }
    o_col = vec4(col * weight, weight);
}
"""

DOWN_FS = """
#version 460
in vec2 v_uv;
out vec4 o;
uniform sampler2D src;
uniform float thresh;
void main(){
    vec2 t = 1.0 / vec2(textureSize(src, 0));
    vec3 c = vec3(0.0);
    c += texture(src, v_uv + t*vec2(-1,-1)).rgb;
    c += texture(src, v_uv + t*vec2( 1,-1)).rgb;
    c += texture(src, v_uv + t*vec2(-1, 1)).rgb;
    c += texture(src, v_uv + t*vec2( 1, 1)).rgb;
    c *= 0.25;
    if (thresh > 0.0) { float l = max(c.r, max(c.g, c.b)); c *= max(l - thresh, 0.0) / max(l, 1e-4); }
    o = vec4(c, 1.0);
}
"""

UP_FS = """
#version 460
in vec2 v_uv;
out vec4 o;
uniform sampler2D src;
void main(){
    vec2 t = 1.0 / vec2(textureSize(src, 0));
    vec3 c = texture(src, v_uv).rgb*4.0;
    c += (texture(src, v_uv+vec2(t.x,0)).rgb + texture(src, v_uv-vec2(t.x,0)).rgb
        + texture(src, v_uv+vec2(0,t.y)).rgb + texture(src, v_uv-vec2(0,t.y)).rgb)*2.0;
    c += texture(src, v_uv+t).rgb + texture(src, v_uv-t).rgb
       + texture(src, v_uv+vec2(t.x,-t.y)).rgb + texture(src, v_uv+vec2(-t.x,t.y)).rgb;
    o = vec4(c/16.0, 1.0);
}
"""

POST_FS = """
#version 460
""" + COMMON + """
in vec2 v_uv;
out vec4 o;
uniform sampler2D hdr, bloom, overlay;
uniform float exposure, bloomGain, vig, grain, frameSeed, overlayGain, flash, fade;
uniform vec3 flashCol;
vec3 aces(vec3 x){
    const float a=2.51, b=0.03, c=2.43, d=0.59, e=0.14;
    return clamp((x*(a*x+b))/(x*(c*x+d)+e), 0.0, 1.0);
}
void main(){
    vec2 q = v_uv - 0.5;
    float ca = dot(q,q) * 0.0028;
    vec3 c;
    c.r = texture(hdr, v_uv - q*ca).r;
    c.g = texture(hdr, v_uv).g;
    c.b = texture(hdr, v_uv + q*ca).b;
    c += texture(bloom, v_uv).rgb * bloomGain;
    c += flashCol * flash;
    c *= exposure;
    c *= 1.0 - vig * smoothstep(0.18, 0.62, dot(q*vec2(1.0,0.92), q*vec2(1.0,0.92))*1.6);
    c = aces(c);
    c = pow(c, vec3(1.0/2.2));
    vec4 ov = texture(overlay, vec2(v_uv.x, 1.0 - v_uv.y));
    c = mix(c, ov.rgb, ov.a * overlayGain);
    uvec2 p = uvec2(gl_FragCoord.xy);
    float n = h1(p.x*1973u + p.y*9277u + uint(frameSeed)*26699u) - 0.5;
    float n2 = h1(p.x*7919u + p.y*104729u + uint(frameSeed)*15485u) - 0.5;
    c += (n + n2) * grain;
    o = vec4(c * fade, 1.0);
}
"""

SIM_CS = """
#version 460
layout(local_size_x=256) in;
""" + COMMON + """
layout(std430, binding=0) buffer P { vec4 pos[]; };     // xyz, radius
layout(std430, binding=1) buffer Q { vec4 prv[]; };     // previous xyz
layout(std430, binding=2) buffer A { vec4 attr[]; };    // seed, tint, glow, group
layout(std430, binding=3) buffer Vv { vec4 vel[]; };
layout(std430, binding=4) buffer S { vec4 start[]; };   // xyz at transition start, delay
layout(std430, binding=5) buffer T { vec4 tgt[]; };     // target xyz, duration

uniform int mode;
uniform float dt, t, loud, t0, arc, swirl, spring, damp, glowDecay, jitter, lift;
uniform vec4 modeA, modeB;      // m, n, sign, spatial scale
uniform float blend;
uniform vec3 center;
uniform uint frame;
uniform int count;
uniform vec3 headPivot, beakPivot, waveOrigin, waveRight, waveUp;
uniform float headAng, beakAng, waveSpeed, waveLife, waveSize;
uniform float waveT[16];
uniform float waveEnv[64];
uniform int waveStyle;
uniform vec3 waveAhead;

vec3 rotz(vec3 p, vec3 c, float a){
    vec3 q = p - c; float cs = cos(a), sn = sin(a);
    return c + vec3(cs*q.x - sn*q.y, sn*q.x + cs*q.y, q.z);
}

float chl(vec2 x, vec4 md){
    vec2 q = x * md.w * 3.14159265;
    return 0.5*(cos(md.y*q.x)*cos(md.x*q.y) + md.z*cos(md.x*q.x)*cos(md.y*q.y));
}
float field(vec2 x){ return mix(chl(x, modeA), chl(x, modeB), blend); }

vec3 curl(vec3 p){
    vec3 r;
    r.x = sin(p.y*1.7 + t*1.3) + cos(p.z*2.3 - t*0.7);
    r.y = sin(p.z*1.9 - t*1.1) + cos(p.x*1.6 + t*0.9);
    r.z = sin(p.x*2.1 + t*0.8) + cos(p.y*1.4 - t*1.2);
    return r;
}

uniform vec3 formCenter, formAxis;
uniform float formSpin, formPulse;
uniform vec3 asmCenter, tailPivot, shoulder, waveDrift;
uniform float asmBias, asmLift, asmGlow, tailAng, wingAng, bounce;

vec3 spinAbout(vec3 q, vec3 k, float a){ return q*cos(a) + cross(k, q)*sin(a) + k*dot(k, q)*(1.0 - cos(a)); }

// the voice shakes the plate: grains leap together on the antinodes and walk to the nodal lines
void plate(inout vec3 p, inout vec3 v, inout float glow, float r, float seed, uint sd, vec3 rnd, float rndU, float height){
    float u = field(p.xz);
    float e = 0.03;
    vec2 grad = vec2(field(p.xz+vec2(e,0))-field(p.xz-vec2(e,0)),
                     field(p.xz+vec2(0,e))-field(p.xz-vec2(0,e))) / (2.0*e);
    float amp = abs(u) * loud;
    bool ground = p.y <= r + 0.02;
    v.y -= 34.0 * dt;
    if (ground) {
        vec2 drift = -grad * sign(u) * min(abs(u)*6.0, 1.0);
        float dl = length(drift);
        if (dl > 1e-4) drift *= min(dl, 2.5)/dl;
        v.xz = v.xz*0.55 + drift * loud * jitter * 1.25;
        bool beat = fract(t*6.5 + seed*0.09) < dt*6.5;
        float k = h1(sd+9u);
        if (beat && amp > 0.10) {
            v.y = height * amp * (0.80 + 0.45*k);
            v.xz += rnd.xz * amp * jitter * 0.7;
        } else if (rndU < amp * 0.16) {
            v.y = height * amp * (0.25 + 1.5*k*k*k);
            v.xz += rnd.xz * amp * jitter * 2.2;
        }
    }
    v *= exp(-dt*0.9);
    p += v*dt;
    if (p.y < r) { p.y = r; v.y = abs(v.y)*0.12; }
    float sp = length(v);
    glow = max(glow*exp(-dt*glowDecay), clamp((p.y - r)*0.75 + sp*0.055 - 0.05, 0.0, 0.34 + 0.40*h1(uint(seed*65535.0))));
}

// the bird's living pose: head and beak follow the song, tail flicks, body bobs on its feet
vec3 pose(vec3 b, int grp){
    if (grp == 2) b = rotz(b, beakPivot, beakAng);
    if (grp == 3) b = rotz(b, beakPivot, -beakAng);
    if (grp >= 1 && grp <= 3) b = rotz(b, headPivot, headAng);
    if (grp == 4) b = rotz(b, tailPivot, tailAng);
    if (grp == 5) {
        float hang = max(shoulder.y - b.y, 0.0);
        b.z += sign(b.z) * wingAng * hang;
        b.y += wingAng * hang * 0.35;
    }
    b.y += bounce * smoothstep(0.9, 3.2, b.y);
    return b;
}

// waiting grains draw the spoken voice as three braided strands
void voice(vec3 b, float seed, out vec3 p, out float glow){
    float strand = floor(seed*2.999);
    float env = loud * exp(-pow(b.x/8.5, 2.0));
    float w = sin(b.x*(1.25 + 0.55*strand) - t*(11.0 + 3.0*strand) + strand*2.1)
            + 0.45*sin(b.x*3.3 + t*17.0 + strand);
    p = b + vec3(0.0, 0.10 + 0.8*env*abs(w), 1.55*env*w);
    glow = clamp(0.12 + 1.1*env, 0.0, 1.0);
}

void main(){
    uint i = gl_GlobalInvocationID.x;
    if (i >= uint(count)) return;
    vec3 p = pos[i].xyz;
    float r = pos[i].w;
    prv[i].xyz = p;
    vec3 v = vel[i].xyz;
    float glow = attr[i].z;
    uint sd = i*5u + frame*1009u;
    vec3 rnd = h3(sd) * 2.0 - 1.0;
    float rndU = h1(sd + 3u);
    float seed = attr[i].x;
    int grp = int(attr[i].w + 0.5) / 16;

    if (grp == 9 && waveStyle == 1) {
        // the song leaves the beak as three braided strands; loudness travels outward along them
        float h = h1(i*3u + 11u);
        float f = h * 63.0;
        int k0 = int(f);
        float env = mix(waveEnv[k0], waveEnv[min(k0 + 1, 63)], fract(f));
        float d = h * waveLife * waveSpeed;
        int strand = int(h1(i*5u + 1u) * 4.999);
        float ph = d*(0.85 + 0.31*float(strand)) - t*(8.0 + 2.3*float(strand)) + float(strand)*2.4;
        float R = 0.05 + (0.05 + 0.17*d) * env * (0.40 + 0.60*abs(sin(d*1.7 - t*19.0)));
        vec3 jit = (h3(i*11u + 3u) - 0.5) * (0.05 + 0.045*d*h1(i*23u+9u));
        vec3 q = waveOrigin + waveAhead*d + waveRight*(cos(ph)*R) + waveUp*(sin(ph)*R) + jit;
        float vis = smoothstep(0.06, 0.24, env) * (1.0 - h*h*0.85) * smoothstep(0.0, 0.03, h);
        if (pos[i].w <= 0.0) prv[i].xyz = q;
        pos[i] = vec4(q, waveSize * (0.45 + h1(i+99u)) * vis);
        attr[i].z = clamp(0.20 + 0.75*env*(1.0 - h), 0.0, 1.0);
        return;
    }
    if (grp == 9) {
        // flat ripples of grains spreading from the logo bird's beak
        int k = int(seed * 15.999);
        float age = t - waveT[k];
        if (age > 0.0 && age < waveLife) {
            float a = h1(i*3u + 11u) * 6.2831853;
            float th = h1(i*7u + 5u) - 0.5;
            float R = 0.35 + waveSpeed * age * (1.0 - 0.28*age/waveLife) + th * (0.06 + age*0.22);
            vec3 fwd = cross(waveRight, waveUp);
            vec3 q = waveOrigin + (waveRight*cos(a) + waveUp*sin(a)) * R + fwd * ((h1(i*13u+2u)-0.5) * (0.10 + age*0.45))
                     + waveDrift*age;
            float fade = 1.0 - age/waveLife;
            if (age <= dt*5.0) prv[i].xyz = q;
            pos[i] = vec4(q, q.y > 0.0 ? waveSize * fade * (0.4 + h1(i+99u)) : 0.0);
            attr[i].z = 0.55 * fade;
        } else {
            pos[i].w = 0.0;
        }
        return;
    }

    if (mode == 1) {
        plate(p, v, glow, r, seed, sd, rnd, rndU, lift);
    } else if (mode == 2) {
        // released: every grain flies to its place on a timed arc and lands
        float dur = max(tgt[i].w, 0.05);
        float s = (t - t0 - start[i].w) / dur;
        vec3 a = start[i].xyz, b = tgt[i].xyz;
        if (s <= 0.0) {
            if (start[i].w > 1e5) { v = vec3(0.0); glow *= exp(-dt*glowDecay); pos[i].xyz = p; vel[i].xyz = v; attr[i].z = glow; return; }
            v.y -= 3.0*dt; p += v*dt*0.6; v *= exp(-dt*3.0);
            if (p.y < r) p.y = r;
            glow = max(glow*exp(-dt*glowDecay*0.3), 0.25);
        } else if (s < 1.0) {
            float e = s*s*s*(s*(s*6.0-15.0)+10.0);
            float ex = 1.0 - pow(1.0 - s, 3.0);
            vec3 q = mix(a, b, vec3(ex, e, ex));
            q.y += arc * sin(3.14159*s) * (0.3 + 0.7*seed);
            vec3 side = vec3(-(b.z-a.z), 0.0, b.x-a.x);
            float sl = length(side);
            if (sl > 1e-4) q += side/sl * sin(3.14159*s) * swirl * (seed-0.3);
            v = (q - p)/max(dt,1e-4);
            p = q;
            glow = clamp(sin(3.14159*s)*0.72, 0.0, 1.0);
        } else {
            float age = t - t0 - start[i].w - dur;
            float hop = abs(sin(age*26.0 + seed*6.0)) * exp(-age*11.0) * 0.16 * seed;
            p = b + vec3(0.0, hop, 0.0);
            v = vec3(0.0);
            glow = glow*exp(-dt*glowDecay);
            if (grp == 8) voice(b, seed, p, glow);
        }
    } else if (mode == 3) {
        if (grp == 7) {
            plate(p, v, glow, r, seed, sd, rnd, rndU, lift);
            pos[i].xyz = p; vel[i].xyz = v; attr[i].z = glow;
            return;
        }
        // levitating form: damped spring to a 3D target with live turbulence
        vec3 b = tgt[i].xyz;
        if (grp == 6) {
            vec3 q = b - formCenter;
            float breathe = 1.0 + formPulse + 0.045*loud*sin(length(q)*2.6 + q.y*2.0 - t*15.0);
            b = formCenter + spinAbout(q, formAxis, formSpin) * breathe;
        }
        if (grp == 6) {
            // the figure is wound up out of the sand, then turns rigidly with a live shimmer
            float dur = max(tgt[i].w, 0.05);
            float s = (t - t0 - start[i].w) / dur;
            if (s <= 0.0) { v = vec3(0.0); glow *= exp(-dt*glowDecay); }
            else {
                if (s < 1.0) {
                    float e = s*s*s*(s*(s*6.0-15.0)+10.0);
                    float bump = sin(3.14159*s);
                    vec2 ra = start[i].xz - asmCenter.xz, rb = b.xz - asmCenter.xz;
                    float th0 = atan(ra.y, ra.x);
                    float th = th0 + (mod(atan(rb.y, rb.x) - th0 + 3.14159, 6.28318) - 3.14159)*e + asmBias*bump*(0.75 + 0.5*seed);
                    float rad = mix(length(ra), length(rb), e);
                    vec3 q = vec3(asmCenter.x + rad*cos(th), mix(start[i].y, b.y, e) + asmLift*bump*seed, asmCenter.z + rad*sin(th));
                    q = mix(q, b, smoothstep(0.80, 1.0, s));
                    v = (q - p)/max(dt, 1e-4); p = q;
                    glow = 0.40*bump*bump;
                } else {
                    p = b + curl(b*2.5 + seed*7.0)*(0.008 + 0.035*loud);
                    v = vec3(0.0);
                    float band = pow(0.5 + 0.5*sin(tgt[i].y*1.9 + length(tgt[i].xz)*0.8 - t*10.0), 3.0);
                    float want = 0.10 + loud*0.85*band + 0.10*band;
                    glow = mix(glow, want, 0.25);
                }
            }
            pos[i].xyz = p; vel[i].xyz = v; attr[i].z = glow;
            return;
        }
        float k = spring * (0.55 + 0.9*seed);
        if (t < t0 + start[i].w) {
            v *= exp(-dt*4.0);
            if (p.y > r + 0.001) v.y -= 7.0*dt;
            p += v*dt;
            if (p.y < r) { p.y = r; v.y = 0.0; }
            glow *= exp(-dt*glowDecay);
            pos[i].xyz = p; vel[i].xyz = v; attr[i].z = glow;
            return;
        }
        v += ((b - p)*k - v*damp*(0.8+0.4*seed)) * dt;
        v += curl(p*1.4 + seed*3.0) * jitter * dt;
        p += v*dt;
        if (p.y < r) { p.y = r; v.y = abs(v.y)*0.2; }
        float sp = length(v);
        glow = max(glow*exp(-dt*glowDecay), clamp(sp*0.11 - 0.05, 0.0, 1.0));
        if (grp == 6) {
            // once it has arrived, light runs along the figure in time with the voice
            float arrived = smoothstep(0.35, 1.1, t - t0 - start[i].w);
            float band = pow(0.5 + 0.5*sin(tgt[i].y*1.9 + length(tgt[i].xz)*0.8 - t*10.0), 3.0);
            glow = mix(min(glow, 0.40), 0.14 + loud*0.85*band + 0.10*band, arrived);
        }
    } else if (mode == 5) {
        // gathering: each grain sweeps round the axis and settles into the figure, then stays alive
        vec3 b = pose(tgt[i].xyz, grp);
        float dur = max(tgt[i].w, 0.05);
        float s = (t - t0 - start[i].w) / dur;
        if (s <= 0.0) {
            v = vec3(0.0); glow *= exp(-dt*glowDecay);
        } else if (s < 1.0) {
            float e = s*s*s*(s*(s*6.0-15.0)+10.0);
            float bump = sin(3.14159*s);
            vec2 ra = start[i].xz - asmCenter.xz, rb = b.xz - asmCenter.xz;
            float th0 = atan(ra.y, ra.x);
            float dth = mod(atan(rb.y, rb.x) - th0 + 3.14159, 6.28318) - 3.14159;
            float th = th0 + dth*e + asmBias*bump*(0.75 + 0.5*seed);
            float rad = mix(length(ra), length(rb), e);
            vec3 q = vec3(asmCenter.x + rad*cos(th), mix(start[i].y, b.y, e) + asmLift*bump*(0.25 + 0.75*seed),
                          asmCenter.z + rad*sin(th));
            q = mix(q, b, smoothstep(0.82, 1.0, s));
            if (grp == 8) q = mix(start[i].xyz, b, e) + vec3(0.0, 0.8*bump*seed, 0.0);
            v = (q - p)/max(dt, 1e-4);
            p = q;
            glow = asmGlow*bump*bump;
        } else {
            p = b + curl(b*3.0 + seed*9.0)*0.004;
            v = vec3(0.0);
            glow *= exp(-dt*glowDecay);
            if (grp == 8) voice(b, seed, p, glow);
        }
    } else if (mode == 6) {
        // the figure turns back into loose sand and pours onto the plate
        float at = t0 + start[i].w;
        if (t >= at) {
            if (t - dt < at) {
                vec2 out2 = normalize(p.xz - asmCenter.xz + 1e-4);
                v = vec3(out2.x*(0.2 + 1.1*seed) + rnd.x*0.35, -2.0 - 3.0*rndU, out2.y*(0.2 + 1.1*seed) + rnd.z*0.35);
            }
            v.y -= 30.0*dt;
            p += v*dt;
            if (p.y <= r) { p.y = r; v.y = 0.0; v.xz *= exp(-dt*5.0); }
        }
        glow = max(glow*exp(-dt*glowDecay), clamp(length(v)*0.035, 0.0, 0.45));
    } else if (mode == 4) {
        // the written words lift off again into a vortex around `center`
        float s = clamp((t - t0 - start[i].w)/0.5, 0.0, 1.0);
        vec3 d = p - center;
        vec3 tang = normalize(vec3(-d.z, 0.0, d.x) + 1e-5);
        float targetY = 0.4 + lift * (0.15 + seed*seed);
        v += (tang*swirl*(0.5+seed) - vec3(d.x,0,d.z)*spring*0.12) * dt * s;
        v.y += ((targetY - p.y)*spring*0.35 - v.y*1.2) * dt * s;
        v += curl(p*0.9 + seed*2.0) * jitter * dt * s;
        v *= exp(-dt*damp*0.25);
        p += v*dt;
        if (p.y < r) p.y = r;
        glow = max(glow*exp(-dt*glowDecay), clamp(length(v)*0.12 + (p.y-0.3)*0.25, 0.0, 1.0)*s);
    } else {
        v *= exp(-dt*8.0);
        glow *= exp(-dt*glowDecay);
        if (loud > 0.001 && h1(sd+21u) < loud*0.02) v.y += loud*1.2*h1(sd+22u);
        if (p.y > tgt[i].y + 0.001) v.y -= 14.0*dt;
        p += v*dt;
        if (p.y < r) { p.y = r; v.y = abs(v.y)*0.1; }
    }
    pos[i].xyz = p;
    vel[i].xyz = v;
    attr[i].z = glow;
}
"""
