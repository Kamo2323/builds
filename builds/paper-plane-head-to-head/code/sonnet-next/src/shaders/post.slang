// Denoise, composite, bloom, lens effects, AgX tonemap, grade, grain, downscale.
#include "common.slang"

struct Post
{
    uint width;
    uint height;
    uint outWidth;
    uint outHeight;
    float spp;
    uint step;
    float exposure;
    float bloom;
    float2 sunPx;     // sun position in 0..1 screen space
    float sunOnScreen;
    float flare;
    uint frame;
    float saturation;
    float contrast;
    float warmth;
    uint srcOffset;
    uint srcW;
    uint srcH;
    uint dstOffset;
    uint dstW;
    uint dstH;
    float fade;
    float vignette;
};
uniform Post p;

StructuredBuffer<float4> accDirect;
StructuredBuffer<float4> accIndirect;
StructuredBuffer<float4> accNormalDepth;
StructuredBuffer<float4> accAlbedo;
StructuredBuffer<uint> splat;
RWStructuredBuffer<float4> src;
RWStructuredBuffer<float4> dst;
RWStructuredBuffer<float4> hdr;
RWStructuredBuffer<float4> pyramid;
RWStructuredBuffer<uint> outImage;

[shader("compute")]
[numthreads(8, 8, 1)]
void prepare(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.width || id.y >= p.height) return;
    uint i = id.y * p.width + id.x;
    dst[i] = float4(accIndirect[i].rgb / p.spp, 1.0);
}

// Edge-aware a-trous filter over the indirect light only, guided by normal and depth.
[shader("compute")]
[numthreads(8, 8, 1)]
void atrous(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.width || id.y >= p.height) return;
    uint i = id.y * p.width + id.x;
    float4 nd = accNormalDepth[i] / p.spp;
    float3 n = normalize(nd.xyz + 1e-5);
    float depth = nd.w;
    float3 c = src[i].rgb;
    if (depth > 1500.0) { dst[i] = float4(c, 1); return; }

    // local mean for a noise-tolerant luminance weight
    float lc = 0.0;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
        {
            int2 q = clamp(int2(id.xy) + int2(x, y) * int(p.step), int2(0, 0), int2(p.width - 1, p.height - 1));
            lc += luminance(src[q.y * p.width + q.x].rgb);
        }
    lc /= 9.0;

    static const float k[3] = { 0.375, 0.25, 0.0625 };
    float3 sum = 0.0;
    float wsum = 0.0;
    float sigmaL = (p.step <= 2 ? 1.5 : 0.8) * lc + 0.02;
    for (int y = -2; y <= 2; y++)
        for (int x = -2; x <= 2; x++)
        {
            int2 q = int2(id.xy) + int2(x, y) * int(p.step);
            if (q.x < 0 || q.y < 0 || q.x >= p.width || q.y >= p.height) continue;
            uint j = q.y * p.width + q.x;
            float4 ndq = accNormalDepth[j] / p.spp;
            float3 nq = normalize(ndq.xyz + 1e-5);
            float3 cq = src[j].rgb;
            float w = k[abs(x)] * k[abs(y)];
            w *= pow(saturate(dot(n, nq)), 24.0);
            w *= exp(-abs(depth - ndq.w) / (depth * 0.012 * (1.0 + 0.4 * length(float2(x, y)) * p.step) + 0.002));
            w *= exp(-abs(luminance(cq) - lc) / sigmaL);
            sum += cq * w;
            wsum += w;
        }
    dst[i] = float4(wsum > 1e-5 ? sum / wsum : c, 1.0);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void composite(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.width || id.y >= p.height) return;
    uint i = id.y * p.width + id.x;
    float3 c = accDirect[i].rgb / p.spp + src[i].rgb * (accAlbedo[i].rgb / p.spp);
    c += float3(splat[i * 3], splat[i * 3 + 1], splat[i * 3 + 2]) / 4096.0;
    if (!all(isfinite(c))) c = 0.0;
    hdr[i] = float4(max(c, 0.0), 1.0);
}

float3 fetchHdr(int2 q)
{
    q = clamp(q, int2(0, 0), int2(p.width - 1, p.height - 1));
    return hdr[q.y * p.width + q.x].rgb;
}

