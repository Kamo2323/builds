// Builds every rock mesh on the GPU: walls, floor, headwall, rocks, boulders, buttes.
#include "common.slang"
#include "canyon.slang"

struct GeoParams
{
    uint type;
    uint nu;
    uint nv;
    uint vertOffset;
    uint idxOffset;
    float seed;
    float side;
    uint wrapU;
    float4 p0;
    float4 p1;
};
uniform GeoParams gp;
StructuredBuffer<float> uVals;
StructuredBuffer<float> vVals;
RWStructuredBuffer<float> positions;
RWStructuredBuffer<float> normals;
RWStructuredBuffer<uint> indices;
StructuredBuffer<float> inVerts;
StructuredBuffer<float> inNormals;
StructuredBuffer<uint> inIndices;
StructuredBuffer<float2> probeIn;
RWStructuredBuffer<float> probeOut;

float spow(float x, float e) { return sign(x) * pow(abs(x), e); }

// A flat-topped sandstone slab. p0 = centre, p1 = radii.
float3 slabPos(float lon, float lat)
{
    float cl = cos(lat), sl = sin(lat), co = cos(lon), so = sin(lon);
    float3 r = gp.p1.xyz;
    float3 q = float3(spow(cl, 0.55) * spow(co, 0.75), spow(sl, 0.28), spow(cl, 0.55) * spow(so, 0.75));
    float3 p = q * r;
    float3 w = p + gp.p0.xyz;
    float3 s = float3(gp.seed * 7.0, 0.0, gp.seed * 3.0);
    float top = smoothstep(0.55, 0.9, q.y);
    // irregular outline and layered sides
    float outline = 1.0 + 0.17 * fbm(float3(co * 1.7, so * 1.7, gp.seed), 3) + 0.05 * fbm(float3(co * 6.0, so * 6.0, gp.seed + 4.0), 3);
    p.xz *= outline;
    float sc = (w.y + 0.02 * fbm(w * 3.0, 2)) * 15.0;
    float layer = smoothstep(-0.2, 0.2, vnoise1(sc + gp.seed) - 0.5) - 0.5;
    float side = 1.0 - top;
    float3 radial = normalize(float3(co, 0.0, so));
    p += radial * (layer * 0.045 + fbm(w * 7.0 + s, 4) * 0.035) * side * smoothstep(-1.0, -0.6, q.y);
    p.y += fbm(w * 5.0 + s, 4) * 0.045 * side;
    // top surface: nearly flat with shallow scoops, steps and grain
    float h = fbm(w * float3(3.1, 1.0, 3.1) + s, 4) * 0.006 + fbm(w * 17.0 + s, 3) * 0.0016;
    float plate = smoothstep(0.02, 0.06, fbm(w * 2.2 + s + float3(3.0, 0.0, 0.0), 3));
    h -= plate * 0.007;
    float crack = 1.0 - smoothstep(0.0, 0.011, abs(fbm(w * 3.4 + s + float3(11.0, 0.0, 5.0), 4)));
    h -= crack * 0.0042 * smoothstep(-0.15, 0.25, snoise(w * 2.1 + s));
    p.y += h * top;
    return gp.p0.xyz + p;
}

// A broken boulder: a sphere cut by random planes, then roughened.
float3 boulderPos(float lon, float lat)
{
    float3 d = float3(cos(lat) * cos(lon), sin(lat), cos(lat) * sin(lon));
    float r = 1.25;
    int seed = int(gp.seed);
    for (int k = 0; k < 14; k++)
    {
        float a = hash11(seed * 31 + k * 3) * 6.2831853;
        float yy = hash11(seed * 31 + k * 3 + 1) * 2.0 - 1.0;
        float rr = sqrt(max(0.0, 1.0 - yy * yy));
        float3 n = float3(rr * cos(a), yy, rr * sin(a));
        float h = 0.72 + 0.36 * hash11(seed * 31 + k * 3 + 2);
        float c = dot(d, n);
        if (c > 0.05) r = min(r, h / c);
    }
    float3 s = float3(gp.seed * 1.37, gp.seed * 2.11, gp.seed * 0.73);
    float3 p = d * r;
    float layer = smoothstep(-0.2, 0.2, vnoise1(p.y * 6.5 + gp.seed + 0.5 * snoise(p * 2.0 + s)) - 0.5) - 0.5;
    float pits = pow(1.0 - abs(snoise(d * 4.3 + s + float3(2.0, 5.0, 1.0))), 6.0);
    r *= 1.0 + 0.14 * fbm(d * 1.7 + s, 4) + 0.055 * fbm(d * 6.0 + s, 3) + 0.020 * fbm(d * 17.0 + s, 3) + layer * 0.085 - pits * 0.035;
    return d * r;
}

