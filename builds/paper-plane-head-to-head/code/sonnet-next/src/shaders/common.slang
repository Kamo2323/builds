// Shared math, hashing and noise. Everything in the film is built from these.
#pragma once

static const float PI = 3.14159265358979323846;

uint hashU(uint x)
{
    x ^= x >> 16; x *= 0x7feb352du;
    x ^= x >> 15; x *= 0x846ca68bu;
    x ^= x >> 16; return x;
}

float hash31(int3 p)
{
    uint h = hashU(uint(p.x) ^ hashU(uint(p.y) ^ hashU(uint(p.z) + 0x9e3779b9u)));
    return float(h >> 8) * (1.0 / 16777216.0);
}

float hash11(int p) { return float(hashU(uint(p) + 0x68bc21ebu) >> 8) * (1.0 / 16777216.0); }

// Value noise, 0..1
float vnoise(float3 p)
{
    float3 i = floor(p);
    float3 f = p - i;
    int3 q = int3(i);
    float3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float a = hash31(q),                b = hash31(q + int3(1, 0, 0));
    float c = hash31(q + int3(0, 1, 0)), d = hash31(q + int3(1, 1, 0));
    float e = hash31(q + int3(0, 0, 1)), g = hash31(q + int3(1, 0, 1));
    float h = hash31(q + int3(0, 1, 1)), k = hash31(q + int3(1, 1, 1));
    return lerp(lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y),
                lerp(lerp(e, g, u.x), lerp(h, k, u.x), u.y), u.z);
}

float snoise(float3 p) { return vnoise(p) * 2.0 - 1.0; }

// Fractal noise, roughly -1..1
float fbm(float3 p, int octaves)
{
    float s = 0.0, a = 0.55;
    for (int i = 0; i < octaves; i++)
    {
        s += a * snoise(p);
        p = float3(p.z * 1.3 + p.x * 1.55, p.y * 2.03 + 9.2, p.z * 1.55 - p.x * 1.3) + float3(1.7, 0.0, 3.1);
        a *= 0.5;
    }
    return s;
}

float vnoise1(float x)
{
    float i = floor(x);
    float f = x - i;
    float u = f * f * (3.0 - 2.0 * f);
    return lerp(hash11(int(i)), hash11(int(i) + 1), u);
}

float sq(float x) { return x * x; }

float luminance(float3 c) { return dot(c, float3(0.2126, 0.7152, 0.0722)); }

void basisFrom(float3 n, out float3 t, out float3 b)
{
    float s = n.z >= 0.0 ? 1.0 : -1.0;
    float a = -1.0 / (s + n.z);
    float c = n.x * n.y * a;
    t = float3(1.0 + s * n.x * n.x * a, s * c, -s * n.x);
    b = float3(c, s + n.y * n.y * a, -n.y);
}
