import Foundation
import MoellonCore

/// Maison et jardin de démonstration, entièrement procéduraux : aucune donnée d'une vraie maison.
public enum Mat: UInt8, CaseIterable {
    case pierre, enduit, parquet, tuile, herbe, gravier, bois, feuillage, vitre, volet, tissu, terrasse, plafond, haie, ecorce, carrelage, metal
}

public final class DemoScene: @unchecked Sendable {
    public private(set) var positions: [V3] = []
    public private(set) var triangles: [Tri] = []
    public private(set) var mats: [Mat] = []
    public private(set) var bvh: BVH!
    public let house = Bounds(min: V3(-5, 0, -4), max: V3(5, 2.7, 4))
    let sun = normalize(V3(0.55, 0.75, 0.42))

    public init(garden: Bool = true, interior: Bool = true) {
        maison(interior: interior)
        if garden { jardin() } else { sol(Bounds(min: V3(-9, 0, -8), max: V3(9, 0, 8)), n: 40) }
        bvh = BVH(positions: positions, triangles: triangles)
    }

    // MARK: Construction

    func quad(_ a: V3, _ b: V3, _ c: V3, _ d: V3, _ m: Mat) {
        let i = UInt32(positions.count)
        positions += [a, b, c, d]
        triangles += [Tri(i, i + 1, i + 2), Tri(i, i + 2, i + 3)]
        mats += [m, m]
    }
    func box(_ lo: V3, _ hi: V3, _ m: Mat, top: Mat? = nil, yaw: Float = 0, about: V3? = nil) {
        let c = about ?? (lo + hi) * 0.5
        let r = M4.rotationY(yaw)
        func p(_ x: Float, _ y: Float, _ z: Float) -> V3 { yaw == 0 ? V3(x, y, z) : c + r.direction(V3(x, y, z) - c) }
        let a = lo, b = hi
        quad(p(a.x, a.y, b.z), p(b.x, a.y, b.z), p(b.x, b.y, b.z), p(a.x, b.y, b.z), m)
        quad(p(b.x, a.y, a.z), p(a.x, a.y, a.z), p(a.x, b.y, a.z), p(b.x, b.y, a.z), m)
        quad(p(b.x, a.y, b.z), p(b.x, a.y, a.z), p(b.x, b.y, a.z), p(b.x, b.y, b.z), m)
        quad(p(a.x, a.y, a.z), p(a.x, a.y, b.z), p(a.x, b.y, b.z), p(a.x, b.y, a.z), m)
        quad(p(a.x, b.y, b.z), p(b.x, b.y, b.z), p(b.x, b.y, a.z), p(a.x, b.y, a.z), top ?? m)
        quad(p(a.x, a.y, a.z), p(b.x, a.y, a.z), p(b.x, a.y, b.z), p(a.x, a.y, b.z), m)
    }
    func blob(_ c: V3, _ r: V3, _ m: Mat, seed: Float, bump: Float = 0.18) {
        let nu = 40, nv = 24, base = UInt32(positions.count)
        for j in 0...nv { for i in 0...nu {
            let th = Float(i % nu) / Float(nu) * 2 * .pi, ph = Float(j) / Float(nv) * .pi
            let d = V3(sin(ph) * cos(th), cos(ph), sin(ph) * sin(th))
            let k = 1 + bump * (Noise.fbm(d * 2.6 + V3(seed, seed * 1.7, 0)) - 0.5) * 2
            positions.append(c + d * r * k)
        } }
        let w = UInt32(nu + 1)
        for j in 0..<UInt32(nv) { for i in 0..<UInt32(nu) {
            let a = base + j * w + i
            triangles += [Tri(a, a + 1, a + w), Tri(a + 1, a + w + 1, a + w)]; mats += [m, m]
        } }
    }
    func cylinder(_ c: V3, _ r: Float, _ h: Float, _ m: Mat, n: Int = 14) {
        for i in 0..<n {
            let a = Float(i) / Float(n) * 2 * .pi, b = Float(i + 1) / Float(n) * 2 * .pi
            let p = V3(cos(a), 0, sin(a)) * r, q = V3(cos(b), 0, sin(b)) * r, u = V3(0, h, 0)
            quad(c + q, c + p, c + p + u, c + q + u, m)
            let k = UInt32(positions.count)
            positions += [c + u, c + q + u, c + p + u]; triangles.append(Tri(k, k + 1, k + 2)); mats.append(m)
        }
    }
    public func terrain(_ x: Float, _ z: Float) -> Float {
        // Plat autour de la maison, en pente douce au fond du jardin.
        let d = max(max(abs(x) - 7, abs(z) - 6), 0)
        return -0.03 - 0.055 * d + 0.10 * (Noise.value(V3(x * 0.35, 0, z * 0.35)) - 0.5) * smoothstep(0, 3, d)
    }
    func sol(_ b: Bounds, n: Int) {
        let base = UInt32(positions.count)
        for j in 0...n { for i in 0...n {
            let x = b.min.x + (b.max.x - b.min.x) * Float(i) / Float(n), z = b.min.z + (b.max.z - b.min.z) * Float(j) / Float(n)
            positions.append(V3(x, terrain(x, z), z))
        } }
        let w = UInt32(n + 1)
        for j in 0..<UInt32(n) { for i in 0..<UInt32(n) {
            let a = base + j * w + i
            triangles += [Tri(a, a + w, a + 1), Tri(a + 1, a + w, a + w + 1)]; mats += [.herbe, .herbe]
        } }
    }

