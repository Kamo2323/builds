// Physically based sunrise sky: Rayleigh + Mie single scattering, an ozone term,
// a multiple-scattering fill, and two procedural cloud layers. Baked to a lat/long table.
#include "common.slang"

static const int SKY_W = 2048;
static const int SKY_H = 1024;

struct SkyParams
{
    float3 sunDir;
    float intensity;
    float cloudAmount;
    float cloudTime;
    float turbidity;
    float pad;
};
uniform SkyParams sp;
RWStructuredBuffer<float4> skyOut;

static const float Re = 6360e3;
static const float Ra = 6440e3;
static const float3 betaR = float3(5.8e-6, 13.5e-6, 33.1e-6);
static const float3 betaO = float3(0.65e-6, 1.88e-6, 0.085e-6);

float2 raySphere(float3 o, float3 d, float r)
{
    float b = dot(o, d);
    float c = dot(o, o) - r * r;
    float h = b * b - c;
    if (h < 0.0) return float2(1e9, -1e9);
    h = sqrt(h);
    return float2(-b - h, -b + h);
}

float3 densities(float h)
{
    return float3(exp(-h / 8000.0), exp(-h / 1200.0), max(0.0, 1.0 - abs(h - 25000.0) / 15000.0));
}

float3 transmittanceToSun(float3 p, float3 s, float betaM)
{
    float t = raySphere(p, s, Ra).y;
    float ds = t / 12.0;
    float3 od = 0.0;
    for (int i = 0; i < 12; i++)
    {
        float3 q = p + s * (ds * (i + 0.5));
        float h = length(q) - Re;
        if (h < -2000.0) return 0.0;
        od += densities(max(h, 0.0)) * ds;
    }
    return exp(-(betaR * od.x + betaM * 1.1 * od.y + betaO * od.z));
}

float3 atmosphere(float3 rd, float3 s)
{
    float betaM = 9e-6 * sp.turbidity;
    float3 o = float3(0.0, Re + 600.0, 0.0);
    float tMax = raySphere(o, rd, Ra).y;
    float3 sumR = 0.0, sumM = 0.0, od = 0.0, ms = 0.0;
    float prev = 0.0;
    const int N = 40;
    for (int i = 0; i < N; i++)
    {
        float f = (i + 1.0) / N;
        float t = tMax * f * f;
        float ds = t - prev;
        float3 p = o + rd * (prev + ds * 0.5);
        prev = t;
        float h = max(length(p) - Re, 0.0);
        float3 d = densities(h) * ds;
        od += d * 0.5;
        float3 view = exp(-(betaR * od.x + betaM * 1.1 * od.y + betaO * od.z));
        od += d * 0.5;
        float3 sunT = transmittanceToSun(p, s, betaM);
        sumR += view * sunT * d.x;
        sumM += view * sunT * d.y;
        ms += view * (betaR * d.x + betaM * d.y);
    }
    float mu = dot(rd, s);
    float pr = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
    float g = 0.78;
    float pm = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * mu, 1.5));
    float3 col = sumR * betaR * pr + sumM * betaM * pm;
    col += ms * float3(0.014, 0.018, 0.027);
    return col;
}

float cloudNoise(float3 p)
{
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 6; i++)
    {
        s += a * vnoise(p);
        p = float3(p.x * 1.7 + p.z * 1.2, p.y * 2.1 + 3.1, p.z * 1.7 - p.x * 1.2);
        a *= 0.52;
    }
    return s;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void buildSky(uint3 id : SV_DispatchThreadID)
{
    float u = (id.x + 0.5) / SKY_W;
    float v = (id.y + 0.5) / SKY_H;
    float phi = (u - 0.5) * 2.0 * PI;
    float theta = v * PI;
    float3 rd = float3(sin(theta) * sin(phi), cos(theta), sin(theta) * cos(phi));
    float3 s = sp.sunDir;
    float3 look = rd;
    look.y = max(look.y, 0.004);
    look = normalize(look);
    // colour the dome as if the sun were just up, so every shot keeps a sunrise sky
    float3 low = normalize(float3(s.x, min(s.y, 0.13), s.z));
    float3 col = atmosphere(look, low) * sp.intensity;
    float mu = saturate(dot(look, s));
    float3 sunT = transmittanceToSun(float3(0.0, Re + 600.0, 0.0), low, 9e-6 * sp.turbidity);
    float3 sunTint = sunT / max(max(sunT.r, sunT.g), max(sunT.b, 1e-4));

    // warm horizon band of a dusty desert morning
    float horizon = exp(-max(rd.y, 0.0) * 9.0);
    float muFlat = saturate(dot(look, low));
    col *= lerp(float3(1.0, 1.0, 1.0), float3(0.55, 0.76, 1.08), smoothstep(0.08, 0.60, rd.y));
    col += float3(1.0, 0.46, 0.20) * horizon * (0.10 + 0.85 * pow(muFlat, 4.0)) * sp.intensity * 0.030;
    // aureole
    col += float3(1.0, 0.66, 0.38) * (pow(mu, 900.0) * 6.0 + pow(mu, 110.0) * 0.55 + pow(mu, 14.0) * 0.07) * sp.intensity * 0.06;

    if (rd.y > 0.0)
    {
        // high cirrus streaks
        float2 uv = rd.xz / (rd.y + 0.10);
        float3 q = float3(uv.x * 0.55 + uv.y * 0.18, 0.0, uv.y * 1.9 - uv.x * 0.5) + float3(3.0, 0.0, 1.0 + sp.cloudTime * 0.004);
        float warp = cloudNoise(q * 0.7 + float3(5.0, 1.0, 2.0));
        float c = cloudNoise(q * float3(0.9, 1.0, 1.5) + warp * 2.4);
        float cover = smoothstep(0.49, 0.78, c) * smoothstep(0.015, 0.15, rd.y);
        // altocumulus patches low down
        float3 q2 = float3(uv.x * 1.6, 4.0, uv.y * 2.6) + warp;
        float c2 = cloudNoise(q2) * smoothstep(0.35, 0.65, cloudNoise(q2 * 0.28 + 9.0));
        float cover2 = smoothstep(0.36, 0.50, c2) * smoothstep(0.03, 0.12, rd.y) * (1.0 - smoothstep(0.35, 0.7, rd.y));
        float edge = cloudNoise(q * float3(0.9, 1.0, 1.5) + warp * 2.4 + float3(s.x, 0.0, s.z) * 0.25);
        float lit = saturate(0.7 + (c - edge) * 5.0);
        float3 base = col * 0.65 + float3(0.10, 0.11, 0.15) * sp.intensity * 0.03;
        float3 glow = float3(1.0, 0.47, 0.27) * sp.intensity * (0.028 + 0.13 * pow(mu, 6.0) + 0.30 * pow(mu, 60.0));
        float3 cc = base + glow * lit;
        col = lerp(col, cc, cover * 0.85 * sp.cloudAmount);
        float3 cc2 = base * 0.9 + glow * (0.45 + 0.8 * pow(mu, 10.0));
        col = lerp(col, cc2, cover2 * 0.8 * sp.cloudAmount);
    }
    else
    {
        // below the horizon: dim red ground bounce
        float3 ground = float3(0.16, 0.075, 0.040) * sp.intensity * 0.03;
        col = lerp(col, ground, smoothstep(0.0, -0.06, rd.y));
    }
    skyOut[id.y * SKY_W + id.x] = float4(col, 1.0);
}
