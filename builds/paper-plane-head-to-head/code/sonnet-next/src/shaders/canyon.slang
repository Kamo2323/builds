// The canyon as math. centerX and halfWidth are mirrored in src/world.py.
#pragma once
#include "common.slang"

static const float RIM_Y = 23.50;
static const float HEAD_Z = 0.75; // the drop at the head of the slot

float centerX(float z)
{
    float slot = 1.5 * sin(z * 0.145) * smoothstep(4.0, 12.0, z) * (1.0 - smoothstep(54.0, 74.0, z));
    float river = 7.0 * sin(max(z - 70.0, 0.0) * 0.022) * smoothstep(70.0, 90.0, z);
    return slot + river;
}

float halfWidth(float z)
{
    float w = lerp(4.6, 2.35, smoothstep(1.0, 13.0, z));
    w += 0.45 * sin(z * 0.33 + 1.0) * smoothstep(8.0, 16.0, z) * (1.0 - smoothstep(46.0, 56.0, z));
    float rw = 20.0 + 4.0 * sin(z * 0.037 + 2.0);
    w = lerp(w, rw, smoothstep(55.0, 76.0, z));
    w = lerp(w, 40.0, smoothstep(190.0, 300.0, z));
    w = lerp(w, 8.0, 1.0 - smoothstep(-14.0, 0.0, z));
    return w;
}

float slotness(float z) { return 1.0 - smoothstep(53.0, 70.0, z); }

float wallTop(float z, float side)
{
    float n = fbm(float3(z * 0.07, side * 4.0, 0.5), 3);
    float slotH = 25.5 + 2.2 * n;
    float riverH = 28.0 + 14.0 * fbm(float3(z * 0.022, side * 9.0, 2.5), 3);
    float h = lerp(slotH, riverH, smoothstep(56.0, 82.0, z));
    float rimH = (side < 0.0 ? 20.3 : 21.4) + 1.1 * n;
    h = lerp(h, rimH, 1.0 - smoothstep(9.0, 22.0, z));
    h = lerp(h, 23.7, 1.0 - smoothstep(-9.0, -3.0, z));
    // lower wall on the sunny side of the river lets the light reach the water
    if (side > 0.0) h *= 1.0 - 0.24 * smoothstep(62.0, 76.0, z) * (1.0 - smoothstep(125.0, 150.0, z));
    return h;
}

// Strata coordinate: height plus a gentle warp and tilt, shared by shape and colour.
float strataCoord(float3 p)
{
    float warp = fbm(float3(p.z * 0.085, p.y * 0.11, p.x * 0.085), 3);
    return p.y + 0.85 * warp + 0.022 * p.z + 0.05 * p.x;
}

float wallOffset(float z, float y, float side)
{
    float s = slotness(z);
    float cx = centerX(z) + side * halfWidth(z);
    float3 p = float3(cx, y, z);
    float sc = strataCoord(p);
    float3 q = float3(z, y, side * 13.7);

    float warp = fbm(float3(z * 0.09, y * 0.12, side * 3.1), 3);
    // flowing, water-carved curves of a slot canyon
    float swirl = 0.42 * sin(y * 0.85 + z * 0.31 + warp * 6.0 + side * 1.7)
                + 0.17 * sin(y * 2.1 - z * 0.55 + warp * 9.0 + side);
    swirl *= s;
    float lean = s * 1.5 * pow(saturate(y / 27.0), 2.0) + (1.0 - s) * 0.12 * max(y, 0.0);

    // hard layers stick out, soft layers recess
    float h1 = vnoise1(sc * 0.85) - 0.5;
    float h2 = vnoise1(sc * 2.7 + 17.0) - 0.5;
    float h3 = vnoise1(sc * 7.9 + 5.0) - 0.5;
    float hard = smoothstep(-0.2, 0.2, h1) - 0.5 + (smoothstep(-0.22, 0.22, h2) - 0.5) * 0.42 + h3 * 0.16;
    float ledge = -hard * lerp(1.55, 0.36, s);

    float rv = 1.0 - s;
    float big = 0.0, flute = 0.0, terr = 0.0;
    if (rv > 0.001)
    {
        big = fbm(float3(z * 0.06, y * 0.028, side * 11.0), 4) * 9.0;
        float fl = abs(snoise(float3(z * 0.42 + warp * 2.2, y * 0.045, side * 5.0)));
        flute = pow(1.0 - fl, 5.0) * 2.0;
        float fl2 = abs(snoise(float3(z * 1.35 + warp * 3.0, y * 0.12, side * 8.0)));
        flute += pow(1.0 - fl2, 6.0) * 0.55;
        terr = smoothstep(11.0, 11.9, sc) * 3.2 + smoothstep(23.0, 24.4, sc) * 4.5 + smoothstep(4.2, 4.7, sc) * 1.1;
    }

    float med = fbm(q * float3(0.55, 0.8, 1.0), 3) * lerp(0.9, 0.24, s);
    float fine = fbm(q * float3(1.9, 3.4, 1.0), 4) * lerp(0.2, 0.075, s);
    // thin horizontal laminations cut into the face
    float lam = abs(frac(sc * 4.3 + 0.35 * snoise(q * 0.9)) - 0.5) * 2.0;
    float groove = pow(lam, 6.0) * 0.045 * smoothstep(0.35, 0.8, vnoise1(sc * 1.9));

    return halfWidth(z) + swirl + lean + ledge + (big + flute + terr) * rv + med + fine + groove;
}