    /// Mur percé d'ouvertures (début, fin, bas, haut), le long de X ou de Z.
    func mur(alongX: Bool, from a: Float, to b: Float, at c: Float, thick t: Float, height h: Float, base: Float = 0,
             openings: [(Float, Float, Float, Float)], out: Mat) {
        func seg(_ s: Float, _ e: Float, _ y0: Float, _ y1: Float) {
            guard e - s > 0.001, y1 - y0 > 0.001 else { return }
            if alongX { box(V3(s, y0, c - t / 2), V3(e, y1, c + t / 2), out) }
            else { box(V3(c - t / 2, y0, s), V3(c + t / 2, y1, e), out) }
        }
        var x = a
        for o in openings.sorted(by: { $0.0 < $1.0 }) {
            seg(x, o.0, base, h); seg(o.0, o.1, base, o.2); seg(o.0, o.1, o.3, h); x = o.1
        }
        seg(x, b, base, h)
    }

    private func maison(interior: Bool) {
        let H: Float = 2.7, t: Float = 0.4
        let sud: [(Float, Float, Float, Float)] = [(-3.9, -2.7, 0.9, 2.15), (-0.55, 0.55, 0, 2.2), (2.2, 3.8, 0, 2.2)]
        let nord: [(Float, Float, Float, Float)] = [(-3.6, -2.4, 0.9, 2.15), (1.6, 2.8, 0.9, 2.15)]
        let est: [(Float, Float, Float, Float)] = [(-1.8, -0.6, 0.9, 2.15)]
        let ouest: [(Float, Float, Float, Float)] = [(0.8, 2.0, 0.9, 2.15)]
        mur(alongX: true, from: -5, to: 5, at: 3.8, thick: t, height: H, openings: sud, out: .pierre)
        mur(alongX: true, from: -5, to: 5, at: -3.8, thick: t, height: H, openings: nord, out: .pierre)
        mur(alongX: false, from: -3.6, to: 3.6, at: 4.8, thick: t, height: H, openings: est, out: .pierre)
        mur(alongX: false, from: -3.6, to: 3.6, at: -4.8, thick: t, height: H, openings: ouest, out: .pierre)
        // Menuiseries, volets, porte.
        for (i, o) in sud.enumerated() {
            let porte = i == 1
            box(V3(o.0, o.2, 3.74), V3(o.1, o.3, 3.80), porte ? .bois : .vitre)
            if !porte {
                let w = (o.1 - o.0) / 2
                box(V3(o.0 - w - 0.03, o.2, 4.0), V3(o.0 - 0.03, o.3, 4.05), .volet)
                box(V3(o.1 + 0.03, o.2, 4.0), V3(o.1 + w + 0.03, o.3, 4.05), .volet)
            }
        }
        for o in nord {
            box(V3(o.0, o.2, -3.80), V3(o.1, o.3, -3.74), .vitre)
            box(V3(o.0 - 0.63, o.2, -4.05), V3(o.0 - 0.03, o.3, -4.0), .volet)
            box(V3(o.1 + 0.03, o.2, -4.05), V3(o.1 + 0.63, o.3, -4.0), .volet)
        }
        for o in est { box(V3(4.74, o.2, o.0), V3(4.80, o.3, o.1), .vitre) }
        for o in ouest { box(V3(-4.80, o.2, o.0), V3(-4.74, o.3, o.1), .vitre) }
        // Dalle, plafond, pignons et toit à deux pans.
        box(V3(-4.6, -0.1, -3.6), V3(4.6, 0, 3.6), .parquet)
        box(V3(-4.95, H, -3.95), V3(4.95, H + 0.12, 3.95), .plafond)
        let e: Float = 4.45, faite: Float = 5.3, egout: Float = 2.62
        for s: Float in [-1, 1] {
            let x0: Float = -5.35, x1: Float = 5.35
            let a = V3(x0, egout, s * e), b = V3(x1, egout, s * e), c = V3(x1, faite, 0), d = V3(x0, faite, 0)
            let ep = V3(0, 0.14, 0)
            if s > 0 { quad(a + ep, b + ep, c + ep, d + ep, .tuile); quad(d, c, b, a, .bois) }
            else { quad(b + ep, a + ep, d + ep, c + ep, .tuile); quad(c, d, a, b, .bois) }
            if s > 0 { quad(a, b, b + ep, a + ep, .bois) } else { quad(b, a, a + ep, b + ep, .bois) }
            for (x, f) in [(x0, false), (x1, true)] {
                let p = V3(x, egout, s * e), q = V3(x, faite, 0)
                if f == (s > 0) { quad(p, q, q + ep, p + ep, .bois) } else { quad(q, p, p + ep, q + ep, .bois) }
            }
        }
        for (x, s) in [(Float(5), Float(1)), (-5, -1)] {
            let k = UInt32(positions.count)
            positions += [V3(x, H, 4 * s), V3(x, H, -4 * s), V3(x, faite - 0.02, 0)]
            triangles.append(Tri(k, k + 1, k + 2)); mats.append(.pierre)
        }
        box(V3(2.4, 4.0, -0.9), V3(3.1, 6.1, -0.2), .pierre, top: .tuile)

        guard interior else { return }
        // Cloisons, revêtements et mobilier.
        let I: Mat = .enduit
        for (o, ax, c) in [(sud, true, Float(3.59)), (nord, true, -3.59), (est, false, 4.59), (ouest, false, -4.59)] {
            mur(alongX: ax, from: ax ? -4.6 : -3.58, to: ax ? 4.6 : 3.58, at: c, thick: 0.02, height: H, openings: o, out: I)
        }
        mur(alongX: false, from: -3.58, to: 3.58, at: 0.9, thick: 0.1, height: H, openings: [(1.4, 2.3, 0, 2.05)], out: I)
        mur(alongX: true, from: 0.95, to: 4.58, at: 0.3, thick: 0.1, height: H, openings: [(1.4, 2.2, 0, 2.05)], out: I)
        // Séjour
        box(V3(-4.4, 0, -3.3), V3(-3.5, 0.42, -1.0), .tissu); box(V3(-4.55, 0, -3.3), V3(-4.35, 0.85, -1.0), .tissu)
        box(V3(-2.9, 0.36, -2.6), V3(-2.1, 0.42, -1.6), .bois); box(V3(-2.75, 0, -2.4), V3(-2.25, 0.36, -1.8), .bois)
        box(V3(-2.6, 0.70, 1.2), V3(-0.8, 0.75, 2.2), .bois)
        for x: Float in [-2.5, -0.95] { for z: Float in [1.25, 2.1] { box(V3(x, 0, z), V3(x + 0.07, 0.7, z + 0.07), .bois) } }
        for x: Float in [-2.3, -1.4] { for (z, d) in [(Float(0.65), Float(0)), (2.35, 0.36)] {
            box(V3(x, 0, z), V3(x + 0.42, 0.45, z + 0.42), .tissu); box(V3(x, 0.45, z + d), V3(x + 0.42, 0.9, z + d + 0.06), .bois)
        } }
        box(V3(-0.2, 0, -3.5), V3(0.8, 2.0, -3.15), .bois)
        // Cuisine
        box(V3(4.0, 0, 0.6), V3(4.58, 0.9, 3.5), .volet, top: .carrelage); box(V3(1.1, 0, 0.45), V3(1.75 - 0.4, 2.0, 1.0), .metal)
        // Chambre
        box(V3(2.4, 0, -3.5), V3(4.0, 0.5, -1.5), .tissu); box(V3(2.4, 0, -3.57), V3(4.0, 1.1, -3.48), .bois)
        box(V3(1.0, 0, -2.6), V3(1.55, 2.1, -1.0), .bois)
    }