float3 fetchLevel(uint offset, uint w, uint h, float2 uv)
{
    float2 x = uv * float2(w, h) - 0.5;
    int2 i = int2(floor(x));
    float2 fr = x - floor(x);
    int2 a = clamp(i, int2(0, 0), int2(w - 1, h - 1));
    int2 b = clamp(i + 1, int2(0, 0), int2(w - 1, h - 1));
    float3 c00 = pyramid[offset + a.y * w + a.x].rgb;
    float3 c10 = pyramid[offset + a.y * w + b.x].rgb;
    float3 c01 = pyramid[offset + b.y * w + a.x].rgb;
    float3 c11 = pyramid[offset + b.y * w + b.x].rgb;
    return lerp(lerp(c00, c10, fr.x), lerp(c01, c11, fr.x), fr.y);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void bloomFirst(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.dstW || id.y >= p.dstH) return;
    float3 s = 0.0;
    float ws = 0.0;
    int2 base = int2(id.xy) * 2;
    for (int y = -1; y <= 2; y++)
        for (int x = -1; x <= 2; x++)
        {
            float3 c = fetchHdr(base + int2(x, y));
            c = min(c, 140.0);
            float w = (x == 0 || x == 1 ? 3.0 : 1.0) * (y == 0 || y == 1 ? 3.0 : 1.0);
            w /= 1.0 + luminance(c) * 0.04;
            s += c * w;
            ws += w;
        }
    pyramid[p.dstOffset + id.y * p.dstW + id.x] = float4(s / ws, 1);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void bloomDown(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.dstW || id.y >= p.dstH) return;
    float2 uv = (float2(id.xy) + 0.5) / float2(p.dstW, p.dstH);
    float2 t = 1.0 / float2(p.srcW, p.srcH);
    float3 s = fetchLevel(p.srcOffset, p.srcW, p.srcH, uv) * 0.25;
    s += (fetchLevel(p.srcOffset, p.srcW, p.srcH, uv + float2(t.x, t.y)) + fetchLevel(p.srcOffset, p.srcW, p.srcH, uv + float2(-t.x, t.y))
        + fetchLevel(p.srcOffset, p.srcW, p.srcH, uv + float2(t.x, -t.y)) + fetchLevel(p.srcOffset, p.srcW, p.srcH, uv + float2(-t.x, -t.y))) * 0.1875;
    pyramid[p.dstOffset + id.y * p.dstW + id.x] = float4(s, 1);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void bloomUp(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.dstW || id.y >= p.dstH) return;
    float2 uv = (float2(id.xy) + 0.5) / float2(p.dstW, p.dstH);
    float2 t = 1.0 / float2(p.srcW, p.srcH);
    float3 s = 0.0;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
        {
            float w = (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0) / 16.0;
            s += fetchLevel(p.srcOffset, p.srcW, p.srcH, uv + float2(x, y) * t) * w;
        }
    uint j = p.dstOffset + id.y * p.dstW + id.x;
    pyramid[j] = float4(pyramid[j].rgb + s * 0.82, 1);
}

float3 sampleHdr(float2 uv)
{
    float2 x = uv * float2(p.width, p.height) - 0.5;
    int2 i = int2(floor(x));
    float2 fr = x - floor(x);
    return lerp(lerp(fetchHdr(i), fetchHdr(i + int2(1, 0)), fr.x),
                lerp(fetchHdr(i + int2(0, 1)), fetchHdr(i + int2(1, 1)), fr.x), fr.y);
}

