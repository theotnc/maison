import Foundation

/// Étiquettes ARKit relevées pendant la capture (centre de chaque facette et sa classe 0…7).
public struct SurfaceLabels: Sendable {
    public var points: [V3]
    public var classes: [UInt8]
    public init(points: [V3] = [], classes: [UInt8] = []) { self.points = points; self.classes = classes }
    public func encoded() -> Data {
        var d = Data()
        points.withUnsafeBytes { _ in }
        let f = points.flatMap { [$0.x, $0.y, $0.z] }
        var n = UInt32(points.count)
        withUnsafeBytes(of: &n) { d.append(contentsOf: $0) }
        f.withUnsafeBytes { d.append(contentsOf: $0) }
        d.append(contentsOf: classes)
        return d
    }
    public init?(encoded d: Data) {
        guard d.count >= 4 else { return nil }
        let n = d.withUnsafeBytes { Int($0.loadUnaligned(as: UInt32.self)) }
        guard d.count == 4 + n * 13 else { return nil }
        var p = [V3](), c = [UInt8]()
        d.withUnsafeBytes { r in
            for i in 0..<n {
                let o = 4 + i * 12
                p.append(V3(r.loadUnaligned(fromByteOffset: o, as: Float.self), r.loadUnaligned(fromByteOffset: o + 4, as: Float.self), r.loadUnaligned(fromByteOffset: o + 8, as: Float.self)))
                c.append(r[4 + n * 12 + i])
            }
        }
        self.init(points: p, classes: c)
    }
}

public struct Level: Codable, Sendable, Equatable {
    /// Hauteur du sol dans le repère du scan, en mètres.
    public var y: Float
    /// Surface intérieure approximative (m²), meubles compris.
    public var area: Float
    /// Hauteur sous plafond médiane, si un plafond a été vu.
    public var ceiling: Float?
}