    private func jardin() {
        sol(Bounds(min: V3(-13, 0, -11), max: V3(13, 0, 15)), n: 90)
        box(V3(-4.6, -0.12, 4.0), V3(4.6, 0.02, 7.0), .terrasse)
        // Allée de gravier
        for i in 0..<9 {
            let z = 7.0 + Float(i) * 0.85, x = 0.35 * sin(Float(i) * 0.6)
            let y0 = terrain(x, z) + 0.025, y1 = terrain(0.35 * sin(Float(i + 1) * 0.6), z + 0.85) + 0.025
            let x1 = 0.35 * sin(Float(i + 1) * 0.6)
            quad(V3(x - 0.7, y0, z), V3(x1 - 0.7, y1, z + 0.85), V3(x1 + 0.7, y1, z + 0.85), V3(x + 0.7, y0, z), .gravier)
        }
        // Salon de jardin
        box(V3(-3.6, 0.72, 5.0), V3(-1.8, 0.77, 5.9), .bois)
        for x: Float in [-3.5, -1.95] { for z: Float in [5.05, 5.78] { box(V3(x, 0, z), V3(x + 0.07, 0.72, z + 0.07), .bois) } }
        for x: Float in [-3.5, -2.5] {
            box(V3(x, 0.02, 6.1), V3(x + 0.5, 0.46, 6.6), .volet); box(V3(x, 0.46, 6.54), V3(x + 0.5, 0.95, 6.6), .volet)
        }
        // Murets, haies et arbres
        for (a, b) in [(V3(-13, 0, 14.4), V3(-1.4, 0, 14.8)), (V3(1.4, 0, 14.4), V3(13, 0, 14.8))] {
            let y = terrain((a.x + b.x) / 2, 14.6)
            box(V3(a.x, y - 0.6, a.z), V3(b.x, y + 0.85, b.z), .pierre)
        }
        for z in stride(from: Float(-9.5), to: 14, by: 1.55) {
            blob(V3(-12, terrain(-12, z) + 0.75, z), V3(0.75, 0.95, 1.0), .haie, seed: z, bump: 0.12)
            blob(V3(12, terrain(12, z) + 0.75, z), V3(0.75, 0.95, 1.0), .haie, seed: z + 40, bump: 0.12)
        }
        func arbre(_ x: Float, _ z: Float, _ h: Float, _ r: Float, _ s: Float) {
            let y = terrain(x, z) - 0.05
            cylinder(V3(x, y, z), 0.13 * r, h, .ecorce)
            blob(V3(x, y + h + r * 0.55, z), V3(r, r * 0.85, r), .feuillage, seed: s, bump: 0.35)
            blob(V3(x + r * 0.55, y + h + r * 0.25, z + 0.3), V3(r, r, r) * 0.6, .feuillage, seed: s + 3, bump: 0.35)
        }
        arbre(-7.6, 9.5, 1.7, 1.6, 1); arbre(7.4, 10.8, 1.5, 1.35, 7); arbre(-8.4, -5.5, 1.9, 1.7, 11); arbre(8.6, 1.5, 1.4, 1.2, 17)
        for (i, x) in [Float(-4.2), -2.9, 1.6, 2.9, 4.2].enumerated() {
            blob(V3(x, terrain(x, 7.7) + 0.28, 7.75), V3(0.45, 0.42, 0.42), i % 2 == 0 ? .haie : .feuillage, seed: Float(i) * 5, bump: 0.3)
        }
        // Banc et puits
        box(V3(5.6, terrain(6, 7), 7.2), V3(7.2, terrain(6, 7) + 0.45, 7.65), .bois)
        cylinder(V3(4.9, terrain(4.9, 11.5) - 0.1, 11.6), 0.75, 0.95, .pierre, n: 28)
    }

