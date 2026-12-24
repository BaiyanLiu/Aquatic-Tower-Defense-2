# Aquatic Tower Defense - creates /Game/AquaticTowerDefense/M_ATD_Detail, the material of the higher-detail models, and
# M_ATD_Creature, the same surface for the creatures' solid parts, which also bends them (swimming bodies, curling arms, flapping wings).
# Run once from the editor (Python plugin): UnrealEditor-Cmd.exe <project>.uproject -run=pythonscript -script="<this file>"
# With a name after the file (-script="<this file> M_ATD_Creature") it makes only that one.
#
# Lit, opaque: BaseColor = Color * VertexColor * relief tone (Vivid of it also given off as light), plus Roughness, Metallic and Specular parameters, and a procedural
# surface relief (pores, chiselled stone, wood grain, shell ridges, brain-coral grooves) computed in the mesh's local space, so it
# moves with the animated parts. Patterns 6 and up also paint the colour (fish scales, chitin, mottling, shell plates, knobs,
# speckles, eel net, small scales, wood staves, mineral crust); tower bases low in the root pivot take BasePattern instead. The C++ side (TD::SharedDetailMaterial) sets one instance per colour and surface.

import sys

import unreal

PATH = '/Game/AquaticTowerDefense'
NAME = 'M_ATD_Detail'
CREATURE = 'M_ATD_Creature'
MEL = unreal.MaterialEditingLibrary

