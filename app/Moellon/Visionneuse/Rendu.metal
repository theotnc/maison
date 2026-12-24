#include <metal_stdlib>
using namespace metal;

// Disposition identique aux structures Swift de ModelRenderer.swift.
struct Sommet { packed_float3 p; packed_float2 uv; uint n; uint c; };
struct Vue {
    float4x4 vp;
    float4 eye;
    float4 clipMin, clipMax;    // clipMin.w = 1 : coupe active
    float4 params;              // x mode (0 photo, 1 relief, 2 nature), y fil de fer, z ombrage, w opacité
};

struct ModeleOut {
    float4 pos [[position]];
    float3 world;
    float3 normal;
    float2 uv;
    float3 color;
    float3 bary;
    float3 cat [[flat]];
};

// Sommets lus par triangle : donne les coordonnées barycentriques et la catégorie sans extension matérielle.
vertex ModeleOut modele_v(uint vid [[vertex_id]], const device Sommet *v [[buffer(0)]], const device uint *idx [[buffer(1)]],
                          const device uchar *cat [[buffer(2)]], constant Vue &u [[buffer(3)]], constant float4 *palette [[buffer(4)]]) {
    Sommet s = v[idx[vid]];
    ModeleOut o;
    float3 p = float3(s.p);
    o.pos = u.vp * float4(p, 1);
    o.world = p;
    o.normal = unpack_snorm4x8_to_float(s.n).xyz;
    o.uv = float2(s.uv);
    o.color = unpack_unorm4x8_to_float(s.c).rgb;
    uint k = vid % 3;
    o.bary = float3(k == 0, k == 1, k == 2);
    o.cat = palette[min(uint(cat[vid / 3]), 15u)].rgb;
    return o;
}