    // MARK: Apparence

    func albedo(_ m: Mat, _ p: V3, _ n: V3) -> V3 {
        // Coordonnées de surface dans le plan dominant.
        let a = V3(abs(n.x), abs(n.y), abs(n.z))
        let uv: V2 = a.y > a.x && a.y > a.z ? V2(p.x, p.z) : (a.x > a.z ? V2(p.z, p.y) : V2(p.x, p.y))
        let g = Noise.fbm(p * 3), f = Noise.fbm(p * 22)
        switch m {
        case .pierre:
            let c = Noise.cells(V2(uv.x * 2.6, uv.y * 4.4))
            let joint = smoothstep(0.03, 0.10, c.edge)
            let tint = mix(V3(0.60, 0.52, 0.42), V3(0.80, 0.73, 0.62), c.id)
            let k = Noise.hash(c.id * 91.7)
            let s = mix(tint, V3(0.56, 0.50, 0.46), k * 0.5) * (0.78 + 0.4 * f)
            return mix(V3(0.80, 0.77, 0.70) * (0.85 + 0.2 * f), s, joint)
        case .enduit: return V3(0.93, 0.90, 0.85) * (0.95 + 0.06 * f)
        case .plafond: return V3(0.95, 0.94, 0.92) * (0.97 + 0.03 * f)
        case .parquet:
            let r = (uv.y / 0.14).rounded(.down), o = Noise.hash(r * 7.3)
            let col = ((uv.x + o * 1.8) / 1.2).rounded(.down), id = Noise.hash(r * 13.1 + col * 3.7)
            let fy = uv.y / 0.14 - r, fx = (uv.x + o * 1.8) / 1.2 - col
            let j = min(smoothstep(0, 0.04, min(fy, 1 - fy)), smoothstep(0, 0.006, min(fx, 1 - fx)))
            let v = Noise.fbm(V3(uv.x * 2.5, uv.y * 34, id * 10))
            return mix(V3(0.52, 0.34, 0.19), V3(0.74, 0.54, 0.34), id * 0.5 + v * 0.5) * (0.55 + 0.45 * j)
        case .tuile:
            let r = (p.z.magnitude / 0.30).rounded(.down), o = Int(r) % 2 == 0 ? Float(0) : 0.11
            let c = ((p.x + o) / 0.22).rounded(.down), id = Noise.hash(r * 17 + c * 5.3 + (p.z > 0 ? 100 : 0))
            let fx = (p.x + o) / 0.22 - c, fz = p.z.magnitude / 0.30 - r
            let sh = (0.62 + 0.38 * smoothstep(0, 0.16, min(fx, 1 - fx))) * (0.62 + 0.38 * smoothstep(0, 0.2, 1 - fz))
            return mix(V3(0.60, 0.26, 0.17), V3(0.80, 0.45, 0.29), id) * sh * (0.8 + 0.35 * f)
        case .herbe:
            let q = Noise.fbm(V3(p.x * 14, 0, p.z * 14))
            return mix(V3(0.20, 0.33, 0.10), V3(0.46, 0.58, 0.22), 0.55 * q + 0.45 * g) * (0.8 + 0.4 * f)
        case .gravier: return mix(V3(0.62, 0.57, 0.50), V3(0.86, 0.82, 0.74), Noise.cells(V2(uv.x * 22, uv.y * 22)).id) * (0.8 + 0.3 * f)
        case .bois: return mix(V3(0.40, 0.25, 0.14), V3(0.62, 0.42, 0.25), Noise.fbm(V3(p.x * 4, p.y * 30, p.z * 4)))
        case .feuillage: return mix(V3(0.10, 0.24, 0.06), V3(0.42, 0.58, 0.18), Noise.fbm(p * 9)) * (0.6 + 0.8 * f)
        case .haie: return mix(V3(0.09, 0.22, 0.08), V3(0.28, 0.44, 0.15), Noise.fbm(p * 11)) * (0.6 + 0.8 * f)
        case .vitre:
            let fx = abs((uv.x * 2.0).truncatingRemainder(dividingBy: 1)), k = smoothstep(0.0, 0.06, min(fx, 1 - fx))
            return mix(V3(0.90, 0.88, 0.84), V3(0.36, 0.47, 0.54) + V3(0.18, 0.18, 0.16) * smoothstep(0.8, 2.2, p.y), k)
        case .volet:
            let l = abs((uv.y / 0.11).truncatingRemainder(dividingBy: 1))
            return V3(0.36, 0.52, 0.55) * (0.8 + 0.25 * smoothstep(0, 0.25, l)) * (0.93 + 0.12 * f)
        case .tissu: return mix(V3(0.55, 0.36, 0.28), V3(0.68, 0.48, 0.38), f) * (0.93 + 0.1 * Noise.hash((uv.x * 90).rounded(.down) + (uv.y * 90).rounded(.down) * 3.1))
        case .terrasse, .carrelage:
            let s: Float = m == .terrasse ? 0.6 : 0.2
            let ix = (uv.x / s).rounded(.down), iy = (uv.y / s).rounded(.down)
            let fx = uv.x / s - ix, fy = uv.y / s - iy, j = smoothstep(0, 0.025, min(min(fx, 1 - fx), min(fy, 1 - fy)))
            return mix(V3(0.55, 0.52, 0.48), mix(V3(0.76, 0.69, 0.59), V3(0.88, 0.82, 0.73), Noise.hash(ix * 7 + iy * 31)) * (0.86 + 0.22 * f), j)
        case .ecorce: return mix(V3(0.25, 0.18, 0.13), V3(0.48, 0.38, 0.29), Noise.fbm(V3(p.x * 12, p.y * 3, p.z * 12)))
        case .metal: return V3(0.80, 0.81, 0.82) * (0.96 + 0.05 * f)
        }
    }
    public func isInside(_ p: V3) -> Bool { abs(p.x) < 4.62 && abs(p.z) < 3.62 && p.y < 2.72 && p.y > -0.05 }

