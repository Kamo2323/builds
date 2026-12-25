// The path tracer. Hardware ray queries, thin-lens depth of field, shutter-time motion
// blur, sun + sky lighting, multi-bounce, water, translucent paper and dusty air.
#include "common.slang"
#include "canyon.slang"
#include "materials.slang"

static const int SKY_W = 2048;
static const int SKY_H = 1024;

struct Frame
{
    float3 camPos0; float tanHalf;
    float3 camPos1; float aspect;
    float3 camR0; float focus0;
    float3 camU0; float focus1;
    float3 camF0; float aperture;
    float3 camR1; float time;
    float3 camU1; uint frame;
    float3 camF1; uint spp;
    float3 planeP0; uint width;
    float3 planeP1; uint height;
    float3 planeX0; uint sampleStart;
    float3 planeY0; uint sampleCount;
    float3 planeZ0; float fogDensity;
    float3 planeX1; float fogHeight;
    float3 planeY1; float slotDust;
    float3 planeZ1; uint numFoamRocks;
    float3 sunDir; float shutter;
    float3 sunColor; float skyBoost;
    float3 hazeTint; float fillLight;
    float paperFill; float shaftBoost; float2 pad;
};
uniform Frame f;

RaytracingAccelerationStructure sceneAS;
RaytracingAccelerationStructure planeAS;
StructuredBuffer<float> positions;
StructuredBuffer<float> normals;
StructuredBuffer<uint> indices;
StructuredBuffer<uint4> instanceData; // vertex offset, index offset, material, tint bits
StructuredBuffer<float> planePos;
StructuredBuffer<float> planeNrm;
StructuredBuffer<float> planeRest;    // x, y, z, panel
StructuredBuffer<uint> planeIdx;
StructuredBuffer<float4> foamRocks;   // x, z, radius, _
StructuredBuffer<float4> sky;

RWStructuredBuffer<float4> accDirect;
RWStructuredBuffer<float4> accIndirect;
RWStructuredBuffer<float4> accNormalDepth;
RWStructuredBuffer<float4> accAlbedo;

// ---------------------------------------------------------------- random ----
struct Rng
{
    uint s;
    [mutating] float next()
    {
        s = s * 747796405u + 2891336453u;
        uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
        w = (w >> 22u) ^ w;
        return float(w >> 8) * (1.0 / 16777216.0);
    }
    [mutating] float2 next2() { float a = next(); float b = next(); return float2(a, b); }
};

// ---------------------------------------------------------------- sky -------
float3 skyRadiance(float3 d)
{
    float u = atan2(d.x, d.z) / (2.0 * PI) + 0.5;
    float v = acos(clamp(d.y, -1.0, 1.0)) / PI;
    float x = u * SKY_W - 0.5;
    float y = clamp(v * SKY_H - 0.5, 0.0, SKY_H - 1.001);
    int x0 = int(floor(x));
    int y0 = int(y);
    float fx = x - x0, fy = y - y0;
    int xa = (x0 + SKY_W) % SKY_W;
    int xb = (x0 + 1 + SKY_W) % SKY_W;
    float3 a = lerp(sky[y0 * SKY_W + xa].rgb, sky[y0 * SKY_W + xb].rgb, fx);
    float3 b = lerp(sky[(y0 + 1) * SKY_W + xa].rgb, sky[(y0 + 1) * SKY_W + xb].rgb, fx);
    return lerp(a, b, fy) * f.skyBoost;
}

static const float SUN_COS = 0.999962;      // visible disk, about 0.5 degrees
static const float SUN_SOFT = 0.011;        // cone used for soft shadows

float3 sunDisk(float3 d)
{
    float c = dot(d, f.sunDir);
    if (c < SUN_COS) return 0.0;
    float r = saturate((1.0 - c) / (1.0 - SUN_COS));
    return f.sunColor * 420.0 * (1.0 - 0.45 * r);
}

float3 sampleSun(inout Rng rng)
{
    float2 u = rng.next2();
    float r = sqrt(u.x) * SUN_SOFT;
    float a = u.y * 2.0 * PI;
    float3 t, b;
    basisFrom(f.sunDir, t, b);
    return normalize(f.sunDir + (t * cos(a) + b * sin(a)) * r);
}

float3 cosineDir(float3 n, inout Rng rng)
{
    float2 u = rng.next2();
    float r = sqrt(u.x);
    float a = u.y * 2.0 * PI;
    float3 t, b;
    basisFrom(n, t, b);
    return normalize(t * (r * cos(a)) + b * (r * sin(a)) + n * sqrt(max(0.0, 1.0 - u.x)));
}

// ---------------------------------------------------------------- tracing ---
struct Hit
{
    int type; // 0 sky, 1 rock, 2 paper, 3 water
    float t;
    uint inst;
    uint prim;
    float2 bary;
    float3x4 o2w;
};

struct Pose { float3 p, x, y, z; };

Pose planePose(float t)
{
    Pose q;
    q.p = lerp(f.planeP0, f.planeP1, t);
    q.x = normalize(lerp(f.planeX0, f.planeX1, t));
    q.y = normalize(lerp(f.planeY0, f.planeY1, t));
    q.z = normalize(lerp(f.planeZ0, f.planeZ1, t));
    return q;
}