public enum Semantics {
    /// Attribue une catégorie à chaque triangle en combinant ARKit, la géométrie et la couleur.
    public static func classify(_ m: Mesh, colors: [SIMD3<UInt8>], labels: SurfaceLabels) -> [UInt8] {
        let nf = m.triangles.count
        guard nf > 0 else { return [] }
        let nb = neighbours(m)
        var fn = [V3](repeating: V3(0, 1, 0), count: nf), fa = [Float](repeating: 0, count: nf)
        for i in 0..<nf { let (n, a) = m.faceNormalArea(i); fn[i] = n; fa[i] = a }
        // Normale moyenne du voisinage : son module mesure la régularité de la surface.
        var avg = (0..<nf).map { fn[$0] * fa[$0] }, wsum = fa
        for _ in 0..<6 {
            var a2 = avg, w2 = wsum
            for i in 0..<nf { for e in 0..<3 { let o = nb[i * 3 + e]; if o >= 0 { a2[i] += avg[Int(o)]; w2[i] += wsum[Int(o)] } } }
            avg = a2; wsum = w2
        }
        let flat = (0..<nf).map { length(avg[$0]) / max(wsum[$0], 1e-9) }
        let bvh = BVH(positions: m.positions, triangles: m.triangles)
        var cover = [Float](repeating: -1, count: nf)   // hauteur libre au-dessus, -1 à l'extérieur
        cover.withUnsafeMutableBufferPointer { b in
            let o = SharedPtr(b.baseAddress!)
            parallelRanges(nf, grain: 1024) { s, e in
                for i in s..<e where fn[i].y > 0.5 { o[i] = Semantics.clearance(bvh, m.centroid(i)) }
            }
        }
        // Une pièce dont le plafond n'a pas été filmé reste une pièce : des murs l'entourent à 2 m du sol.
        let ground = groundHeight(m, fn, fa)
        cover.withUnsafeMutableBufferPointer { b in
            let o = SharedPtr(b.baseAddress!)
            parallelRanges(nf, grain: 1024) { s, e in
                for i in s..<e where fn[i].y > 0.8 && o[i] < 0 {
                    let p = m.centroid(i)
                    if Semantics.enclosed(bvh, p) { o[i] = p.y - ground < 0.4 ? 2.5 : 1 }
                }
            }
        }
        // Vote des étiquettes ARKit par cases de 12 cm.
        var grid = [SIMD3<Int32>: [UInt16]]()
        let g: Float = 0.12
        @inline(__always) func key(_ p: V3) -> SIMD3<Int32> { let q = (p / g).rounded(.down); return SIMD3(Int32(q.x), Int32(q.y), Int32(q.z)) }
        for (p, c) in zip(labels.points, labels.classes) where c > 0 && c < 8 { grid[key(p), default: [UInt16](repeating: 0, count: 8)][Int(c)] &+= 1 }
        var out = [UInt8](repeating: 0, count: nf)
        for i in 0..<nf {
            let p = m.centroid(i), n = fn[i], t = m.triangles[i]
            var green = false, vivid = false
            if !colors.isEmpty {
                let s = [t.x, t.y, t.z].reduce(SIMD3<Float>(0, 0, 0)) { $0 + SIMD3<Float>(Float(colors[Int($1)].x), Float(colors[Int($1)].y), Float(colors[Int($1)].z)) }
                green = s.y > s.x * 1.06 && s.y > s.z * 1.18
                vivid = s.y > s.x * 1.14 && s.y > s.z * 1.30
            }
            var votes = [Int](repeating: 0, count: 8)
            if !grid.isEmpty {
                let k = key(p)
                for d in [SIMD3<Int32>(0, 0, 0), SIMD3(1, 0, 0), SIMD3(-1, 0, 0), SIMD3(0, 1, 0), SIMD3(0, -1, 0), SIMD3(0, 0, 1), SIMD3(0, 0, -1)] {
                    if let v = grid[k &+ d] { for c in 1..<8 { votes[c] += Int(v[c]) } }
                }
            }
            let best = votes.indices.max { votes[$0] < votes[$1] }!
            var cat = votes[best] > 0 ? Category(rawValue: UInt8(best))! : .autre
            let h = p.y - ground
            // Une étiquette incompatible avec l'orientation est écartée.
            if cat == .sol && n.y < 0.6 || cat == .plafond && n.y > -0.4 || (cat == .mur || cat == .fenetre || cat == .porte) && abs(n.y) > 0.6 { cat = .autre }
            let open = n.y > 0.5 && cover[i] < 0
            if (green && flat[i] < 0.93 || vivid && flat[i] < 0.99) && (n.y < 0.6 || h > 0.3) { cat = .vegetation }
            else if cat == .autre || cat == .sol {
                if n.y > 0.8 {
                    if h > 2.0 && open { cat = .toiture }
                    else if open && (flat[i] > 0.85 || green) && h < 0.5 { cat = .terrain }
                    else if cat == .sol && open { cat = .terrain }
                    else if !open && cover[i] > 1.7 && flat[i] > 0.95 { cat = .sol }
                } else if n.y > 0.3 {
                    if h > 1.9 && open && flat[i] > 0.93 { cat = .toiture } else if h < 0.6 && open { cat = .terrain }
                } else if n.y < -0.8 { if h > 1.7 && flat[i] > 0.93 { cat = .plafond } }
                else if abs(n.y) < 0.25 && flat[i] > 0.965 { cat = .mur }
            }
            out[i] = cat.rawValue
        }
        // Filtre majoritaire pondéré par l'aire.
        for _ in 0..<4 {
            var nxt = out
            for i in 0..<nf {
                var w = [Float](repeating: 0, count: Category.allCases.count)
                w[Int(out[i])] += fa[i] * 1.2
                for e in 0..<3 { let o = nb[i * 3 + e]; if o >= 0 { w[Int(out[Int(o)])] += fa[Int(o)] } }
                nxt[i] = UInt8(w.indices.max { w[$0] < w[$1] }!)
            }
            out = nxt
        }
        absorb(&out, nb, fa)
        return out
    }
    /// Les îlots trop petits pour leur catégorie prennent celle qui les entoure (tuiles dans un arbre, herbe sur un mur).
    private static func absorb(_ c: inout [UInt8], _ nb: [Int32], _ area: [Float]) {
        for _ in 0..<2 {
            var seen = [Bool](repeating: false, count: c.count)
            for s in c.indices where !seen[s] {
                var part = [s], k = 0, a: Float = 0, around = [Float](repeating: 0, count: Category.allCases.count)
                seen[s] = true
                while k < part.count {
                    let i = part[k]; k += 1; a += area[i]
                    for e in 0..<3 {
                        let o = Int(nb[i * 3 + e]); if o < 0 { continue }
                        if c[o] != c[s] { around[Int(c[o])] += area[o].squareRoot() } else if !seen[o] { seen[o] = true; part.append(o) }
                    }
                }
                let lim: Float
                switch Category(rawValue: c[s])! { case .toiture: lim = 2.5; case .terrain, .sol: lim = 0.4; case .vegetation: lim = 0.12; case .autre: lim = 0.02; default: lim = 0.1 }
                if a < lim, let b = around.indices.max(by: { around[$0] < around[$1] }), around[b] > 0 { for i in part { c[i] = UInt8(b) } }
            }
        }
    }