    /// Couleur éclairée (0…1) d'un point de surface.
    public func shade(_ m: Mat, _ p: V3, _ n: V3) -> V3 {
        let c = albedo(m, p, n)
        if isInside(p) {
            let corner = min(4.6 - abs(p.x), 3.6 - abs(p.z))
            let ao = 0.72 + 0.28 * smoothstep(0, 0.6, min(corner, min(2.7 - p.y, p.y + 0.25)))
            return c * (V3(0.90, 0.86, 0.79) * (0.72 + 0.16 * n.y + 0.08 * n.x) * ao)
        }
        var l = max(0, dot(n, sun))
        if l > 0, bvh.raycast(origin: p + n * 0.01, direction: sun, maxDistance: 40, any: true) != nil { l = 0 }
        let amb = V3(0.42, 0.48, 0.58) * (0.62 + 0.38 * n.y) + V3(0.10, 0.09, 0.06)
        return c * (V3(1.02, 0.93, 0.78) * l * 0.95 + amb * 0.95)
    }
}

enum Noise {
    @inline(__always) static func hash(_ x: Float) -> Float {
        var h = x.bitPattern &* 0x9E3779B1; h ^= h >> 15; h = h &* 0x85EBCA77; h ^= h >> 13
        return Float(h & 0xFFFFFF) / Float(0xFFFFFF)
    }
    @inline(__always) static func h3(_ x: Int32, _ y: Int32, _ z: Int32) -> Float {
        var h = UInt32(bitPattern: x) &* 0x8DA6B343 ^ UInt32(bitPattern: y) &* 0xD8163841 ^ UInt32(bitPattern: z) &* 0xCB1AB31F
        h ^= h >> 13; h = h &* 0x5BD1E995; h ^= h >> 15
        return Float(h & 0xFFFFFF) / Float(0xFFFFFF)
    }
    static func value(_ p: V3) -> Float {
        let fx = p.x.rounded(.down), fy = p.y.rounded(.down), fz = p.z.rounded(.down)
        let x = Int32(fx), y = Int32(fy), z = Int32(fz)
        func s(_ t: Float) -> Float { t * t * (3 - 2 * t) }
        let tx = s(p.x - fx), ty = s(p.y - fy), tz = s(p.z - fz)
        func l(_ a: Float, _ b: Float, _ t: Float) -> Float { a + (b - a) * t }
        let a = l(l(h3(x, y, z), h3(x &+ 1, y, z), tx), l(h3(x, y &+ 1, z), h3(x &+ 1, y &+ 1, z), tx), ty)
        let b = l(l(h3(x, y, z &+ 1), h3(x &+ 1, y, z &+ 1), tx), l(h3(x, y &+ 1, z &+ 1), h3(x &+ 1, y &+ 1, z &+ 1), tx), ty)
        return l(a, b, tz)
    }
    static func fbm(_ p: V3) -> Float { value(p) * 0.55 + value(p * 2.07) * 0.28 + value(p * 4.21) * 0.17 }
    /// Pavage irrégulier : identifiant de cellule et distance au joint.
    static func cells(_ p: V2) -> (id: Float, edge: Float) {
        let ix = p.x.rounded(.down), iy = p.y.rounded(.down)
        var d1: Float = 9, d2: Float = 9, id: Float = 0
        for dy: Float in [-1, 0, 1] { for dx: Float in [-1, 0, 1] {
            let cx = ix + dx, cy = iy + dy
            let q = V2(cx + 0.15 + 0.7 * h3(Int32(cx), Int32(cy), 1), cy + 0.15 + 0.7 * h3(Int32(cx), Int32(cy), 2)) - p
            let d = length(q)
            if d < d1 { d2 = d1; d1 = d; id = h3(Int32(cx), Int32(cy), 3) } else if d < d2 { d2 = d }
        } }
        return (id, d2 - d1)
    }
}
