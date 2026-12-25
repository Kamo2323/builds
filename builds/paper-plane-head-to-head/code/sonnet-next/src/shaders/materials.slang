// Procedural materials: sandstone strata, sand, wet rock, folded paper.
#pragma once
#include "common.slang"
#include "canyon.slang"

static const uint MAT_WALL = 0;
static const uint MAT_FLOOR = 1;
static const uint MAT_BOULDER = 2;
static const uint MAT_SLAB = 3;
static const uint MAT_BUTTE = 4;
static const uint MAT_PEBBLE = 5;
static const uint MAT_GRASS = 6;
static const uint MAT_LEAF = 7;

struct Surf
{
    float3 albedo;
    float3 n;
    float rough;
    float spec; // dielectric reflectance at normal incidence
};

// Fade a noise octave once its features get smaller than the pixel.
float fade(float freq, float footprint) { return saturate(1.6 - footprint * freq * 2.2); }

float3 strataColor(float sc, float fp)
{
    float a = vnoise1(sc * 0.47 + 3.0);
    float b = vnoise1(sc * 1.35 + 13.0);
    float c = vnoise1(sc * 3.9 + 31.0);
    float3 red = float3(0.44, 0.125, 0.048);
    float3 orange = float3(0.66, 0.255, 0.075);
    float3 salmon = float3(0.62, 0.30, 0.155);
    float3 maroon = float3(0.215, 0.062, 0.040);
    float3 cream = float3(0.70, 0.50, 0.30);
    float3 col = lerp(red, orange, smoothstep(0.34, 0.62, a));
    col = lerp(col, salmon, smoothstep(0.56, 0.70, b) * 0.9);
    col = lerp(col, maroon, smoothstep(0.38, 0.22, b));
    col = lerp(col, cream, smoothstep(0.76, 0.86, vnoise1(sc * 0.83 + 71.0)) * 0.85);
    col = lerp(col, maroon * 0.8, smoothstep(0.80, 0.90, c) * fade(4.0, fp) * 0.75);
    col = lerp(col, cream, smoothstep(0.17, 0.06, c) * fade(4.0, fp) * 0.45);
    float thin = vnoise1(sc * 6.3 + 99.0);
    col = lerp(col, float3(0.78, 0.58, 0.40), smoothstep(0.80, 0.86, thin) * smoothstep(0.35, 0.65, vnoise1(sc * 0.6 + 5.0)) * fade(8.0, fp) * 0.75);
    col = lerp(col, float3(0.17, 0.045, 0.045), smoothstep(0.17, 0.10, thin) * fade(8.0, fp) * 0.65);
    col *= 1.0 + (vnoise1(sc * 15.0 + 7.0) - 0.5) * 0.46 * fade(15.0, fp);
    col *= 1.0 + (vnoise1(sc * 52.0 + 2.0) - 0.5) * 0.22 * fade(52.0, fp);
    return col;
}

// Small-scale relief in metres, used only for shading normals.
float rockBump(float3 p, float sc, float fp, float amount)
{
    float h = 0.0;
    h += (vnoise(p * 2.3) - 0.5) * 0.055 * fade(2.3, fp);
    h += (vnoise(p * 7.1 + 3.0) - 0.5) * 0.022 * fade(7.1, fp);
    h += (vnoise(p * 21.0 + 7.0) - 0.5) * 0.0085 * fade(21.0, fp);
    h += (vnoise(p * 67.0 + 1.0) - 0.5) * 0.0030 * fade(67.0, fp);
    h += (vnoise(p * 210.0 + 5.0) - 0.5) * 0.0011 * fade(210.0, fp);
    h += (vnoise(p * 640.0) - 0.5) * 0.00045 * fade(640.0, fp);
    // layered ridges that follow the strata
    float s1 = sc * 9.0 + snoise(p * 1.6) * 0.8;
    h += smoothstep(0.36, 0.64, vnoise1(s1)) * 0.027 * fade(9.0, fp);
    float s2 = sc * 41.0 + snoise(p * 5.0) * 0.9;
    h += smoothstep(0.3, 0.7, vnoise1(s2)) * 0.0045 * fade(41.0, fp);
    // thin cracks
    float cr = abs(snoise(p * float3(1.9, 0.7, 1.9) + snoise(p * 4.0) * 0.35));
    h -= (1.0 - smoothstep(0.0, 0.07, cr)) * 0.014 * fade(12.0, fp);
    return h * amount;
}

float sandBump(float3 p, float fp)
{
    float rip = sin((p.z * 0.8 + p.x * 0.35 + snoise(p * 0.9) * 0.9) * 55.0);
    float h = rip * 0.0025 * fade(10.0, fp) * smoothstep(0.35, 0.65, vnoise(p * 0.7));
    h += (vnoise(p * 45.0) - 0.5) * 0.006 * fade(45.0, fp);
    h += (vnoise(p * 330.0) - 0.5) * 0.0016 * fade(330.0, fp);
    h += (vnoise(p * 8.0) - 0.5) * 0.012 * fade(8.0, fp);
    return h;
}