    private static let skyRays: [V3] = (0..<8).map { let a = Float($0) / 8 * 2 * .pi; return normalize(V3(cos(a), 0.62, sin(a))) }
    /// Hauteur libre au-dessus d'un point s'il est à l'intérieur, -1 sinon. Un débord de toit ou un arbre
    /// ne suffit pas : le ciel reste visible de côté.
    static func clearance(_ bvh: BVH, _ p: V3) -> Float {
        let o = p + V3(0, 0.05, 0)
        guard let h = bvh.raycast(origin: o, direction: V3(0, 1, 0), maxDistance: 7) else { return -1 }
        var miss = 0
        for d in skyRays where bvh.raycast(origin: o, direction: d, maxDistance: 25, any: true) == nil { miss += 1; if miss > 2 { return -1 } }
        return h.distance
    }

    private static let wallRays: [V3] = (0..<16).map { let a = (Float($0) + 0.5) / 16 * 2 * .pi; return V3(cos(a), 0, sin(a)) }
    /// Vrai si des surfaces montent à 2 m tout autour, fenêtres et portes ouvertes exceptées.
    static func enclosed(_ bvh: BVH, _ p: V3) -> Bool {
        let o = p + V3(0, 2, 0)
        var miss = 0
        for d in wallRays where bvh.raycast(origin: o, direction: d, maxDistance: 9, any: true) == nil { miss += 1; if miss > 4 { return false } }
        return true
    }

    private static func groundHeight(_ m: Mesh, _ fn: [V3], _ fa: [Float]) -> Float {
        var h = [Int: Float]()
        for i in m.triangles.indices where fn[i].y > 0.9 { h[Int((m.centroid(i).y / 0.1).rounded(.down)), default: 0] += fa[i] }
        guard let top = h.values.max() else { return m.bounds.min.y }
        // Plus basse nappe horizontale importante.
        return Float(h.filter { $0.value > top * 0.25 }.keys.min()!) * 0.1 + 0.05
    }

    static func neighbours(_ m: Mesh) -> [Int32] {
        // Sommets confondus par position : fonctionne aussi sur un modèle dédoublé aux coutures.
        let w = weld(m.positions)
        var e = [(UInt64, Int32)](); e.reserveCapacity(m.triangles.count * 3)
        for (i, f) in m.triangles.enumerated() {
            let a = w[Int(f.x)], b = w[Int(f.y)], c = w[Int(f.z)]
            for (k, (x, y)) in [(a, b), (b, c), (c, a)].enumerated() { e.append((UInt64(min(x, y)) << 32 | UInt64(max(x, y)), Int32(i * 3 + k))) }
        }
        e.sort { $0.0 < $1.0 }
        var nb = [Int32](repeating: -1, count: m.triangles.count * 3), i = 0
        while i < e.count {
            var j = i + 1
            while j < e.count && e[j].0 == e[i].0 { j += 1 }
            if j - i == 2 { nb[Int(e[i].1)] = e[i + 1].1 / 3; nb[Int(e[i + 1].1)] = e[i].1 / 3 }
            i = j
        }
        return nb
    }
    /// Indice commun aux sommets de même position.
    static func weld(_ p: [V3]) -> [UInt32] {
        var d = [SIMD3<UInt32>: UInt32](minimumCapacity: p.count)
        return p.enumerated().map { i, v in
            let k = SIMD3(v.x.bitPattern, v.y.bitPattern, v.z.bitPattern)
            if let x = d[k] { return x }
            d[k] = UInt32(i); return UInt32(i)
        }
    }