bool tracePlane(float3 ro, float3 rd, float tmax, float time, out float th, out uint prim, out float2 bary)
{
    th = tmax; prim = 0; bary = 0.0;
    Pose q = planePose(time);
    float3 d = ro - q.p;
    float3 lo = float3(dot(d, q.x), dot(d, q.y), dot(d, q.z));
    float3 ld = float3(dot(rd, q.x), dot(rd, q.y), dot(rd, q.z));
    float b = dot(lo, ld);
    float c = dot(lo, lo) - 0.045;
    if (c > 0.0 && (b > 0.0 || b * b - c < 0.0)) return false;
    RayDesc r;
    r.Origin = lo; r.Direction = ld; r.TMin = 0.0004; r.TMax = tmax;
    RayQuery<RAY_FLAG_FORCE_OPAQUE> rq;
    rq.TraceRayInline(planeAS, RAY_FLAG_NONE, 0xFF, r);
    while (rq.Proceed()) {}
    if (rq.CommittedStatus() != COMMITTED_TRIANGLE_HIT) return false;
    th = rq.CommittedRayT();
    prim = rq.CommittedPrimitiveIndex();
    bary = rq.CommittedTriangleBarycentrics();
    return true;
}

Hit traceScene(float3 ro, float3 rd, float tmax, float time, bool water)
{
    Hit h;
    h.type = 0; h.t = tmax; h.inst = 0; h.prim = 0; h.bary = 0.0;
    h.o2w = float3x4(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0);
    RayDesc r;
    r.Origin = ro; r.Direction = rd; r.TMin = 0.0006; r.TMax = tmax;
    RayQuery<RAY_FLAG_FORCE_OPAQUE> rq;
    rq.TraceRayInline(sceneAS, RAY_FLAG_NONE, 0xFF, r);
    while (rq.Proceed()) {}
    if (rq.CommittedStatus() == COMMITTED_TRIANGLE_HIT)
    {
        h.type = 1;
        h.t = rq.CommittedRayT();
        h.inst = rq.CommittedInstanceID();
        h.prim = rq.CommittedPrimitiveIndex();
        h.bary = rq.CommittedTriangleBarycentrics();
        h.o2w = rq.CommittedObjectToWorld3x4();
    }
    float pt; uint pp; float2 pb;
    if (tracePlane(ro, rd, h.t, time, pt, pp, pb))
    {
        h.type = 2; h.t = pt; h.prim = pp; h.bary = pb;
    }
    if (water && rd.y < -1e-5 && ro.y > 0.0)
    {
        float tw = -ro.y / rd.y;
        if (tw < h.t && ro.z + rd.z * tw > HEAD_Z + 0.2)
        {
            h.type = 3; h.t = tw;
        }
    }
    return h;
}

// Fraction of sunlight that reaches p. Paper lets some through, tinted.
float3 sunVisibility(float3 p, float3 l, float time)
{
    RayDesc r;
    r.Origin = p; r.Direction = l; r.TMin = 0.0012; r.TMax = 900.0;
    RayQuery<RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH> rq;
    rq.TraceRayInline(sceneAS, RAY_FLAG_NONE, 0xFF, r);
    while (rq.Proceed()) {}
    if (rq.CommittedStatus() == COMMITTED_TRIANGLE_HIT) return 0.0;
    float t; uint pr; float2 b;
    if (tracePlane(p, l, 900.0, time, t, pr, b)) return float3(0.16, 0.12, 0.08);
    return 1.0;
}

// ---------------------------------------------------------------- surfaces --
struct RockHit { float3 n; float3 ng; uint mat; float tint; };

float3 loadV(StructuredBuffer<float> buf, uint i) { return float3(buf[i * 3], buf[i * 3 + 1], buf[i * 3 + 2]); }

RockHit rockGeometry(Hit h, float3 rd)
{
    uint4 d = instanceData[h.inst];
    uint o = d.y + h.prim * 3;
    uint i0 = indices[o] + d.x, i1 = indices[o + 1] + d.x, i2 = indices[o + 2] + d.x;
    float3 w = float3(1.0 - h.bary.x - h.bary.y, h.bary.x, h.bary.y);
    float3 n = loadV(normals, i0) * w.x + loadV(normals, i1) * w.y + loadV(normals, i2) * w.z;
    float3 p0 = loadV(positions, i0);
    float3 ng = cross(loadV(positions, i1) - p0, loadV(positions, i2) - p0);
    float3 m0 = float3(h.o2w[0][0], h.o2w[0][1], h.o2w[0][2]);
    float3 m1 = float3(h.o2w[1][0], h.o2w[1][1], h.o2w[1][2]);
    float3 m2 = float3(h.o2w[2][0], h.o2w[2][1], h.o2w[2][2]);
    float3 c0 = cross(m1, m2), c1 = cross(m2, m0), c2 = cross(m0, m1);
    float3 wn = normalize(float3(dot(c0, n), dot(c1, n), dot(c2, n)));
    float3 wg = normalize(float3(dot(c0, ng), dot(c1, ng), dot(c2, ng)));
    if (dot(wg, rd) > 0.0) wg = -wg;
    if (dot(wn, wg) < 0.0) wn = -wn;
    RockHit r;
    r.n = wn; r.ng = wg; r.mat = d.z; r.tint = asfloat(d.w);
    return r;
}