RELIEF_HLSL = r'''
#define ATD_H13(p) frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453)
#define ATD_H33(p) frac(sin(float3(dot(p, float3(127.1, 311.7, 74.7)), dot(p, float3(269.5, 183.3, 246.1)), dot(p, float3(113.5, 271.9, 124.6)))) * 43758.5453)
#define ATD_VNOISE(P_, R_) { float3 ni_ = floor(P_); float3 nf_ = frac(P_); nf_ = nf_ * nf_ * (3.0 - 2.0 * nf_); \
    R_ = lerp(lerp(lerp(ATD_H13(ni_), ATD_H13(ni_ + float3(1, 0, 0)), nf_.x), lerp(ATD_H13(ni_ + float3(0, 1, 0)), ATD_H13(ni_ + float3(1, 1, 0)), nf_.x), nf_.y), \
              lerp(lerp(ATD_H13(ni_ + float3(0, 0, 1)), ATD_H13(ni_ + float3(1, 0, 1)), nf_.x), lerp(ATD_H13(ni_ + float3(0, 1, 1)), ATD_H13(ni_ + float3(1, 1, 1)), nf_.x), nf_.y), nf_.z); }
#define ATD_FBM(P_, R_) { float3 fx_ = (P_); float fa_ = 0.5; R_ = 0.0; for (int fo_ = 0; fo_ < 3; fo_++) { float fv_; ATD_VNOISE(fx_, fv_); R_ += fa_ * fv_; fx_ = fx_ * 2.03 + float3(17.0, 5.0, 11.0); fa_ *= 0.5; } }
#define ATD_VOR(P_, R_) { float3 vi_ = floor(P_); float3 vf_ = frac(P_); float d1_ = 8.0; float d2_ = 8.0; float id_ = 0.0; \
    for (int vz_ = -1; vz_ <= 1; vz_++) for (int vy_ = -1; vy_ <= 1; vy_++) for (int vx_ = -1; vx_ <= 1; vx_++) { \
        float3 o_ = float3(vx_, vy_, vz_); float3 r_ = o_ + ATD_H33(vi_ + o_) * 0.85 - vf_; float d_ = dot(r_, r_); \
        if (d_ < d1_) { d2_ = d1_; d1_ = d_; id_ = ATD_H13(vi_ + o_); } else if (d_ < d2_) { d2_ = d_; } } \
    R_ = float3(sqrt(d1_), sqrt(d2_), id_); }

float3 n = normalize(N);
float3 dpx = ddx(P);
float3 dpy = ddy(P);

// tower bases (grey parts low in the root pivot) take the base pattern instead
float pat = Pattern;
float scl = BumpScale;
float3 vc = VC;
if (P.z < BaseZ && (abs(BasePattern - 14.0) < 0.5 || max(vc.r, max(vc.g, vc.b)) - min(vc.r, min(vc.g, vc.b)) < 0.25 * max(max(vc.r, vc.g), max(vc.b, 0.02))))
{
    pat = BasePattern;
    scl = 0.3;
}

float3 q = P * scl;
float fb = 0.0;
{
    float amp = 0.5;
    float3 x = q;
    for (int o = 0; o < 3; o++)
    {
        float3 i = floor(x);
        float3 f = frac(x);
        f = f * f * (3.0 - 2.0 * f);
        float3 k = float3(127.1, 311.7, 74.7);
        float n000 = frac(sin(dot(i, k)) * 43758.5453);
        float n100 = frac(sin(dot(i + float3(1, 0, 0), k)) * 43758.5453);
        float n010 = frac(sin(dot(i + float3(0, 1, 0), k)) * 43758.5453);
        float n110 = frac(sin(dot(i + float3(1, 1, 0), k)) * 43758.5453);
        float n001 = frac(sin(dot(i + float3(0, 0, 1), k)) * 43758.5453);
        float n101 = frac(sin(dot(i + float3(1, 0, 1), k)) * 43758.5453);
        float n011 = frac(sin(dot(i + float3(0, 1, 1), k)) * 43758.5453);
        float n111 = frac(sin(dot(i + float3(1, 1, 1), k)) * 43758.5453);
        float v = lerp(lerp(lerp(n000, n100, f.x), lerp(n010, n110, f.x), f.y), lerp(lerp(n001, n101, f.x), lerp(n011, n111, f.x), f.y), f.z);
        fb += amp * v;
        x = x * 2.03 + float3(17.0, 5.0, 11.0);
        amp *= 0.5;
    }
}
float footprint = max(length(dpx), length(dpy)) * scl;   // relief features per pixel
float fade = saturate(1.4 - footprint * 2.5);              // fade out sub-pixel relief (it aliases into grain)

float h = fb;
float3 c = vc;
if (pat > 1.5 && pat < 2.5)
{
    h = fb + 0.35 * (1.0 - abs(fb * 2.0 - 0.9));           // stone: lumps and chipped ridges
}
else if (pat > 2.5 && pat < 3.5)
{
    h = sin(length(P.xy) * scl * 6.0 + fb * 3.0) * 0.5 + 0.5 * fb;   // wood grain
}
else if (pat > 3.5 && pat < 4.5)
{
    h = sin(atan2(P.y, P.x) * 28.0) * 0.5 + fb * 0.3;      // shell ridges
}
else if (pat > 4.5 && pat < 5.5)
{
    h = pow(abs(sin(fb * 18.0)), 0.5);                      // brain-coral grooves
}
else if (pat > 5.5)
{
    // painted patterns: they change the colour as well as the relief. Every detail fades out by its own size on screen
    // (ATD_FADE(f) for a feature f times finer than the pattern scale), so nothing smaller than about three pixels is drawn:
    // smaller detail only shimmers into grain at game zoom
    #define ATD_FADE(f) saturate(2.0 - footprint * (f) * 6.0)
    float lum = dot(vc, float3(0.3, 0.59, 0.11));
    float big;
    ATD_FBM(P * 0.035, big);
    c *= lerp(0.86, 1.14, big);                                  // broad tonal variation
    c *= lerp(1.12, 1.0, smoothstep(-0.6, 0.8, n.z));            // lighter belly
    float amt = Paint;
    h = 0.5;
    if (pat < 6.5)
    {
        // shingled fish scales laid along the pivot's X axis, free edges toward the tail
        float fs = ATD_FADE(1.4);
        float u = -P.x * scl;
        float v = atan2(P.z, P.y) * length(P.yz) * scl * 0.75;
        float col = floor(u);
        float2 g2 = float2(u, v + 0.5 * fmod(abs(col), 2.0));
        float2 f2 = frac(g2);
        float d = length(float2(f2.x, f2.y - 0.5));
        float t = d > 1.0 ? length(f2 - float2(1.0, f2.y < 0.5 ? 0.0 : 1.0)) : d;
        t = saturate(t);
        float rim = smoothstep(0.80, 0.98, t);
        float fr = ATD_FADE(5.5);                                     // the thin dark rims go before the scales do
        h = lerp(0.5, (1.0 - t) * 0.25 + t * 0.75 - rim * 0.9 * fr, fs);
        c *= lerp(1.02, lerp(0.92, 1.12, t * (1.0 - rim)), fs);
        c *= lerp(1.0, 0.55, rim * amt * fr);
        c += float3(0.55, 0.8, 1.0) * 0.14 * smoothstep(0.55, 0.8, t) * (1.0 - rim) * amt * (0.4 + lum) * fs;   // silvery sheen
    }
    else if (pat < 7.5)
    {
        // chitin: warm two-tone shell, pale granules on the raised areas, dark pits
        float m; ATD_FBM(q * 0.45 + 3.0, m);
        c = lerp(c * float3(1.35, 0.95, 0.75), c * float3(0.8, 0.6, 0.55), smoothstep(0.35, 0.65, m) * amt);
        float f1 = ATD_FADE(1.4), f2 = ATD_FADE(2.3), f3 = ATD_FADE(0.7);
        float3 v; ATD_VOR(q * 1.4, v);
        float gr = 1.0 - smoothstep(0.0, 0.45, v.x);
        float m2; ATD_FBM(q * 0.8, m2);
        float3 v2; ATD_VOR(q * 2.3 + 11.0, v2);
        float gr2 = (1.0 - smoothstep(0.0, 0.35, v2.x)) * smoothstep(0.35, 0.75, m2);
        c = lerp(c, c * float3(1.35, 1.15, 0.95), gr2 * 0.6 * amt * f2);
        float3 s; ATD_VOR(q * 0.7 + 7.0, s);
        c = lerp(c, c * 0.35, (1.0 - smoothstep(0.06, 0.16, s.x)) * step(0.5, s.z) * amt * f3 * 0.8);
        h = 0.5 + (gr - 0.3) * 0.8 * f1 + gr2 * 0.6 * f2;
    }
    else if (pat < 8.5)
    {
        // chromatophore mottling, dark freckles and a faint iridescent shimmer
        float m; ATD_FBM(q * 0.6, m);
        float blot = smoothstep(0.45, 0.62, m);
        c = lerp(c * 1.12, c * 0.5 + float3(0.35, 0.12, 0.08) * 0.18, blot * 0.8 * min(amt, 1.2));
        float ff = ATD_FADE(2.0 / 0.2);
        float3 v; ATD_VOR(q * 2.0, v);
        float fr = 1.0 - smoothstep(0.08, 0.2, v.x);
        c = lerp(c, c * 0.35, fr * step(0.55, v.z) * 0.8 * amt * ff);
        float sh; ATD_FBM(q * 1.7 + 9.0, sh);
        c += float3(0.4, 0.7, 1.0) * 0.06 * smoothstep(0.7, 0.9, sh) * amt;
        h = 0.5 + (blot - 0.5) * 0.3 + fr * 0.4 * ff;
    }
    else if (pat < 9.5)
    {
        // shell plates (scutes) with dark seams and growth rings, small scales on the limbs
        float3 v; ATD_VOR(q * 0.35, v);
        float e = v.y - v.x;
        float fseam = ATD_FADE(0.35 / 0.12), frings = ATD_FADE(0.35 * 55.0 / 6.283), fsmall = ATD_FADE(2.2 / 0.15);
        float seam = 1.0 - smoothstep(0.0, 0.12, e);
        float rings = 0.5 + 0.5 * sin(e * 55.0);
        c *= lerp(1.0, 0.82, rings * 0.35 * amt * frings);
        c *= lerp(1.0, 0.5, seam * amt * lerp(0.4, 1.0, fseam));
        float m; ATD_FBM(q * 0.8, m);
        c = lerp(c, c * float3(1.15, 1.0, 0.75), smoothstep(0.4, 0.7, m) * 0.5 * amt);
        float3 s; ATD_VOR(q * 2.2, s);
        c *= lerp(1.0, 0.8, (1.0 - smoothstep(0.0, 0.15, s.y - s.x)) * 0.5 * amt * fsmall);
        h = 0.5 + (smoothstep(0.0, 0.3, e) - 0.5) * 0.8 * fseam + (rings - 0.5) * 0.1 * frings;
    }
    else if (pat < 10.5)
    {
        // tubercles: raised pale knobs
        float fk = ATD_FADE(1.2 / 0.22);
        float3 v; ATD_VOR(q * 1.2, v);
        float k = 1.0 - smoothstep(0.08, 0.3, v.x);
        c = lerp(c * lerp(0.95, 0.88, fk), lerp(c, float3(1.0, 0.93, 0.8), 0.35), lerp(0.12, k * amt, fk));
        h = 0.5 + (k - 0.2) * fk;
    }
    else if (pat < 11.5)
    {
        // smooth skin with dark speckles and pale flecks (no high-frequency pores: they read as grain)
        float fsp = ATD_FADE(1.6 / 0.12);
        float3 v; ATD_VOR(q * 1.6, v);
        float sp = (1.0 - smoothstep(0.05, 0.15, v.x)) * step(0.6, v.z);
        c = lerp(c, c * 0.5, sp * 0.7 * amt * fsp);
        c = lerp(c, c * 1.25, (1.0 - smoothstep(0.05, 0.12, v.x)) * step(v.z, 0.12) * 0.6 * amt * fsp);
        h = 0.5 - sp * 0.3 * fsp;
    }
    else if (pat < 12.5)
    {
        // fine reticulated net (eels)
        float fn = ATD_FADE(1.1 / 0.12);
        float3 v; ATD_VOR(q * 1.1, v);
        float e = v.y - v.x;
        float net = 1.0 - smoothstep(0.0, 0.1, e);
        c = lerp(c, c * 0.55, net * 0.7 * amt * fn);
        c *= lerp(1.0, lerp(0.94, 1.06, v.z), ATD_FADE(1.1));
        h = 0.5 + (smoothstep(0.0, 0.3, e) - 0.5) * 0.6 * fn;
    }
    else if (pat < 13.5)
    {
        // small scales with no body axis
        float fs = ATD_FADE(1.0 / 0.12);
        float3 v; ATD_VOR(q, v);
        float e = v.y - v.x;
        float rim = 1.0 - smoothstep(0.0, 0.12, e);
        c *= lerp(1.0, 0.6, rim * amt * fs);
        c *= lerp(1.0, lerp(0.95, 1.08, v.z), ATD_FADE(1.0));
        c += float3(0.5, 0.75, 1.0) * 0.08 * smoothstep(0.2, 0.45, e) * amt * fs;
        h = 0.5 + (smoothstep(0.0, 0.4, e) - rim * 0.5 - 0.4) * fs;
    }
    else if (pat < 14.5)
    {
        // wood staves: grain running up the barrel, a few dark knots
        float fg = ATD_FADE(2.5 * 30.0 / 6.283 * 0.25);
        float g; ATD_FBM(float3(q.x * 2.5, q.y * 2.5, q.z * 0.2), g);
        float streak = sin(g * 30.0) * 0.5 + 0.5;
        c *= lerp(0.78, 1.12, lerp(0.5, streak, fg));
        c = lerp(c, c * float3(1.1, 0.95, 0.8), 0.3);
        float3 kn; ATD_VOR(q * 0.6, kn);
        c *= lerp(1.0, 0.6, (1.0 - smoothstep(0.05, 0.15, kn.x)) * step(0.8, kn.z) * ATD_FADE(0.6 / 0.1));
        h = 0.5 + (streak - 0.5) * 0.5 * fg;
    }
    else
    {
        // mineral crust: mottled stone with dark cracks and cool patches
        float nn; ATD_FBM(q * 1.5, nn);
        float fc = ATD_FADE(0.8 / 0.08);
        float3 v; ATD_VOR(q * 0.8, v);
        float cr = 1.0 - smoothstep(0.0, 0.08, v.y - v.x);
        c *= lerp(0.75, 1.15, lerp(0.5, nn, ATD_FADE(3.0)));
        c *= lerp(1.0, 0.6, cr * amt * fc);
        float cool; ATD_FBM(q * 0.5 + 5.0, cool);
        c = lerp(c, c * float3(0.85, 1.05, 1.1), smoothstep(0.5, 0.7, cool) * 0.5);
        h = 0.5 + (nn - 0.5) * 0.7 * ATD_FADE(3.0) - cr * 0.5 * fc;
    }
    float l2 = dot(c, float3(0.3, 0.59, 0.11));
    c = max(float3(0, 0, 0), lerp(float3(l2, l2, l2), c, 1.15)) * 1.12;   // keeps the painted surface as bright and rich as before
}

float dhx = ddx(h);
float dhy = ddy(h);
float3 r1 = cross(dpy, n);
float3 r2 = cross(n, dpx);
float det = dot(dpx, r1);
float3 g = sign(det) * (dhx * r1 + dhy * r2);
float3 bumped = normalize(abs(det) * n - g * Bump * fade);
if (Bump * fade <= 0.0 || abs(det) < 1e-12)
{
    bumped = n;
}
float tone = 1.0 + Tone * fade * (h - 0.45) * 1.2;
Painted = c * tone;
return float4(bumped, tone);
'''