// A distant butte with stepped cliffs. Unit radius, unit height.
float3 buttePos(float ang, float v)
{
    float3 s = float3(gp.seed * 3.1, 0.0, gp.seed * 1.7);
    float3 d = float3(cos(ang), 0.0, sin(ang));
    float hh = min(v / 0.85, 1.0);
    float plan = 1.0 + 0.45 * fbm(d * 1.6 + s, 4) + 0.12 * fbm(d * 6.0 + s, 3);
    float wob = 0.03 * fbm(d * 3.0 + s, 2);
    float prof = 1.9 - 0.75 * smoothstep(0.0, 0.34, hh)
                 - 0.22 * smoothstep(0.34 + wob, 0.37 + wob, hh)
                 - 0.20 * smoothstep(0.66 - wob, 0.69 - wob, hh)
                 - 0.10 * smoothstep(0.88, 0.90, hh);
    float layer = smoothstep(-0.2, 0.2, vnoise1(hh * 23.0 + gp.seed) - 0.5) - 0.5;
    float groove = pow(1.0 - abs(snoise(d * 7.0 + s + float3(0.0, hh * 0.7, 0.0))), 5.0);
    float r = prof * plan + layer * 0.07 - groove * 0.16 * smoothstep(0.3, 0.45, hh);
    float y = hh;
    if (v > 0.85)
    {
        float t = (v - 0.85) / 0.15;
        r *= 1.0 - t;
        y = 1.0 + 0.02 * fbm(d * r * 3.0 + s, 3);
    }
    return float3(d.x * r, y, d.z * r);
}

float3 surfacePos(float u, float v)
{
    if (gp.type == 0) return wallPos(u, v, gp.side);
    if (gp.type == 1)
    {
        float x = centerX(v) + u * (halfWidth(v) + 7.0);
        return float3(x, floorHeight(x, v), v);
    }
    if (gp.type == 2) return headPos(u, v);
    if (gp.type == 3) return slabPos(u, v);
    if (gp.type == 4) return boulderPos(u, v);
    return buttePos(u, v);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void genVerts(uint3 id : SV_DispatchThreadID)
{
    uint n = id.x;
    if (n >= gp.nu * gp.nv) return;
    uint i = n % gp.nu;
    uint j = n / gp.nu;
    float3 p = surfacePos(uVals[i], vVals[j]);
    uint o = (gp.vertOffset + n) * 3;
    positions[o] = p.x;
    positions[o + 1] = p.y;
    positions[o + 2] = p.z;
}

float3 fetchP(uint i, uint j)
{
    uint o = (gp.vertOffset + j * gp.nu + i) * 3;
    return float3(positions[o], positions[o + 1], positions[o + 2]);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void genNormals(uint3 id : SV_DispatchThreadID)
{
    uint n = id.x;
    if (n >= gp.nu * gp.nv) return;
    uint i = n % gp.nu;
    uint j = n / gp.nu;
    uint i0 = i > 0 ? i - 1 : (gp.wrapU != 0 ? gp.nu - 2 : 0);
    uint i1 = i < gp.nu - 1 ? i + 1 : (gp.wrapU != 0 ? 1 : gp.nu - 1);
    uint j0 = j > 0 ? j - 1 : 0;
    uint j1 = j < gp.nv - 1 ? j + 1 : j;
    float3 du = fetchP(i1, j) - fetchP(i0, j);
    float3 dv = fetchP(i, j1) - fetchP(i, j0);
    float3 c = cross(du, dv);
    float len = length(c);
    float3 nn;
    if (len > 1e-12)
        nn = c / len;
    else
        nn = float3(0.0, j == 0 ? -1.0 : 1.0, 0.0);
    // closed shapes: make the normal point outward
    if (gp.type >= 3)
    {
        float3 centre = gp.type == 3 ? gp.p0.xyz : (gp.type == 5 ? float3(0.0, fetchP(i, j).y * 0.7, 0.0) : float3(0.0, 0.0, 0.0));
        if (len <= 1e-12)
            nn = float3(0.0, fetchP(i, j).y > centre.y ? 1.0 : -1.0, 0.0);
        else if (dot(nn, fetchP(i, j) - centre) < 0.0)
            nn = -nn;
    }
    uint o = (gp.vertOffset + n) * 3;
    normals[o] = nn.x;
    normals[o + 1] = nn.y;
    normals[o + 2] = nn.z;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void genIndices(uint3 id : SV_DispatchThreadID)
{
    uint n = id.x;
    uint qu = gp.nu - 1;
    if (n >= qu * (gp.nv - 1)) return;
    uint i = n % qu;
    uint j = n / qu;
    uint a = j * gp.nu + i;
    uint b = a + 1;
    uint c = a + gp.nu;
    uint d = c + 1;
    uint o = gp.idxOffset + n * 6;
    indices[o] = a; indices[o + 1] = b; indices[o + 2] = c;
    indices[o + 3] = b; indices[o + 4] = d; indices[o + 5] = c;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void probeFloor(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= gp.nu) return;
    float2 p = probeIn[id.x];
    probeOut[id.x] = floorHeight(p.x, p.y);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void copyVerts(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= gp.nu) return;
    uint o = (gp.vertOffset + id.x) * 3;
    for (uint k = 0; k < 3; k++)
    {
        positions[o + k] = inVerts[id.x * 3 + k];
        normals[o + k] = inNormals[id.x * 3 + k];
    }
}

[shader("compute")]
[numthreads(64, 1, 1)]
void copyIndices(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= gp.nv) return;
    indices[gp.idxOffset + id.x] = inIndices[id.x];
}