Paper paperAt(Hit h, float time, float fp, out float3 geoN)
{
    uint o = h.prim * 3;
    uint i0 = planeIdx[o], i1 = planeIdx[o + 1], i2 = planeIdx[o + 2];
    float3 w = float3(1.0 - h.bary.x - h.bary.y, h.bary.x, h.bary.y);
    float3 n = loadV(planeNrm, i0) * w.x + loadV(planeNrm, i1) * w.y + loadV(planeNrm, i2) * w.z;
    float4 a0 = float4(planeRest[i0 * 4], planeRest[i0 * 4 + 1], planeRest[i0 * 4 + 2], planeRest[i0 * 4 + 3]);
    float4 a1 = float4(planeRest[i1 * 4], planeRest[i1 * 4 + 1], planeRest[i1 * 4 + 2], planeRest[i1 * 4 + 3]);
    float4 a2 = float4(planeRest[i2 * 4], planeRest[i2 * 4 + 1], planeRest[i2 * 4 + 2], planeRest[i2 * 4 + 3]);
    float4 rest = a0 * w.x + a1 * w.y + a2 * w.z;
    Pose q = planePose(time);
    float3 wn = normalize(q.x * n.x + q.y * n.y + q.z * n.z);
    float3 across = normalize(q.x - wn * dot(q.x, wn));
    Paper m = paperMaterial(rest.xyz, rest.w, wn, across, fp);
    geoN = wn;
    return m;
}

// ---------------------------------------------------------------- water -----
float waveHeight(float2 p, float t, float rapid)
{
    float h = 0.0;
    float calm = 0.55 + 0.9 * smoothstep(0.45, 0.75, vnoise(float3(p.x * 0.23, (p.y - t * 0.5) * 0.12, 7.0)));
    h += vnoise(float3(p.x * 1.1, (p.y - t * 0.75) * 0.65, t * 0.22)) * 0.011;
    h += vnoise(float3(p.x * 2.9 + 4.0, (p.y - t * 0.95) * 2.0, t * 0.45)) * 0.0046 * calm;
    h += vnoise(float3((p.x + p.y * 0.35) * 7.5, (p.y - t * 1.1) * 5.2, t * 0.9)) * 0.0010 * calm;
    h += vnoise(float3(p.x * 19.0, (p.y - t * 1.2) * 15.0, t * 1.6)) * 0.00042 * calm;
    h += vnoise(float3(p.x * 57.0, (p.y - t * 1.3) * 49.0, t * 2.7)) * 0.00011 * calm;
    if (rapid > 0.001)
        h += rapid * (vnoise(float3(p.x * 9.0, (p.y - t * 1.6) * 9.0, t * 3.2)) * 0.014 + vnoise(float3(p.x * 21.0, (p.y - t * 1.9) * 21.0, t * 5.0)) * 0.005);
    return h;
}

// Foam rings and wakes around the rocks that break the surface.
float2 foamAt(float2 p, float t)
{
    float ring = 0.0, rapid = 0.0;
    // thicker white water while the camera is low over the river
    float low = smoothstep(8.5, 10.0, f.time) * (1.0 - smoothstep(15.0, 15.45, f.time));
    for (uint i = 0; i < f.numFoamRocks; i++)
    {
        float4 r = foamRocks[i];
        float2 d = p - r.xy;
        if (abs(d.x) > r.z + 2.5 || d.y < -r.z - 0.6 || d.y > r.z + 4.0) continue;
        float wob = (vnoise(float3(p * 7.0, t * 1.7)) - 0.5) * 0.20 * r.z + (vnoise(float3(p * 19.0, t * 3.0)) - 0.5) * 0.07;
        float e = length(d) - r.z * 0.98 + wob;
        float up = saturate(0.75 - d.y / max(r.z, 0.05) * 0.45);
        ring = max(ring, exp(-max(e, 0.0) / ((0.030 + r.z * 0.065) * (1.0 + 1.6 * low))) * up * (0.95 + 0.30 * low) * step(-0.2, e));
        if (d.y > 0.0)
        {
            float spread = r.z * (0.7 + d.y * 0.22);
            float edge = abs(abs(d.x + wob) - spread);
            float wake = exp(-edge / 0.07) * exp(-d.y / (0.8 + r.z * 1.8));
            float trail = exp(-sq(d.x / (r.z * 0.6))) * exp(-d.y / (0.5 + r.z));
            ring = max(ring, (wake * 0.70 + trail * 0.68) * (1.0 + 0.45 * low));
            rapid = max(rapid, exp(-sq(d.x / (spread * 1.3))) * exp(-d.y / (1.2 + r.z * 2.0)));
        }
        rapid = max(rapid, exp(-max(e, 0.0) / 0.3));
    }
    return float2(ring, rapid);
}

float3 waterNormal(float2 p, float t, float rapid, float fp)
{
    float e = max(0.004, fp * 0.8);
    float h0 = waveHeight(p, t, rapid);
    float hx = waveHeight(p + float2(e, 0.0), t, rapid);
    float hz = waveHeight(p + float2(0.0, e), t, rapid);
    float flatten = 1.0 / (1.0 + fp * 9.0);
    return normalize(float3(-(hx - h0) / e * flatten, 1.0, -(hz - h0) / e * flatten));
}