// Position on a side wall. v in [0, 0.8] climbs the wall, v in (0.8, 1] runs out over the plateau.
float3 wallPos(float z, float v, float side)
{
    float H = wallTop(z, side);
    if (v <= 0.8)
    {
        float y = lerp(-3.0, H, v / 0.8);
        float off = wallOffset(z, y, side);
        // round the top edge back
        float lip = smoothstep(H - 1.2, H, y);
        off += lip * lip * 0.9;
        return float3(centerX(z) + side * off, y - lip * lip * 0.25, z);
    }
    float t = (v - 0.8) / 0.2;
    float e = t * t * 150.0 + t * 3.0;
    float off = wallOffset(z, H, side) + 0.9 + e;
    float x = centerX(z) + side * off;
    float3 q = float3(x, 0.0, z);
    float fall = smoothstep(0.5, 22.0, e) * lerp(0.8, 5.0, 1.0 - smoothstep(0.0, 40.0, z));
    float rough = fbm(q * 0.16, 4) * 2.2 * smoothstep(0.0, 6.0, e) + fbm(q * 0.9, 3) * 0.3;
    float mt = fbm(q * 0.021 + float3(7.0, 0.0, 3.0), 4);
    float mesa = (smoothstep(0.12, 0.16, mt) * 8.0 + smoothstep(0.30, 0.335, mt) * 9.0 + smoothstep(0.48, 0.505, mt) * 6.0) * smoothstep(12.0, 34.0, e);
    // keep the land around the launch ledge low so the sunrise and the far buttes show
    mesa *= max(smoothstep(70.0, 130.0, z), smoothstep(110.0, 150.0, e) * 0.7);
    fall += smoothstep(4.0, 45.0, e) * 7.0 * (1.0 - smoothstep(25.0, 70.0, z));
    // stepped benches
    float y = H - 0.25 - fall + rough + mesa;
    float bench = floor(y * 0.9) / 0.9;
    y = lerp(y, bench, 0.55 * smoothstep(1.0, 6.0, e));
    return float3(x, y, z);
}

float floorHeight(float x, float z)
{
    float cx = centerX(z);
    float d = abs(x - cx) / halfWidth(z);
    float s = slotness(z);
    float n = fbm(float3(x * 0.42, 1.3, z * 0.42), 4);
    float river = -0.52 + n * 0.42 + 1.55 * smoothstep(0.70, 1.02, d);
    float slot = -0.02 + n * 0.30 + 0.55 * smoothstep(0.4, 1.0, d);
    // a shallow rippled sandbar under the skim line, so the shadow reads on the bed
    float bar = exp(-sq((x - cx) / 2.6)) * smoothstep(62.0, 73.0, z) * (1.0 - smoothstep(99.0, 108.0, z));
    float ripple = sin((z + 0.45 * x + 0.8 * snoise(float3(x * 0.8, 0.0, z * 0.8))) * 21.0) * 0.008;
    // first a clear shallow run (shadow on the sand), then a deep green pool (mirror reflection)
    float pool = smoothstep(80.5, 85.5, z) * (1.0 - smoothstep(97.0, 102.0, z));
    river = lerp(river, lerp(-0.235 + n * 0.10 + ripple, -0.95 + n * 0.16, pool), bar);
    float bed = lerp(river, slot, s) + 0.018 * fbm(float3(x * 3.2, 0.0, z * 3.2), 3);
    float rim = RIM_Y + 0.22 * fbm(float3(x * 0.8, 5.0, z * 0.8), 4) + 0.04 * fbm(float3(x * 4.5, 1.0, z * 4.5), 3);
    float step = fbm(float3(x * 0.35, 8.0, z * 0.35), 3);
    rim += smoothstep(0.05, 0.12, step) * 0.35;
    rim -= smoothstep(1.2, 3.0, abs(x)) * 0.35;
    return z < HEAD_Z ? rim : bed;
}

// The headwall below the first ledge.
float3 headPos(float u, float v)
{
    float x = u * 10.0;
    float y = lerp(-3.0, RIM_Y + 0.05, v);
    float3 p = float3(x, y, HEAD_Z);
    float sc = strataCoord(p);
    float hard = smoothstep(-0.2, 0.2, vnoise1(sc * 0.85) - 0.5) - 0.5 + (vnoise1(sc * 2.7 + 17.0) - 0.5) * 0.5;
    float lower = saturate(1.0 - y / RIM_Y);
    float z = HEAD_Z + lower * lower * 2.4 + (hard * 0.55 + fbm(float3(x * 0.9, y * 1.4, 3.0), 4) * 0.28) * smoothstep(RIM_Y + 0.05, RIM_Y - 0.7, y);
    z -= 0.45 * exp(-sq((y - (RIM_Y - 0.9)) / 0.5));
    return float3(x, y, z);
}