    /// Niveaux (étages) : sols horizontaux couverts, regroupés par hauteur.
    public static func levels(_ m: ScanModel) -> [Level] {
        var hist = [Int: Float](), ceil = [(Float, Float, V2)]()
        let mesh = m.mesh
        for i in m.triangles.indices {
            let c = m.category[i], (n, a) = mesh.faceNormalArea(i), p = mesh.centroid(i)
            if c == Category.sol.rawValue && n.y > 0.8 { hist[Int((p.y / 0.05).rounded(.down)), default: 0] += a }
            if c == Category.plafond.rawValue { ceil.append((p.y, a, V2(p.x, p.z))) }
        }
        if hist.isEmpty { return [] }
        let bvh = BVH(positions: m.positions, triangles: m.triangles)
        var out = [Level]()
        var h = hist
        while let (k, _) = h.max(by: { $0.value + (h[$0.key + 1] ?? 0) < $1.value + (h[$1.key + 1] ?? 0) }) {
            let near = h.filter { abs($0.key - k) <= 4 }
            let a = near.values.reduce(0, +)
            if a < 2 { break }
            let y = near.reduce(Float(0)) { $0 + (Float($1.key) + 0.5) * 0.05 * $1.value } / a
            h = h.filter { abs($0.key - k) > 30 }   // 1,5 m entre deux niveaux
            let tops = ceil.filter { $0.0 > y + 1.7 && $0.0 < y + 4.5 }.sorted { $0.0 < $1.0 }
            let half = tops.reduce(Float(0)) { $0 + $1.1 } / 2
            var s: Float = 0, c: Float?
            for t in tops { s += t.1; if s >= half { c = t.0 - y; break } }
            out.append(Level(y: y, area: footprint(m, y: y, bvh), ceiling: c))
        }
        return out.sorted { $0.y < $1.y }
    }
    /// Aire intérieure : cases de 5 cm couvertes par un sol ou un meuble de ce niveau.
    private static func footprint(_ m: ScanModel, y: Float, _ bvh: BVH) -> Float {
        let ex: Set<UInt8> = [Category.toiture.rawValue, Category.terrain.rawValue, Category.vegetation.rawValue]
        var cells = Set<SIMD2<Int32>>()
        for i in m.triangles.indices where !ex.contains(m.category[i]) {
            let t = m.triangles[i], a = m.positions[Int(t.x)], b = m.positions[Int(t.y)], c = m.positions[Int(t.z)]
            let cy = (a.y + b.y + c.y) / 3
            guard cy > y - 0.12, cy < y + 1.3, normalize(cross(b - a, c - a)).y > 0.7 else { continue }
            if m.category[i] != Category.sol.rawValue && clearance(bvh, (a + b + c) / 3) < 0 { continue }
            Raster.fill(V2(a.x, a.z) * 20 + V2(20000, 20000), V2(b.x, b.z) * 20 + V2(20000, 20000), V2(c.x, c.z) * 20 + V2(20000, 20000), grow: 0, clip: (0, 0, 40000, 40000)) { x, z, _, _, _ in
                cells.insert(SIMD2(Int32(x), Int32(z)))
            }
        }
        return Float(cells.count) * 0.0025
    }
    /// Orientation dominante des murs, en radians dans ]-π/4, π/4].
    public static func mainAngle(_ m: ScanModel) -> Float {
        var s: Float = 0, c: Float = 0
        for i in m.triangles.indices where m.category[i] == Category.mur.rawValue {
            let (n, a) = m.mesh1(i)
            let t = atan2(n.z, n.x) * 4
            s += sin(t) * a; c += cos(t) * a
        }
        return s == 0 && c == 0 ? 0 : atan2(s, c) / 4
    }
}

extension ScanModel {
    @inline(__always) func mesh1(_ i: Int) -> (V3, Float) {
        let t = triangles[i], a = positions[Int(t.x)], b = positions[Int(t.y)], c = positions[Int(t.z)]
        let n = cross(b - a, c - a), l = length(n)
        return (l > 1e-12 ? n / l : V3(0, 1, 0), l * 0.5)
    }
    /// Aire cumulée par catégorie, en m².
    public func areaByCategory() -> [Category: Float] {
        var o = [Category: Float]()
        for i in triangles.indices { o[Category(rawValue: category[i]) ?? .autre, default: 0] += mesh1(i).1 }
        return o
    }
}