// Direct + cheap fill for a surface seen in a reflection or under water.
float3 shadeSimple(float3 ro, float3 rd, float time, inout Rng rng)
{
    Hit h = traceScene(ro, rd, 900.0, time, false);
    if (h.type == 0) return skyRadiance(rd);
    float3 p = ro + rd * h.t;
    float3 l = sampleSun(rng);
    if (h.type == 2)
    {
        float3 gn;
        Paper m = paperAt(h, time, 0.002, gn);
        float3 n = dot(m.n, rd) > 0.0 ? -m.n : m.n;
        float cs = dot(n, l);
        float3 vis = sunVisibility(p + n * (cs > 0.0 ? 0.002 : -0.002), l, time);
        float3 c = (cs > 0.0 ? m.refl * cs : m.trans * -cs) * f.sunColor / PI * vis;
        float3 amb = skyRadiance(float3(0, 1, 0)) * 0.6 + float3(0.20, 0.11, 0.07) * f.sunColor.r * 0.12;
        return c + m.refl * amb;
    }
    RockHit rk = rockGeometry(h, rd);
    Surf s = rockMaterial(p, rk.n, rk.ng, rk.mat, h.t * 0.002 + 0.004, false, rk.tint);
    float3 c = s.albedo / PI * f.sunColor * saturate(dot(s.n, l)) * sunVisibility(p + rk.ng * 0.004, l, time);
    float3 bd = cosineDir(s.n, rng);
    Hit h2 = traceScene(p + rk.ng * 0.004, bd, 60.0, time, false);
    if (h2.type == 0)
        c += s.albedo * skyRadiance(bd);
    else if (h2.type == 1)
    {
        float3 p2 = p + rk.ng * 0.004 + bd * h2.t;
        RockHit r2 = rockGeometry(h2, bd);
        float3 a2 = strataColor(strataCoord(p2), 0.3);
        c += s.albedo * a2 * f.sunColor / PI * saturate(dot(r2.n, l)) * sunVisibility(p2 + r2.ng * 0.01, l, time);
        c += s.albedo * a2 * f.fillLight * f.sunColor * 0.012;
    }
    return c;
}

float causticPattern(float2 p, float t)
{
    float3 q = float3(p * 5.2, t * 0.9);
    q.xy += float2(vnoise(q * 0.8), vnoise(q * 0.8 + 11.0)) * 1.3;
    float a = 1.0 - abs(snoise(q));
    float b = 1.0 - abs(snoise(q * 1.7 + float3(3.0, 7.0, t * 0.4)));
    return 0.80 + 1.25 * pow(a * b, 5.0);
}

// Rounded stones on the river bed: a cellular pattern with a domed shape per cell.
float3 riverStones(float2 p, float2 sunXZ, float3 sand)
{
    float2 warp = float2(vnoise(float3(p * 9.0, 1.0)), vnoise(float3(p * 9.0, 7.0))) - 0.5;
    float2 q = p * 11.0 + warp * 0.9;
    int2 i = int2(floor(q));
    float2 fr = q - floor(q);
    float d1 = 8.0, d2 = 8.0, id = 0.0;
    float2 toC = 0.0;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
        {
            int3 c = int3(i.x + x, i.y + y, 5);
            float2 o = float2(hash31(c), hash31(c + int3(0, 0, 17)));
            float2 r = float2(x, y) + o - fr;
            float d = dot(r, r);
            if (d < d1) { d2 = d1; d1 = d; id = hash31(c + int3(0, 0, 41)); toC = r; }
            else if (d < d2) d2 = d;
        }
    float radius = 0.30 + 0.42 * frac(id * 13.7);
    float edge = smoothstep(0.02, 0.16, sqrt(d2) - sqrt(d1)) * (1.0 - smoothstep(radius - 0.10, radius, sqrt(d1) + (vnoise(float3(p * 37.0, 5.0)) - 0.5) * 0.22));
    float patch = smoothstep(0.36, 0.60, vnoise(float3(p * 1.3, 3.0)));
    float present = step(0.30, frac(id * 7.31)) * patch;
    float3 stone = id < 0.33 ? float3(0.36, 0.17, 0.09) : (id < 0.58 ? float3(0.30, 0.26, 0.19) : (id < 0.82 ? float3(0.52, 0.38, 0.23) : float3(0.13, 0.10, 0.08)));
    stone *= 0.85 + 0.3 * vnoise(float3(p * 90.0, 2.0));
    float dome = 1.0 + 0.75 * clamp(-dot(toC, sunXZ) * 1.6, -0.5, 0.5);
    float gravel = vnoise(float3(p * 47.0 + warp * 3.0, 11.0));
    float3 base = sand * (0.85 + 0.3 * vnoise(float3(p * 55.0, 9.0)));
    base = lerp(base, float3(0.16, 0.12, 0.08), smoothstep(0.68, 0.76, gravel));
    base = lerp(base, float3(0.60, 0.48, 0.32), smoothstep(0.30, 0.22, gravel));
    float contact = 1.0 - 0.35 * present * (1.0 - edge);
    return lerp(base * contact, stone * dome, edge * present);
}