Surf rockMaterial(float3 p, float3 n, float3 ng, uint mat, float footprint, bool detail, float tint)
{
    Surf s;
    if (mat >= MAT_GRASS)
    {
        float v = vnoise(p * (mat == MAT_GRASS ? 23.0 : 5.0));
        float v2 = vnoise(p * 140.0 + 7.0);
        float3 c = mat == MAT_GRASS
            ? lerp(float3(0.56, 0.40, 0.17), float3(0.27, 0.27, 0.085), saturate((v - 0.5) * 1.6 + tint - 0.25))
            : lerp(float3(0.095, 0.135, 0.045), float3(0.30, 0.29, 0.11), saturate((v - 0.45) * 2.0 + tint * 0.8 - 0.25));
        s.albedo = c * (0.75 + 0.5 * v2);
        s.n = n;
        s.rough = 0.8;
        s.spec = 0.0;
        return s;
    }
    float fp = max(footprint, 0.0004);
    float sc = strataCoord(p);
    if (mat == MAT_BOULDER || mat == MAT_PEBBLE)
        sc = p.y * (mat == MAT_PEBBLE ? 6.0 : 1.6) + tint * 40.0 + snoise(p * 1.1) * 0.5;
    if (mat == MAT_SLAB) sc = p.y * 5.0 + 2.3 + snoise(p * 3.0) * 0.25 + tint * 9.0;
    if (mat == MAT_BUTTE) sc = p.y * 0.33 + tint * 5.0;
    float3 col = strataColor(sc, mat == MAT_SLAB ? fp * 5.0 : (mat == MAT_BUTTE ? fp * 0.33 : fp));
    if (mat == MAT_SLAB)
    {
        // a bedding-plane top is one layer: mottled, not contour lines
        float top = smoothstep(0.55, 0.85, ng.y);
        float m1 = vnoise(p * 4.3 + tint * 20.0) * 0.65 + vnoise(p * 13.0) * 0.35;
        float m2 = vnoise(p * 8.0 + 41.0) * 0.6 + vnoise(p * 31.0) * 0.4;
        float3 bed = lerp(float3(0.46, 0.165, 0.068), float3(0.64, 0.30, 0.125), smoothstep(0.30, 0.70, m1));
        bed = lerp(bed, float3(0.68, 0.43, 0.25), smoothstep(0.66, 0.76, m2) * 0.7);
        bed = lerp(bed, float3(0.24, 0.085, 0.055), smoothstep(0.34, 0.24, m2) * 0.7);
        float veins = 1.0 - smoothstep(0.0, 0.022, abs(snoise(p * 9.0 + snoise(p * 23.0) * 0.4)));
        bed = lerp(bed, float3(0.20, 0.07, 0.045), veins * 0.55 * smoothstep(0.35, 0.65, vnoise(p * 3.0 + 2.0)));
        col = lerp(col, bed, top);
    }

    float steep = 1.0 - smoothstep(0.35, 0.75, abs(n.y));
    // desert varnish: dark streaks running down the faces
    if (mat == MAT_WALL || mat == MAT_BUTTE)
    {
        float streak = vnoise(float3(p.x * 1.15, p.y * 0.07, p.z * 1.15)) * 0.65 + vnoise(float3(p.x * 3.7, p.y * 0.22, p.z * 3.7)) * 0.35;
        float region = smoothstep(0.42, 0.62, vnoise(p * 0.11 + 4.0));
        float varnish = smoothstep(0.56, 0.78, streak) * steep * region;
        col = lerp(col, float3(0.085, 0.036, 0.026), varnish * 0.82);
        float pale = smoothstep(0.66, 0.86, vnoise(float3(p.x * 0.8, p.y * 0.11, p.z * 0.8) + 21.0)) * steep;
        col = lerp(col, float3(0.72, 0.46, 0.28), pale * 0.35);
    }
    // grain and lichen-free speckle
    col *= 1.0 + (vnoise(p * 95.0) - 0.5) * 0.28 * fade(95.0, fp) + (vnoise(p * 420.0 + 9.0) - 0.5) * 0.30 * fade(420.0, fp);
    col *= 0.90 + 0.22 * vnoise(p * 3.7 + 17.0);
    if (mat == MAT_WALL)
    {
        // pale mineral patches and purple-brown stains break up the red
        float patchA = vnoise(float3(p.x * 0.55, p.y * 0.9, p.z * 0.55) + 31.0) * 0.65 + vnoise(p * 2.4 + 5.0) * 0.35;
        col = lerp(col, float3(0.74, 0.52, 0.34), smoothstep(0.66, 0.74, patchA) * 0.55);
        col = lerp(col, float3(0.22, 0.085, 0.085), smoothstep(0.36, 0.27, patchA) * 0.50);
    }
    if (mat == MAT_PEBBLE) col = lerp(col, float3(0.52, 0.29, 0.155), 0.55);
    float speck = smoothstep(0.80, 0.87, vnoise(p * 160.0 + 40.0)) * fade(160.0, fp);
    col = lerp(col, float3(0.10, 0.05, 0.04), speck * 0.55);

    // wind-blown sand settles on flat parts
    float flatness = smoothstep(0.80, 0.97, n.y);
    float sandAmt = flatness * smoothstep(0.40, 0.62, vnoise(p * 1.3 + 8.0) * 0.7 + vnoise(p * 6.0) * 0.3);
    if (mat == MAT_FLOOR) sandAmt = smoothstep(0.55, 0.9, n.y);
    if (mat == MAT_SLAB) sandAmt *= 0.55;
    float3 sandCol = float3(0.60, 0.285, 0.115) * (0.9 + 0.2 * vnoise(p * 2.1));
    sandCol *= 1.0 + (vnoise(p * 230.0) - 0.5) * 0.55 * fade(230.0, fp) + (vnoise(p * 760.0) - 0.5) * 0.5 * fade(760.0, fp);
    float glint = smoothstep(0.86, 0.93, vnoise(p * 520.0 + 3.0)) * fade(520.0, fp);
    sandCol = lerp(sandCol, float3(0.85, 0.66, 0.48), glint * 0.6);
    if (mat == MAT_FLOOR)
    {
        // banks are never uniform: damp patches, drift lines and scattered small stones
        sandCol *= 1.0 + (vnoise(p * 2.7 + 17.0) - 0.5) * 0.30 + (vnoise(p * 11.0) - 0.5) * 0.30 * fade(11.0, fp);
        float drift = snoise(float3(p.x * 2.2, p.y * 6.0, p.z * 9.0) + snoise(p * 1.7) * 1.4);
        sandCol *= 1.0 + drift * 0.11 * fade(9.0, fp);
        float stones = smoothstep(0.74, 0.80, vnoise(p * 19.0 + 5.0)) * fade(19.0, fp);
        sandCol = lerp(sandCol, float3(0.36, 0.16, 0.085), stones * 0.65);
    }
    col = lerp(col, sandCol, sandAmt * 0.9);

    s.n = n;
    if (detail)
    {
        float amount = mat == MAT_SLAB ? 0.42 : (mat == MAT_PEBBLE ? 0.25 : (mat == MAT_BUTTE ? 3.0 : 1.0));
        float e = max(fp * 0.7, 0.0005);
        float3 t, b;
        basisFrom(n, t, b);
        float3 p1 = p + t * e, p2 = p + b * e;
        float h0, h1, h2;
        float sck = mat == MAT_SLAB ? 5.0 : 1.0;
        float scBase = mat == MAT_SLAB ? sc * 0.2 : sc;
        h0 = lerp(rockBump(p, scBase, fp, amount), sandBump(p, fp), sandAmt);
        h1 = lerp(rockBump(p1, scBase + (p1.y - p.y), fp, amount), sandBump(p1, fp), sandAmt);
        h2 = lerp(rockBump(p2, scBase + (p2.y - p.y), fp, amount), sandBump(p2, fp), sandAmt);
        float3 grad = t * ((h1 - h0) / e) + b * ((h2 - h0) / e);
        s.n = normalize(n - grad);
        // cavities hold dirt and read darker
        col *= saturate(0.93 + h0 * (6.0 / max(amount, 0.2)) * (1.0 - sandAmt));
    }

    s.rough = 0.8;
    s.spec = 0.0;
    // wet band at the waterline
    if (p.y < 0.45 && p.z > HEAD_Z)
    {
        float edge = 0.055 + 0.07 * vnoise(p * float3(3.0, 1.0, 3.0)) + 0.025 * vnoise(p * 17.0);
        float wet = 1.0 - smoothstep(edge * 0.55, edge * 1.25, p.y);
        if (wet > 0.0)
        {
            col = lerp(col, col * col * 0.9 + col * 0.12, wet * 0.85);
            s.rough = lerp(0.8, 0.16, wet);
            s.spec = wet * 0.035;
            s.n = normalize(lerp(s.n, n, wet * 0.6));
        }
    }
    s.albedo = saturate(col);
    return s;
}

