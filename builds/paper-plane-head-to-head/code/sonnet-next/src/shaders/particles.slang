// Dust motes, blown sand and spray: lit by a shadow ray, drawn as depth-of-field
// discs stretched along their motion, depth tested against the path-traced frame.
#include "common.slang"

struct PFrame
{
    float3 camPos; float tanHalf;
    float3 camR; float aspect;
    float3 camU; float focus;
    float3 camF; float aperture;
    float3 sunDir; uint count;
    float3 sunColor; uint width;
    float3 ambient; uint height;
    float spp; float3 pad;
};
uniform PFrame f;

RaytracingAccelerationStructure sceneAS;
StructuredBuffer<float4> parts;   // 3 per particle: (p0, radius), (p1, gain), (tint, forward)
StructuredBuffer<float4> accNormalDepth;
RWStructuredBuffer<uint> splat;

bool project(float3 p, out float2 px, out float z)
{
    float3 r = p - f.camPos;
    z = dot(r, f.camF);
    px = 0.0;
    if (z < 0.08) return false;
    float x = dot(r, f.camR) / (z * f.tanHalf * f.aspect);
    float y = dot(r, f.camU) / (z * f.tanHalf);
    px = float2((x + 1.0) * 0.5 * f.width, (1.0 - y) * 0.5 * f.height);
    return true;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void main(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= f.count) return;
    float4 a = parts[id.x * 3];
    float4 b = parts[id.x * 3 + 1];
    float4 c = parts[id.x * 3 + 2];
    float2 q0, q1;
    float z0, z1;
    if (!project(a.xyz, q0, z0) || !project(b.xyz, q1, z1)) return;
    float z = 0.5 * (z0 + z1);
    float pxPerRad = 0.5 * f.height / f.tanHalf;
    float rp = a.w / z * pxPerRad;
    float coc = f.aperture * abs(z - f.focus) / (z * f.focus) * pxPerRad;
    float R = sqrt(rp * rp + coc * coc + 0.8);
    R = min(R, 34.0);
    float2 lo = min(q0, q1) - R - 1.0;
    float2 hi = max(q0, q1) + R + 1.0;
    if (hi.x < 0 || hi.y < 0 || lo.x > f.width || lo.y > f.height) return;
    // half shutter streaks read as motes, not rain
    float2 qm = 0.5 * (q0 + q1);
    q0 = qm + (q0 - qm) * 0.42;
    q1 = qm + (q1 - qm) * 0.42;
    float2 seg = q1 - q0;
    float len = length(seg);
    if (len > 160.0) return;
    float area = PI * R * R + 2.0 * R * len;
    float energy = min(PI * max(rp * rp, 0.04) / area, 1.0);

    float3 mid = 0.5 * (a.xyz + b.xyz);
    float3 view = normalize(mid - f.camPos);
    RayDesc ray;
    ray.Origin = mid; ray.Direction = f.sunDir; ray.TMin = 0.002; ray.TMax = 900.0;
    RayQuery<RAY_FLAG_FORCE_OPAQUE | RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH> rq;
    rq.TraceRayInline(sceneAS, RAY_FLAG_NONE, 0xFF, ray);
    while (rq.Proceed()) {}
    float vis = rq.CommittedStatus() == COMMITTED_TRIANGLE_HIT ? 0.0 : 1.0;
    float mu = saturate(dot(view, f.sunDir));
    float phase = 0.10 + 0.45 * pow(mu, 3.0) * c.w + 2.2 * pow(mu, 24.0) * c.w;
    float3 col = c.rgb * (f.sunColor * vis * phase + f.ambient) * b.w;
    col *= energy;
    if (luminance(col) < 0.0006) return;

    int2 i0 = max(int2(floor(lo)), int2(0, 0));
    int2 i1 = min(int2(ceil(hi)), int2(f.width - 1, f.height - 1));
    for (int y = i0.y; y <= i1.y; y++)
        for (int x = i0.x; x <= i1.x; x++)
        {
            float2 p = float2(x + 0.5, y + 0.5);
            float h = len > 0.001 ? saturate(dot(p - q0, seg) / (len * len)) : 0.0;
            float d = length(p - q0 - seg * h);
            if (d > R + 0.7) continue;
            uint pix = y * f.width + x;
            float depth = accNormalDepth[pix].w / f.spp;
            if (depth < z - 0.03) continue;
            // bokeh disc with a slightly brighter rim
            float rim = R > 4.0 ? 0.85 + 0.3 * smoothstep(0.5, 0.95, d / R) : 1.0;
            float w = saturate((R + 0.7 - d) / (0.7 + R * 0.18)) * rim;
            float3 v = col * w * 4096.0;
            InterlockedAdd(splat[pix * 3], uint(min(v.r, 2.0e6)));
            InterlockedAdd(splat[pix * 3 + 1], uint(min(v.g, 2.0e6)));
            InterlockedAdd(splat[pix * 3 + 2], uint(min(v.b, 2.0e6)));
        }
}