float3 shadeWater(float3 p, float3 rd, float time, float fp, inout Rng rng)
{
    float t = f.time + (time - 0.5) * f.shutter;
    float2 foam = foamAt(p.xz, t);
    float3 n = waterNormal(p.xz, t, foam.y, fp);
    float3 v = -rd;
    if (dot(n, v) < 0.02) n = normalize(n + v * (0.02 - dot(n, v)) * 1.5);
    float cosV = saturate(dot(n, v));
    float F = saturate((0.021 + 0.979 * pow(1.0 - cosV, 5.0)) * 1.55 + 0.022);

    // reflection
    float3 r = reflect(rd, n);
    if (r.y < 0.008) { r.y = 0.008 + (0.008 - r.y) * 0.3; r = normalize(r); }
    float3 refl = shadeSimple(p + float3(0, 0.002, 0), r, time, rng);

    // refraction down to the bed
    float3 tr = refract(rd, n, 1.0 / 1.333);
    Hit h = traceScene(p - float3(0, 0.002, 0), tr, 12.0, time, false);
    float depthT = h.type == 0 ? 12.0 : h.t;
    float3 l = sampleSun(rng);
    float3 surfVis = sunVisibility(p + float3(0, 0.004, 0), l, time);
    float3 sigma = float3(1.30, 0.62, 0.66);
    float3 body = float3(0.008, 0.040, 0.040) * (surfVis * f.sunColor * max(l.y, 0.12) * 0.55 + skyRadiance(float3(0, 1, 0)) * 1.1);
    float3 bed = 0.0;
    if (h.type == 1)
    {
        float3 bp = p + tr * h.t;
        RockHit rk = rockGeometry(h, tr);
        Surf s = rockMaterial(bp, rk.n, rk.ng, rk.mat, fp, false, rk.tint);
        float3 lw = refract(-l, float3(0, 1, 0), 1.0 / 1.333);
        float up = max(-lw.y, 0.3);
        float bedDepth = max(-bp.y, 0.0);
        float3 exitP = bp - lw * (bedDepth / up);
        float3 vis = sunVisibility(float3(exitP.x, 0.003, exitP.z), l, time);
        float c = causticPattern(bp.xz, t);
        float3 E = f.sunColor * max(l.y, 0.0) * vis * exp(-sigma * bedDepth / up) * lerp(1.0, c, saturate(bedDepth * 6.0));
        float3 sand = lerp(s.albedo, luminance(s.albedo) * float3(0.95, 0.98, 0.80), 0.45) * (0.8 + 0.4 * vnoise(float3(bp.x * 1.7, 2.0, bp.z * 1.7)));
        float3 stone = rk.mat == MAT_FLOOR ? riverStones(bp.xz, normalize(f.sunDir.xz + 1e-4), sand) : sand;
        bed = stone * 0.55 * (E / PI + skyRadiance(float3(0, 1, 0)) * 0.55 * exp(-sigma * bedDepth));
    }
    float3 T = exp(-sigma * depthT);
    float3 refr = bed * T + body * (1.0 - T);

    float3 col = refl * F + refr * (1.0 - F);

    // sun glitter (GGX highlight for the sun's solid angle)
    float3 hv = normalize(v + l);
    float rough = 0.016 + fp * 0.14 + foam.y * 0.05;
    float a2 = sq(rough);
    float nh = saturate(dot(n, hv));
    float D = a2 / (PI * sq(nh * nh * (a2 - 1.0) + 1.0));
    float Fh = 0.021 + 0.979 * pow(1.0 - saturate(dot(v, hv)), 5.0);
    float spec = D * Fh / max(4.0 * cosV, 0.25);
    // no glitter down in the slot: a lone hot facet there reads as a flash
    col += min(f.sunColor * spec * surfVis * 0.55, 38.0) * (0.03 + 0.97 * smoothstep(48.0, 68.0, p.z));

    // foam
    if (foam.x > 0.01)
    {
        float tx = vnoise(float3(p.x * 34.0, (p.z - t * 0.6) * 24.0, t * 2.6));
        float tx2 = vnoise(float3(p.x * 95.0, (p.z - t * 0.8) * 75.0, t * 4.0));
        float patchy = vnoise(float3(p.x * 5.5, (p.z - t * 0.5) * 4.0, t * 0.9));
        float mask = saturate((foam.x * (0.55 + 1.5 * patchy) - (tx * 0.6 + tx2 * 0.4)) * 2.8);
        float3 foamLight = (f.sunColor * (0.32 + 0.75 * saturate(f.sunDir.y)) * surfVis / PI + luminance(skyRadiance(float3(0, 1, 0))) * float3(1.05, 0.98, 0.92));
        // break the white water into streaks and clumps of bubbles, or it looks painted on
        float low = smoothstep(8.5, 10.0, f.time) * (1.0 - smoothstep(15.0, 15.45, f.time));
        float lace = vnoise(float3(p.x * 52.0, (p.z - t * 0.7) * 21.0, t * 3.2)) * 0.65 + vnoise(float3(p.x * 150.0, (p.z - t * 0.9) * 95.0, t * 5.0)) * 0.35;
        mask *= lerp(1.0, 0.18 + 0.95 * smoothstep(0.30, 0.68, lace), low);
        col = lerp(col, float3(0.90, 0.88, 0.83) * foamLight * lerp(1.0, 0.72 + 0.55 * lace, low), saturate(mask) * 0.93);
    }
    return col;
}