// ---- paper ---------------------------------------------------------------

struct Paper
{
    float3 refl;
    float3 trans;
    float3 n;
};

float creaseLine(float d, float width) { return exp(-sq(d / width)); }

// rest = (x across, z along) in metres on the unfolded model, panel: 0 wing, 1 keel.
Paper paperMaterial(float3 rest, float panel, float3 n, float3 across, float fp)
{
    Paper m;
    float x = abs(rest.x);
    float z = rest.z;
    float s = saturate((0.150 - z) / 0.290); // 0 at the nose, 1 at the tail
    float span = max(0.098 * s, 0.001);
    float w = saturate(x / span);
    float fiber = vnoise(float3(rest.x * 1500.0, rest.y * 1500.0, rest.z * 420.0)) * 0.55
                + vnoise(float3(rest.x * 420.0 + 5.0, rest.y * 420.0, rest.z * 1500.0)) * 0.45;
    float mottled = vnoise(rest * 140.0) * 0.6 + vnoise(rest * 47.0 + 3.0) * 0.4;

    float layers = 1.0;
    float lineA = 0.0, tilt = 0.0;
    float aa = max(fp, 0.00035);
    if (panel < 0.5)
    {
        // two folded-in flaps give extra layers toward the middle
        float e1 = 0.64 - 0.03 * s;
        float e2 = 0.18 + 0.22 * s;
        layers += 1.0 - smoothstep(e1 - 0.006 / max(span * 12.0, 0.1), e1, w);
        layers += (1.0 - smoothstep(e2 - 0.006 / max(span * 12.0, 0.1), e2, w)) * 0.9;
        if (s < 0.30 + 0.25 * w) layers += 0.8;
        float d1 = (w - e1) * span;
        float d2 = (w - e2) * span;
        float d3 = (z - (0.150 - 0.290 * (0.30 + 0.25 * w)));
        float d4 = (w - 0.86) * span;
        lineA = creaseLine(d1, aa * 1.6) + creaseLine(d2, aa * 1.6) * 0.85 + creaseLine(d3, aa * 1.5) * 0.45 + creaseLine(d4, aa * 2.2) * 0.9 + creaseLine(x - 0.0045, aa * 2.0);
        tilt = sign(d1) * creaseLine(d1, 0.0016) * 0.20 + sign(d2) * creaseLine(d2, 0.0016) * 0.14
             - sign(d4) * creaseLine(d4, 0.0022) * 0.10 + sign(d3) * creaseLine(d3, 0.002) * 0.08;
        // an old crumpled fold across the sheet
        float d5 = (z - (-0.045 + x * 0.35 + 0.002 * snoise(rest * 90.0)));
        lineA += creaseLine(d5, aa * 1.4) * 0.35;
        tilt += sign(d5) * creaseLine(d5, 0.003) * 0.09;
    }
    else
    {
        layers = 3.2 - saturate(-rest.y / 0.034) * 0.6;
        float d = rest.y + 0.019 * s;
        lineA = creaseLine(d, aa * 2.0) * 0.8;
        tilt = sign(d) * creaseLine(d, 0.0018) * 0.12;
        if (rest.y < -0.019 * s) layers += 0.8;
    }

    float3 white = float3(0.80, 0.785, 0.745);
    float3 col = white * (0.965 + 0.055 * fiber) * (0.975 + 0.04 * mottled);
    col *= 1.0 - saturate(lineA) * 0.13;
    m.refl = col;

    float formation = vnoise(rest * 260.0 + 4.0) * 0.55 + vnoise(rest * 610.0) * 0.45;
    float t = 0.58 * pow(0.56, layers - 1.0) * (0.78 + 0.46 * formation);
    t *= 0.80 + 0.30 * fiber * 0.6 + 0.28 * mottled;
    t *= 1.0 + saturate(lineA) * 0.55; // creases thin the sheet and glow
    float3 warm = lerp(float3(1.0, 0.86, 0.66), float3(1.0, 0.70, 0.40), saturate((layers - 1.0) / 2.5));
    m.trans = saturate(warm * t);

    // paper cockle and fine tooth
    float e = 0.0006;
    float3 b = normalize(cross(n, across));
    float k0 = vnoise(rest * 120.0) * 0.00022 + vnoise(rest * 900.0) * 0.000035;
    float kx = vnoise((rest + float3(e, 0.0, 0.0)) * 120.0) * 0.00022 + vnoise((rest + float3(e, 0.0, 0.0)) * 900.0) * 0.000035;
    float kz = vnoise((rest + float3(0.0, 0.0, e)) * 120.0) * 0.00022 + vnoise((rest + float3(0.0, 0.0, e)) * 900.0) * 0.000035;
    float3 nn = n - across * ((kx - k0) / e) - b * ((kz - k0) / e);
    nn += across * tilt * (rest.x < 0.0 ? -1.0 : 1.0);
    m.n = normalize(nn);
    return m;
}