# M_ATD_Creature: bends a part along a curve. FTDBend in TDCrowd.h explains the numbers, and FTDBend::Follow does the same sums for the
# parts that ride along on it, so change both together. D0-D5 are the 18 numbers, three at a time.
BEND_HLSL = r'''
float mode = D0.x;
float3 q = P + float3(D0.yz, D1.x);
float start = D1.y, len = max(D1.z, 0.01), ramp = max(D2.x, 0.01), phase = D2.y, wave = D2.z;
float ampS = D3.x, ampU = D3.y, biasS = D3.z, biasU = D4.x, lagU = D4.y;
float ripAmp = D4.z, ripIn = D5.x, ripWave = D5.y, ripPhase = D5.z;
Angles = float4(0, 0, 0, 0);
Mode = mode;
float3 r = q;
if (ripAmp != 0.0)
{
    float w = max(ripIn * 0.6, 0.01);
    float e = saturate((abs(q.y) - ripIn) / w);
    float sn, cs;
    sincos(ripPhase + ripWave * q.x, sn, cs);
    r.z += ripAmp * e * e * sn;
    Angles.z = ripAmp * e * e * cs * ripWave;
    Angles.w = ripAmp * 2.0 * e * sn * sign(q.y) / w;
}
if (mode > 0.5)
{
    float2 e = float2(1, 0);
    float3 c;   // along, sideways, up
    if (mode < 1.5) c = r;
    else if (mode < 2.5) c = float3(-r.x, r.y, r.z);
    else if (mode < 3.5) c = float3(abs(r.y), r.x, r.z);
    else { float l = length(r.xy); e = l > 0.01 ? r.xy / l : e; c = float3(l, 0, r.z); phase += atan2(e.y, e.x); }
    float a = c.x - start;
    if (a > 0.0)
    {
        const int STEPS = 10;
        float3 at = float3(start, 0, 0);
        float2 th = 0;
        for (int i = 0; i <= STEPS; i++)
        {
            // the angles in the middle of each step, and at last those at the point itself
            float t = (i < STEPS ? (i + 0.5) / STEPS : 1.0) * a / len;
            float env = smoothstep(0.0, ramp, t) * (0.5 + 0.5 * t);
            th = env * float2(ampS * sin(phase - wave * t) + biasS, ampU * sin(phase + lagU - wave * t) + biasU);
            if (i < STEPS)
            {
                at += float3(cos(th.x) * cos(th.y), sin(th.x) * cos(th.y), sin(th.y)) * (a / STEPS);
            }
        }
        float2 sn, cs;
        sincos(th, sn, cs);
        c = at + float3(-sn.x, cs.x, 0) * c.y + float3(-cs.x * sn.y, -sn.x * sn.y, cs.y) * c.z;
        Angles.xy = th;
        if (mode < 1.5) r = c;
        else if (mode < 2.5) r = float3(-c.x, c.y, c.z);
        else if (mode < 3.5) r = float3(c.y, c.x * (r.y < 0.0 ? -1.0 : 1.0), c.z);
        else r = float3(e * c.x - float2(e.y, -e.x) * c.y, c.z);
    }
}
return r - q;
'''