// ---------------------------------------------------------------- air -------
float airDensity(float3 p, float t)
{
    float d = f.fogDensity * exp(-max(p.y, 0.0) / f.fogHeight);
    if (f.slotDust > 0.0 && p.z > 3.0 && p.z < 72.0 && p.y < 28.0)
    {
        float w = smoothstep(5.0, 19.0, p.z) * (1.0 - smoothstep(42.0, 60.0, p.z));
        float3 q = p * float3(0.75, 0.48, 0.75) + float3(t * 0.10, -t * 0.16, t * 0.05);
        float wisps = smoothstep(0.42, 0.78, vnoise(q) * 0.66 + vnoise(q * 3.1) * 0.34);
        d += f.slotDust * w * (0.16 + 2.4 * wisps);
    }
    // spray and mist hanging low over the river
    if (p.y < 1.2 && p.z > 66.0)
        d += 0.010 * exp(-max(p.y, 0.0) * 4.0) * vnoise(p * 0.8 + float3(0.0, 0.0, -t * 0.5));
    return d;
}

// Light cookie in the plane facing the sun: breaks the slot light into separate shafts.
float shafts(float3 p, float t)
{
    float3 e1, e2;
    basisFrom(f.sunDir, e1, e2);
    float2 q = float2(dot(p, e1), dot(p, e2));
    float n = vnoise(float3(q * 1.05, t * 0.11)) * 0.66 + vnoise(float3(q * 2.7 + 7.0, t * 0.19)) * 0.34;
    return 0.04 + 3.8 * smoothstep(0.52, 0.69, n);
}