// AgX (Troy Sobotka), polynomial fit by Benjamin Wrensch.
float3 agx(float3 v)
{
    float3x3 inset = float3x3(0.842479062253094, 0.0423282422610123, 0.0423756549057051,
                              0.0784335999999992, 0.878468636469772, 0.0784336,
                              0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    float3x3 outset = float3x3(1.19687900512017, -0.0528968517574562, -0.0529716355144438,
                               -0.0980208811401368, 1.15190312639708, -0.0980434501171241,
                               -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    v = mul(v, inset);
    v = clamp(log2(max(v, 1e-10)), -12.47393, 4.026069);
    v = (v + 12.47393) / 16.5;
    float3 x2 = v * v;
    float3 x4 = x2 * x2;
    v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
    // punchy look, applied inside AgX space
    float l = luminance(v);
    v = pow(max(v, 0.0), p.contrast);
    float l2 = pow(max(l, 0.0), p.contrast);
    v = l2 + (v - l2) * p.saturation;
    v = mul(v, outset);
    return saturate(v);
}

float sunVisible()
{
    if (p.sunOnScreen < 0.5) return 0.0;
    float seen = 0.0;
    for (int i = 0; i < 24; i++)
    {
        float a = i * 2.39996;
        float r = sqrt((i + 0.5) / 24.0) * 0.012;
        float2 uv = clamp(p.sunPx + float2(cos(a), sin(a) * 0.89) * r, 0.002, 0.998);
        int2 q = int2(uv * float2(p.width, p.height));
        if (accNormalDepth[q.y * p.width + q.x].w / p.spp > 1500.0) seen += 1.0;
    }
    float2 outside = max(max(-p.sunPx, p.sunPx - 1.0), 0.0);
    return seen / 24.0 * saturate(1.0 - max(outside.x, outside.y) / 0.15);
}

float3 lensFlare(float2 uv, float vis)
{
    if (vis <= 0.001) return 0.0;
    float2 asp = float2(float(p.outWidth) / float(p.outHeight), 1.0);
    float2 d = (uv - p.sunPx) * asp;
    float r = length(d);
    float ang = atan2(d.y, d.x);
    float3 c = 0.0;
    // veiling glare
    c += float3(1.0, 0.66, 0.38) * (0.045 * exp(-r * 4.5) + 0.20 * exp(-r * 28.0));
    // diffraction spikes from a six-blade iris
    float spikes = pow(abs(cos(ang * 3.0 + 0.35)), 260.0) * exp(-r * 7.5) * 0.45;
    spikes += pow(abs(cos(ang * 7.0 + 1.9)), 90.0) * exp(-r * 13.0) * 0.13;
    c += float3(1.0, 0.82, 0.6) * spikes;
    // ghosts mirrored through the centre of the lens
    float2 axis = (float2(0.5, 0.5) - p.sunPx) * asp;
    float2 q = (uv - p.sunPx) * asp;
    static const float4 ghosts[6] = {
        float4(0.55, 0.030, 0.018, 0.0), float4(0.85, 0.055, 0.010, 1.0), float4(1.35, 0.016, 0.035, 2.0),
        float4(1.62, 0.085, 0.008, 3.0), float4(1.95, 0.040, 0.014, 4.0), float4(2.40, 0.13, 0.005, 5.0) };
    for (int i = 0; i < 6; i++)
    {
        float2 g = q - axis * ghosts[i].x;
        float hex = max(abs(g.x) * 0.866 + abs(g.y) * 0.5, abs(g.y));
        float shape = smoothstep(ghosts[i].y, ghosts[i].y * 0.82, hex) * (0.6 + 0.4 * smoothstep(0.4, 1.0, hex / ghosts[i].y));
        float3 tint = 0.5 + 0.5 * cos(float3(0.0, 2.1, 4.2) + ghosts[i].w * 1.3 + 0.7);
        c += tint * shape * ghosts[i].z;
    }
    return c * vis * p.flare;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void finish(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= p.outWidth || id.y >= p.outHeight) return;
    float vis = sunVisible();
    float2 outUv = (float2(id.xy) + 0.5) / float2(p.outWidth, p.outHeight);
    float2 centred = outUv - 0.5;
    float r2 = dot(centred * float2(0.889, 1.0), centred * float2(0.889, 1.0));
    float ca = 0.0028 * r2;
    uint bw = (p.width + 1) / 2, bh = (p.height + 1) / 2;
    float3 bloom = fetchLevel(0, bw, bh, outUv) / 4.3;
    float3 flare = lensFlare(outUv, vis);

    // 4 x 4 tap downscale of the supersampled frame with a slightly sharp kernel,
    // tonemapping each tap first so bright edges stay anti-aliased
    float scale = float(p.width) / float(p.outWidth);
    static const float wk[4] = { -0.065, 0.565, 0.565, -0.065 };
    float3 acc = 0.0;
    for (int j = 0; j < 4; j++)
        for (int i = 0; i < 4; i++)
        {
            float2 off = (float2(i, j) - 1.5) * 0.5 * scale / float2(p.width, p.height);
            float2 uv = outUv + off;
            float3 c;
            c.r = sampleHdr(0.5 + (uv - 0.5) * (1.0 + ca)).r;
            c.g = sampleHdr(uv).g;
            c.b = sampleHdr(0.5 + (uv - 0.5) * (1.0 - ca)).b;
            c = lerp(c, bloom, p.bloom) + flare / max(p.exposure, 0.05);
            c *= p.exposure;
            c *= lerp(float3(1, 1, 1), float3(1.045, 0.995, 0.935), p.warmth);
            acc += agx(c) * wk[i] * wk[j];
        }
    float3 c = saturate(acc);

    // grade: cool the shadows, warm the highlights
    float l = luminance(c);
    c += float3(-0.020, 0.000, 0.028) * (1.0 - smoothstep(0.0, 0.45, l)) * p.warmth;
    c += float3(0.018, 0.005, -0.016) * smoothstep(0.45, 0.95, l) * p.warmth;
    // gentle S curve
    c = lerp(c, c * c * (3.0 - 2.0 * c), 0.16);
    c *= 1.0 - p.vignette * smoothstep(0.08, 0.52, r2);

    // film grain, a new deterministic pattern every frame
    uint h = hashU(id.x + hashU(id.y + hashU(p.frame * 7919u + 3u)));
    uint h2 = hashU(h ^ 0x5bd1e995u);
    float g = (float(h & 0xFFFF) + float(h >> 16) + float(h2 & 0xFFFF) + float(h2 >> 16)) / 65536.0 - 2.0;
    // soften to a two pixel clump
    uint h3 = hashU(id.x / 2 + hashU(id.y / 2 + hashU(p.frame * 104729u + 11u)));
    float g2 = float(h3 & 0xFFFF) / 65536.0 - 0.5;
    float amp = 0.011 * (1.0 - 0.65 * smoothstep(0.5, 1.0, l)) * (0.45 + 0.55 * smoothstep(0.0, 0.2, l));
    c += (g * 0.9 + g2 * 1.1) * amp;
    float dither = (float((h2 >> 8) & 0xFF) / 255.0 - 0.5) / 255.0;
    c = saturate(c * p.fade + dither);
    uint3 u = uint3(c * 255.0 + 0.5);
    outImage[id.y * p.outWidth + id.x] = u.r | (u.g << 8) | (u.b << 16) | (255u << 24);
}