# turns the surface normal along with the bend
BEND_NORMAL_HLSL = r'''
float3 n = Relief.xyz;
n = normalize(float3(n.xy - Angles.zw * n.z, n.z));
float2 sn, cs;
sincos(Angles.xy, sn, cs);
float2 e = float2(1, 0);
float3 c;
if (Mode < 0.5) return n;
if (Mode < 1.5) c = n;
else if (Mode < 2.5) c = float3(-n.x, n.y, n.z);
else if (Mode < 3.5) c = float3(n.y * Side, n.x, n.z);
else { e = normalize(P.xy + float2(0.0001, 0)); c = float3(dot(n.xy, e), dot(n.xy, float2(-e.y, e.x)), n.z); }
c = float3(cs.x * cs.y, sn.x * cs.y, sn.y) * c.x + float3(-sn.x, cs.x, 0) * c.y + float3(-cs.x * sn.y, -sn.x * sn.y, cs.y) * c.z;
if (Mode < 1.5) n = c;
else if (Mode < 2.5) n = float3(-c.x, c.y, c.z);
else if (Mode < 3.5) n = float3(c.y, c.x * Side, c.z);
else n = float3(e * c.x + float2(-e.y, e.x) * c.y, c.z);
return normalize(n);
'''


ELITE_HLSL = r'''
// turns every colour round the wheel by Turn (0..1) at the same saturation and brightness, seen as on screen (gamma 2.2)
float3 c = pow(saturate(C), 1.0 / 2.2);
float hi = max(c.r, max(c.g, c.b)), d = hi - min(c.r, min(c.g, c.b));
if (Turn <= 0.0 || d < 0.0001) return C;
float h = hi == c.r ? (c.g - c.b) / d : (hi == c.g ? 2.0 + (c.b - c.r) / d : 4.0 + (c.r - c.g) / d);
h = frac(h / 6.0 + Turn + 1.0);
float3 pure = saturate(abs(frac(h + float3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0);
return pow(hi - d + d * pure, 2.2);
'''