fragment float4 modele_f(ModeleOut in [[stage_in]], bool front [[front_facing]], constant Vue &u [[buffer(3)]],
                         texture2d<float> tex [[texture(0)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(8));
    float3 t = tex.sample(s, in.uv).rgb;
    if (u.clipMin.w > 0.5 && (any(in.world < u.clipMin.xyz) || any(in.world > u.clipMax.xyz))) discard_fragment();
    float3 n = normalize(in.normal), l = normalize(u.eye.xyz - in.world);
    if (!front) {
        // Envers des surfaces : teinte pleine, comme le poché d'un plan de coupe.
        float k = 0.85 + 0.15 * abs(dot(n, l));
        return float4(float3(0.24, 0.28, 0.30) * k, 1);
    }
    float3 c = t;
    int mode = int(u.params.x);
    if (mode == 1) c = float3(0.86, 0.83, 0.78);
    if (mode == 2) c = in.cat;
    if (mode != 0) {
        float ciel = 0.5 + 0.5 * n.y, face = saturate(dot(n, l)), soleil = saturate(dot(n, normalize(float3(0.45, 0.75, 0.35))));
        c *= 0.42 + 0.20 * ciel + 0.18 * face + 0.32 * soleil;
    }
    if (u.params.y > 0.5) {
        float3 d = fwidth(in.bary), a = smoothstep(float3(0), d * 1.2, in.bary);
        float e = 1 - min(a.x, min(a.y, a.z));
        c = mix(c, float3(0.98, 0.72, 0.34), e * 0.75);
    }
    return float4(c, 1);
}

// MARK: Grille au sol

struct GrilleOut { float4 pos [[position]]; float3 world; };
struct GrilleU { float4x4 vp; float4 centre; };   // centre.w = demi-étendue

vertex GrilleOut grille_v(uint vid [[vertex_id]], constant GrilleU &u [[buffer(0)]]) {
    float2 q = float2((vid == 1 || vid == 2 || vid == 4) ? 1 : -1, (vid == 2 || vid == 4 || vid == 5) ? 1 : -1);
    GrilleOut o;
    o.world = u.centre.xyz + float3(q.x, 0, q.y) * u.centre.w;
    o.pos = u.vp * float4(o.world, 1);
    return o;
}
static float trait(float2 p, float pas) {
    float2 g = abs(fract(p / pas - 0.5) - 0.5) / max(fwidth(p / pas), 1e-5);
    return 1 - saturate(min(g.x, g.y));
}
fragment float4 grille_f(GrilleOut in [[stage_in]], constant GrilleU &u [[buffer(0)]]) {
    float2 p = in.world.xz;
    float r = distance(p, u.centre.xz) / u.centre.w;
    float a = max(trait(p, 1) * 0.16, trait(p, 5) * 0.34) * saturate(1 - r * r);
    return float4(float3(0.85, 0.82, 0.76) * a, a);
}

// MARK: Capture : image de la caméra et surfaces déjà scannées

struct FondOut { float4 pos [[position]]; float2 uv; float2 ecran; };
struct CaptureU {
    float4x4 vp;
    float4x4 modele;
    float4 ecran;       // largeur, hauteur en pixels, temps, 1 si l'image vient du modèle d'exemple
    float4 affiche;     // x hachures, y fil de fer, z balayage, w opacité du quadrillage
};

vertex FondOut fond_v(uint vid [[vertex_id]], constant float4 *coins [[buffer(0)]]) {
    // coins : xy position, zw coordonnée dans l'image de la caméra.
    FondOut o;
    o.pos = float4(coins[vid].xy, 1, 1);
    o.uv = coins[vid].zw;
    o.ecran = coins[vid].xy * float2(0.5, -0.5) + 0.5;
    return o;
}
static float3 camera(texture2d<float> y, texture2d<float> c, float2 uv) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float4 p = float4(y.sample(s, uv).r, c.sample(s, uv).rg, 1);
    const float4x4 m = float4x4(float4(1.0000, 1.0000, 1.0000, 0), float4(0.0000, -0.3441, 1.7720, 0),
                                float4(1.4020, -0.7141, 0.0000, 0), float4(-0.7010, 0.5291, -0.8860, 1));
    return saturate((m * p).rgb);
}
// Zone pas encore scannée : image assombrie et hachurée, comme une partie « à relever » sur un plan.
static float3 aScanner(float3 c, float2 px, float force) {
    float g = dot(c, float3(0.3, 0.59, 0.11));
    float3 d = mix(c, float3(g) * float3(0.62, 0.72, 0.80), 0.75 * force) * mix(1.0, 0.55, force);
    float h = abs(fract((px.x + px.y) / 22.0) - 0.5) * 22.0;
    float t = 1 - smoothstep(0.7, 1.9, h);
    return mix(d, float3(0.98, 0.72, 0.34), t * 0.42 * force);
}
fragment float4 fond_f(FondOut in [[stage_in]], constant CaptureU &u [[buffer(1)]], texture2d<float> y [[texture(0)]], texture2d<float> c [[texture(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float3 k = u.ecran.w > 0.5 ? y.sample(s, in.uv).rgb : camera(y, c, in.uv);
    return float4(aScanner(k, in.pos.xy, u.affiche.x), 1);
}

struct MaillageOut { float4 pos [[position]]; float3 bary; float vu; float dist; };

vertex MaillageOut maillage_v(uint vid [[vertex_id]], const device packed_float3 *v [[buffer(0)]], const device uint *idx [[buffer(1)]],
                              const device uchar *vu [[buffer(2)]], constant CaptureU &u [[buffer(3)]]) {
    uint i = idx[vid];
    MaillageOut o;
    o.pos = u.vp * (u.modele * float4(float3(v[i]), 1));
    uint k = vid % 3;
    o.bary = float3(k == 0, k == 1, k == 2);
    o.vu = float(vu[i]) / 255.0;
    o.dist = o.pos.w;
    return o;
}
fragment float4 maillage_f(MaillageOut in [[stage_in]], constant CaptureU &u [[buffer(3)]], constant float3x3 &versImage [[buffer(4)]],
                           texture2d<float> y [[texture(0)]], texture2d<float> c [[texture(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 e = in.pos.xy / u.ecran.xy;
    float2 uv = (versImage * float3(e, 1)).xy;
    float3 k = u.ecran.w > 0.5 ? y.sample(s, uv).rgb : camera(y, c, uv);
    float reste = 1 - smoothstep(0.05, 0.32, in.vu);        // une seule bonne photo suffit à lever les hachures
    k = aScanner(k, in.pos.xy, reste * u.affiche.x);
    float3 d = fwidth(in.bary), a = smoothstep(float3(0), d * 1.1, in.bary);
    float fil = (1 - min(a.x, min(a.y, a.z))) * u.affiche.y * saturate(1.4 - in.dist * 0.22);
    k = mix(k, mix(float3(0.98, 0.72, 0.34), float3(1.0), 1 - reste), fil * mix(0.30, 0.16, 1 - reste));
    return float4(k, 1);
}