float phaseHG(float c, float g) { return (1.0 - g * g) / (4.0 * PI * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }

void inScatter(float3 ro, float3 rd, float dist, float time, float strat, inout Rng rng, out float3 L, out float T)
{
    float far = min(dist, f.slotDust > 0.001 ? lerp(110.0, 30.0, saturate(f.slotDust * 90.0)) : 110.0);
    const int N = 5;
    L = 0.0;
    float od = 0.0;
    float prevT = 0.0;
    float mu = dot(rd, f.sunDir);
    float phase = 0.62 * phaseHG(mu, 0.66) + 0.38 * phaseHG(mu, 0.0);
    float3 l = sampleSun(rng);
    float jitter = frac(strat + rng.next() * 0.2);
    for (int i = 0; i < N; i++)
    {
        float u = (i + jitter) / N;
        float t = far * u * u;
        float w = far * 2.0 * u / N;
        float3 p = ro + rd * t;
        float d = airDensity(p, f.time);
        float tr = exp(-(od + d * (t - prevT) * 0.5));
        od += d * (t - prevT);
        prevT = t;
        float3 vis = sunVisibility(p, l, time);
        float3 beam = f.sunColor;
        if (f.slotDust > 0.0 && p.z < 72.0)
        {
            float k = saturate(f.slotDust * 90.0) * (1.0 - smoothstep(42.0, 58.0, p.z));
            vis *= lerp(1.0, shafts(p, f.time), k);
            // pale dust, brighter than physics would give, so the beams read against red walls
            beam = lerp(f.sunColor, luminance(f.sunColor) * float3(1.62, 1.00, 0.50), k * 0.75) * lerp(1.0, f.shaftBoost, k * smoothstep(1.0, 5.0, t));
        }
        float3 amb = f.hazeTint * f.skyBoost * 0.035;
        L += (beam * vis * phase + amb) * d * tr * w;
    }
    od += airDensity(ro + rd * far, f.time) * (far - prevT);
    T = exp(-od);
}

float3 aerial(float3 col, float3 rd, float dist)
{
    float h = 1.0 - exp(-max(dist - 45.0, 0.0) * f.fogDensity * 0.42);
    float3 hd = normalize(float3(rd.x, max(rd.y, 0.0) * 0.4 + 0.045, rd.z));
    float3 haze = skyRadiance(hd) * f.hazeTint;
    return lerp(col, haze, h * 0.92);
}

// ---------------------------------------------------------------- main ------
[shader("compute")]
[numthreads(8, 8, 1)]
void main(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= f.width || id.y >= f.height) return;
    uint pix = id.y * f.width + id.x;
    float3 sumD = 0.0, sumI = 0.0, sumA = 0.0;
    float4 sumND = 0.0;
    uint ph = hashU(pix * 1973u + 7u);
    float2 rot = float2(float(ph & 0xFFFF), float(ph >> 16)) / 65536.0;
    uint ph2 = hashU(ph ^ (f.frame * 9277u + 13u));
    float2 rot2 = float2(float(ph2 & 0xFFFF), float(ph2 >> 16)) / 65536.0;

    for (uint k = 0; k < f.sampleCount; k++)
    {
        uint si = f.sampleStart + k;
        Rng rng;
        rng.s = hashU(pix ^ hashU(si * 8191u + f.frame * 131071u));

        float2 jit = frac(rot2 + float2(0.7548776662, 0.5698402910) * float(si + 1));
        float time = frac(rot2.x * 7.13 + (float(si) + rng.next()) / float(f.spp));
        float2 lensU = frac(rot + rot2.yx + float2(0.8191725134, 0.6710436067) * float(si + 1));

        float3 cp = lerp(f.camPos0, f.camPos1, time);
        float3 cr = normalize(lerp(f.camR0, f.camR1, time));
        float3 cu = normalize(lerp(f.camU0, f.camU1, time));
        float3 cf = normalize(lerp(f.camF0, f.camF1, time));
        float focus = lerp(f.focus0, f.focus1, time);
        float2 ndc = (float2(id.xy) + jit) / float2(f.width, f.height) * 2.0 - 1.0;
        float3 dir = cf + cr * (ndc.x * f.tanHalf * f.aspect) - cu * (ndc.y * f.tanHalf);
        float3 focal = cp + dir * focus;
        float lr = sqrt(lensU.x) * f.aperture;
        float la = lensU.y * 2.0 * PI;
        float3 ro = cp + cr * (lr * cos(la)) + cu * (lr * sin(la));
        float3 rd = normalize(focal - ro);
        float pixAngle = 2.0 * f.tanHalf / float(f.height);

        Hit h = traceScene(ro, rd, 2000.0, time, true);
        float3 direct = 0.0, indirect = 0.0, albedo = 1.0, nrm = -rd;
        float depth = h.type == 0 ? 2000.0 : h.t;

        if (h.type == 0)
        {
            direct = skyRadiance(rd) + sunDisk(rd);
        }
        else if (h.type == 3)
        {
            float3 p = ro + rd * h.t;
            float fp = h.t * pixAngle / max(-rd.y, 0.12);
            direct = shadeWater(p, rd, time, fp, rng);
            nrm = float3(0, 1, 0);
            direct = aerial(direct, rd, h.t);
        }
        else
        {
            // rock or paper: up to three bounces
            float3 p = ro + rd * h.t;
            float3 thr = 1.0;
            float3 curDir = rd;
            Hit cur = h;
            for (int bounce = 0; bounce < 4; bounce++)
            {
                float3 l = sampleSun(rng);
                float3 n, ng, refl, trans = 0.0;
                float rough = 0.8, specF0 = 0.0;
                bool isPaper = cur.type == 2;
                bool isLeaf = false;
                if (isPaper)
                {
                    float3 gn;
                    Paper m = paperAt(cur, time, cur.t * pixAngle, gn);
                    if (dot(gn, curDir) > 0.0) { gn = -gn; m.n = -m.n; }
                    n = m.n; ng = gn; refl = m.refl; trans = m.trans;
                }
                else
                {
                    RockHit rk = rockGeometry(cur, curDir);
                    float fp = bounce == 0 ? cur.t * pixAngle * 1.2 : 0.05;
                    Surf s = rockMaterial(p, rk.n, rk.ng, rk.mat, fp, bounce == 0, rk.tint);
                    n = s.n; ng = rk.ng; refl = s.albedo; rough = s.rough; specF0 = s.spec;
                    if (rk.mat >= MAT_GRASS)
                    {
                        isLeaf = true;
                        n = dot(n, curDir) > 0.0 ? -n : n;
                        trans = refl * float3(1.15, 1.10, 0.55) * 0.85;
                    }
                }
                if (bounce == 0)
                {
                    albedo = isPaper ? 1.0 : max(refl, 0.02);
                    nrm = n;
                }

                // sunlight
                float3 sun = 0.0;
                float cs = dot(n, l);
                if (isPaper)
                {
                    float side = dot(ng, l);
                    float3 vis = sunVisibility(p + ng * (side > 0.0 ? 0.0015 : -0.0015), l, time);
                    if (side > 0.0)
                    {
                        sun = refl * saturate(cs) / PI * f.sunColor * vis;
                        float3 hv = normalize(l - curDir);
                        float spec = pow(saturate(dot(n, hv)), 22.0) * 0.045;
                        sun += spec * f.sunColor * vis * saturate(cs * 3.0);
                    }
                    else
                    {
                        // translucency: light comes through the sheet, strongest looking into the sun
                        float fwd = pow(saturate(dot(curDir, l)), 7.0);
                        sun = trans * (saturate(-cs) * 0.85 + 0.12) / PI * f.sunColor * vis * (1.0 + 2.1 * fwd);
                    }
                }
                else if (isLeaf)
                {
                    float side = dot(ng, l);
                    float3 vis = sunVisibility(p + ng * (side > 0.0 ? 0.0012 : -0.0012), l, time);
                    float fwd = pow(saturate(dot(curDir, l)), 5.0);
                    sun = (side > 0.0 ? refl * abs(cs) : trans * (abs(cs) * 0.8 + 0.2) * (1.0 + 1.05 * fwd)) / PI * f.sunColor * vis;
                }
                else if (cs > 0.0 && dot(ng, l) > -0.05)
                {
                    float3 vis = sunVisibility(p + ng * (0.0015 + cur.t * 0.0004), l, time);
                    sun = refl * cs / PI * f.sunColor * vis;
                    if (specF0 > 0.0)
                    {
                        float3 hv = normalize(l - curDir);
                        float a2 = sq(max(rough, 0.08));
                        float nh = saturate(dot(n, hv));
                        float D = a2 / (PI * sq(nh * nh * (a2 - 1.0) + 1.0));
                        sun += min(D * specF0 * 0.25 * f.sunColor * vis * cs, 12.0);
                    }
                }
                if (bounce == 0 && isPaper)
                {
                    // hold the sunlit side under clipping so folds and creases survive
                    sun /= 1.0 + 0.085 * luminance(sun);
                    // a reflector card for the hero: it only works while the paper is out of the sun
                    float card = f.paperFill * (1.0 - 0.85 * saturate(luminance(sun) / 3.0));
                    sun += refl * float3(1.10, 0.98, 0.87) * card * (0.16 + 1.05 * sq(saturate(dot(n, normalize(float3(0.45, 0.78, -0.42))) * 0.75 + 0.25)));
                }
                if (bounce == 0) direct += sun;
                else indirect += thr * sun;

                // wet reflections
                if (bounce == 0 && specF0 > 0.0)
                {
                    float F = specF0 + (1.0 - specF0) * pow(1.0 - saturate(dot(n, -curDir)), 5.0) * saturate(specF0 * 28.0);
                    float3 rr = reflect(curDir, normalize(n + (float3(rng.next(), rng.next(), rng.next()) - 0.5) * rough * 0.5));
                    if (dot(rr, ng) > 0.0)
                        direct += F * shadeSimple(p + ng * 0.002, rr, time, rng);
                }
                if (bounce == 3) break;

                // next bounce
                float3 nd;
                float3 org;
                float3 weight;
                if (isPaper)
                {
                    float pr = 0.65;
                    if (rng.next() < pr) { nd = cosineDir(ng, rng); weight = refl / pr; org = p + ng * 0.0015; }
                    else { nd = cosineDir(-ng, rng); weight = trans / (1.0 - pr); org = p - ng * 0.0015; }
                }
                else
                {
                    nd = cosineDir(n, rng);
                    if (dot(nd, ng) < 0.02) nd = normalize(nd + ng * (0.04 - dot(nd, ng)));
                    weight = refl;
                    org = p + ng * (0.0015 + cur.t * 0.0004);
                }
                // the first bounce is demodulated by albedo for the denoiser
                if (bounce == 0) thr = isPaper ? weight : weight / albedo;
                else thr *= weight;

                Hit nh = traceScene(org, nd, 600.0, time, true);
                if (nh.type == 0)
                {
                    indirect += thr * skyRadiance(nd);
                    break;
                }
                if (nh.type == 3)
                {
                    // light bouncing off the river
                    float3 wp = org + nd * nh.t;
                    float3 rr = reflect(nd, float3(0, 1, 0));
                    float F = 0.021 + 0.979 * pow(1.0 - saturate(rr.y), 5.0);
                    Hit h3 = traceScene(wp + float3(0, 0.003, 0), rr, 300.0, time, false);
                    float3 refc = h3.type == 0 ? skyRadiance(rr) : float3(0.05, 0.025, 0.015);
                    float3 lit = float3(0.07, 0.060, 0.032) * f.sunColor * saturate(f.sunDir.y) * sunVisibility(wp + float3(0, 0.004, 0), l, time) / PI;
                    indirect += thr * (refc * F + lit);
                    break;
                }
                p = org + nd * nh.t;
                curDir = nd;
                cur = nh;
                if (bounce == 2)
                {
                    // last vertex: one sun sample plus a flat estimate of the rest
                    if (cur.type == 1)
                    {
                        RockHit rk = rockGeometry(cur, curDir);
                        float3 a = strataColor(strataCoord(p), 0.4);
                        float3 l2 = sampleSun(rng);
                        float c2 = saturate(dot(rk.n, l2));
                        float3 v2 = c2 > 0.0 ? sunVisibility(p + rk.ng * 0.01, l2, time) : float3(0, 0, 0);
                        indirect += thr * a * (c2 / PI * f.sunColor * v2 + f.fillLight * f.sunColor * 0.016);
                    }
                    break;
                }
            }
            if (h.type == 2)
                indirect = lerp(indirect, luminance(indirect) * float3(1.04, 1.0, 0.95), 0.55) * 0.85;
            // aerial perspective for far surfaces
            float haze = 1.0 - exp(-max(h.t - 45.0, 0.0) * f.fogDensity * 0.42);
            direct = aerial(direct, rd, h.t);
            indirect *= 1.0 - haze * 0.92;
        }

        // dusty air between the lens and the first surface
        float3 air; float T;
        inScatter(ro, rd, depth, time, frac(rot.y + float(si) * 0.6180339887), rng, air, T);
        direct = direct * T + air;
        indirect *= T;

        // clamp fireflies
        float li = luminance(indirect * albedo);
        if (li > 14.0) indirect *= 14.0 / li;

        if (!all(isfinite(direct))) direct = 0.0;
        if (!all(isfinite(indirect))) indirect = 0.0;
        sumD += direct;
        sumI += indirect;
        sumA += albedo;
        sumND += float4(nrm, min(depth, 2000.0));
    }
    if (f.sampleStart == 0)
    {
        accDirect[pix] = float4(sumD, 0);
        accIndirect[pix] = float4(sumI, 0);
        accAlbedo[pix] = float4(sumA, 0);
        accNormalDepth[pix] = sumND;
    }
    else
    {
        accDirect[pix] += float4(sumD, 0);
        accIndirect[pix] += float4(sumI, 0);
        accAlbedo[pix] += float4(sumA, 0);
        accNormalDepth[pix] += sumND;
    }
}