def expr(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def scalar(mat, name, default, y):
    e = expr(mat, unreal.MaterialExpressionScalarParameter, -900, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', default)
    return e


def link(a, a_out, b, b_in):
    if not MEL.connect_material_expressions(a, a_out, b, b_in):
        raise RuntimeError('could not connect %s.%s -> %s.%s' % (a.get_name(), a_out, b.get_name(), b_in))


def custom_node(mat, name, code, out_type, inputs, outputs, x, y):
    e = expr(mat, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property('description', name)
    e.set_editor_property('output_type', out_type)
    e.set_editor_property('code', code)
    extra = []
    for n, t in outputs:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', n)
        o.set_editor_property('output_type', t)
        extra.append(o)
    e.set_editor_property('additional_outputs', extra)
    pins = []
    for n, _ in inputs:
        i = unreal.CustomInput()
        i.set_editor_property('input_name', n)
        pins.append(i)
    e.set_editor_property('inputs', pins)
    for n, (source, pin) in inputs:
        link(source, pin, e, n)
    return e


def transform(mat, source, pin, src, dst, x, y):
    t = expr(mat, unreal.MaterialExpressionTransform, x, y)
    t.set_editor_property('transform_source_type', src)
    t.set_editor_property('transform_type', dst)
    link(source, pin, t, '')
    return t


def bend(mat, local_pos, relief):
    """Bends the part (world position offset) and returns the node with the bent normal in world space"""
    F3, F4, F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4, unreal.CustomMaterialOutputType.CMOT_FLOAT1
    data = []
    for i in range(6):
        d = expr(mat, unreal.MaterialExpressionPerInstanceCustomData3Vector, -1500, 900 + 100 * i)
        d.set_editor_property('data_index', 3 * i)
        d.set_editor_property('const_default_value', unreal.LinearColor(0, 0, 0, 0))
        data.append(('D%d' % i, (d, '')))
    move = custom_node(mat, 'Bend', BEND_HLSL, F3, [('P', (local_pos, ''))] + data, [('Angles', F4), ('Mode', F1)], -1100, 900)
    world = transform(mat, move, 'return', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD, -800, 900)
    MEL.connect_material_property(world, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    side = custom_node(mat, 'Side', 'return (P.y + D0.z) < 0.0 ? -1.0 : 1.0;', F1, [('P', (local_pos, '')), data[0]], [], -1100, 1200)
    passed = []
    for n, source, pin in (('Angles', move, 'Angles'), ('Mode', move, 'Mode'), ('Side', side, '')):
        v = expr(mat, unreal.MaterialExpressionVertexInterpolator, -800, 1000 + 60 * len(passed))
        link(source, pin, v, '')
        passed.append((n, (v, '')))
    normal = custom_node(mat, 'BendNormal', BEND_NORMAL_HLSL, F3, [('Relief', (relief, 'return')), ('P', (local_pos, ''))] + passed, [], -400, 900)
    return transform(mat, normal, '', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD, -150, 900)


def main(name):
    creature = name == CREATURE
    full = PATH + '/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        unreal.EditorAssetLibrary.delete_asset(full)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(name, PATH, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('tangent_space_normal', False)
    # creature parts are drawn by instanced components (ATDCrowd); a cooked game needs this usage flag set ahead of time
    mat.set_editor_property('used_with_instanced_static_meshes', True)

    color = expr(mat, unreal.MaterialExpressionVectorParameter, -900, -400)
    color.set_editor_property('parameter_name', 'Color')
    color.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    rough = scalar(mat, 'Roughness', 0.5, -200)
    metal = scalar(mat, 'Metallic', 0.0, -100)
    spec = scalar(mat, 'Specular', 0.5, 0)
    bump = scalar(mat, 'Bump', 0.15, 100)
    bump_scale = scalar(mat, 'BumpScale', 0.5, 200)
    pattern = scalar(mat, 'Pattern', 0.0, 300)
    tone = scalar(mat, 'Tone', 0.0, 400)
    paint = scalar(mat, 'Paint', 1.0, 450)
    base_z = scalar(mat, 'BaseZ', -100000.0, 500)
    base_pattern = scalar(mat, 'BasePattern', 15.0, 550)
    vivid = scalar(mat, 'Vivid', 0.0, 650)

    vcol = expr(mat, unreal.MaterialExpressionVertexColor, -900, -300)

    # local position and normal, so the relief sticks to the moving parts
    try:
        local_pos = expr(mat, unreal.MaterialExpressionLocalPosition, -900, 500)
    except Exception:
        world_pos = expr(mat, unreal.MaterialExpressionWorldPosition, -1100, 500)
        local_pos = expr(mat, unreal.MaterialExpressionTransformPosition, -900, 500)
        local_pos.set_editor_property('transform_source_type', unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
        local_pos.set_editor_property('transform_type', unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
        link(world_pos, '', local_pos, '')
    if creature:
        # the relief is worked out on the unbent part, so it stays put on the skin
        local_pos.set_editor_property('included_offsets', unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS)
    normal_ws = expr(mat, unreal.MaterialExpressionVertexNormalWS, -1100, 600)
    local_n = expr(mat, unreal.MaterialExpressionTransform, -900, 600)
    local_n.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    # (an instance's own space: 'local' is the whole crowd's)
    local_n.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE if creature else unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    link(normal_ws, '', local_n, '')

    custom = expr(mat, unreal.MaterialExpressionCustom, -500, 400)
    custom.set_editor_property('description', 'Relief')
    custom.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    custom.set_editor_property('code', RELIEF_HLSL)
    painted_out = unreal.CustomOutput()
    painted_out.set_editor_property('output_name', 'Painted')
    painted_out.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property('additional_outputs', [painted_out])
    inputs = []
    for n in ['P', 'N', 'Pattern', 'Bump', 'BumpScale', 'Tone', 'VC', 'Paint', 'BaseZ', 'BasePattern']:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        inputs.append(ci)
    custom.set_editor_property('inputs', inputs)
    link(local_pos, '', custom, 'P')
    link(local_n, '', custom, 'N')
    link(pattern, '', custom, 'Pattern')
    link(bump, '', custom, 'Bump')
    link(bump_scale, '', custom, 'BumpScale')
    link(tone, '', custom, 'Tone')
    link(paint, '', custom, 'Paint')
    link(base_z, '', custom, 'BaseZ')
    link(base_pattern, '', custom, 'BasePattern')

    mask_n = expr(mat, unreal.MaterialExpressionComponentMask, -300, 400)
    for c, v in (('r', True), ('g', True), ('b', True), ('a', False)):
        mask_n.set_editor_property(c, v)
    link(custom, '', mask_n, '')
    world_n = expr(mat, unreal.MaterialExpressionTransform, -150, 400)
    world_n.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    world_n.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    link(mask_n, '', world_n, '')

    if creature:
        world_n = bend(mat, local_pos, custom)

    tinted = expr(mat, unreal.MaterialExpressionMultiply, -700, -350)
    link(color, '', tinted, 'A')
    link(vcol, '', tinted, 'B')
    tinted_rgb = expr(mat, unreal.MaterialExpressionComponentMask, -600, -350)
    for c, v in (('r', True), ('g', True), ('b', True), ('a', False)):
        tinted_rgb.set_editor_property(c, v)
    link(tinted, '', tinted_rgb, '')
    skin = tinted_rgb
    if creature:
        # elites: the creature's own colours in other hues (0 for everyone else)
        elite = scalar(mat, 'EliteHue', 0.0, -550)
        skin = custom_node(mat, 'Elite', ELITE_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                           [('C', (tinted_rgb, '')), ('Turn', (elite, ''))], [], -550, -500)
    link(skin, '', custom, 'VC')

    # base colour: the vertex colour times Color, painted by the pattern and shaded by the relief tone (Painted output)
    MEL.connect_material_property(custom, 'Painted', unreal.MaterialProperty.MP_BASE_COLOR)
    # and a share of it given off as light, so the animals' colours stand out in the dim water
    lift = expr(mat, unreal.MaterialExpressionMultiply, -300, 650)
    link(custom, 'Painted', lift, 'A')
    link(vivid, '', lift, 'B')
    MEL.connect_material_property(lift, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(metal, '', unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    MEL.connect_material_property(world_n, '', unreal.MaterialProperty.MP_NORMAL)

    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(full, only_if_is_dirty=False)
    unreal.log('Created ' + full)


for asset in sys.argv[1:] or (NAME, CREATURE):
    main(asset)
