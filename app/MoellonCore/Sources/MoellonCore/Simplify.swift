import Foundation

/// Quadrique d'erreur symétrique 4×4.
private struct Quadric {
    var a = SIMD4<Double>(0, 0, 0, 0)   // xx, xy, xz, xw
    var b = SIMD4<Double>(0, 0, 0, 0)   // yy, yz, yw, zz
    var c = SIMD2<Double>(0, 0)         // zw, ww
    init() {}
    init(plane n: SIMD3<Double>, _ d: Double, weight w: Double) {
        a = SIMD4(n.x * n.x, n.x * n.y, n.x * n.z, n.x * d) * w
        b = SIMD4(n.y * n.y, n.y * n.z, n.y * d, n.z * n.z) * w
        c = SIMD2(n.z * d, d * d) * w
    }
    @inline(__always) static func + (l: Quadric, r: Quadric) -> Quadric {
        var q = Quadric(); q.a = l.a + r.a; q.b = l.b + r.b; q.c = l.c + r.c; return q
    }
    @inline(__always) func error(_ v: SIMD3<Double>) -> Double {
        let x = v.x, y = v.y, z = v.z
        let s0 = a.x * x * x + 2 * a.y * x * y + 2 * a.z * x * z + 2 * a.w * x
        let s1 = b.x * y * y + 2 * b.y * y * z + 2 * b.z * y
        return s0 + s1 + b.w * z * z + 2 * c.x * z + c.y
    }
    @inline(__always) func optimum() -> SIMD3<Double>? {
        let m00 = a.x, m01 = a.y, m02 = a.z, m11 = b.x, m12 = b.y, m22 = b.w
        let c00 = m11 * m22 - m12 * m12, c01 = m02 * m12 - m01 * m22, c02 = m01 * m12 - m02 * m11
        let det = m00 * c00 + m01 * c01 + m02 * c02
        let scale = max(m00, max(m11, m22))
        guard abs(det) > 1e-4 * scale * scale * scale, scale > 0 else { return nil }
        let r = SIMD3(-a.w, -b.z, -c.x)
        let c11 = m00 * m22 - m02 * m02, c12 = m01 * m02 - m00 * m12, c22 = m00 * m11 - m01 * m01
        return SIMD3(c00 * r.x + c01 * r.y + c02 * r.z, c01 * r.x + c11 * r.y + c12 * r.z, c02 * r.x + c12 * r.y + c22 * r.z) / det
    }
}

extension Mesh {
    /// Simplification par contraction d'arêtes (erreur quadrique). Les grandes surfaces planes
    /// — murs, sols — perdent l'essentiel de leurs triangles, les détails sont gardés.
    /// - Parameters:
    ///   - maxError: écart maximal toléré, en mètres.
    ///   - maxEdge: longueur maximale d'arête ; chaque triangle doit tenir dans une photo pour être texturé.
    public mutating func simplify(targetTriangles: Int, maxError: Float = .greatestFiniteMagnitude, maxEdge: Float = .greatestFiniteMagnitude,
                                  progress: ((Double) throws -> Void)? = nil) rethrows {
        guard triangles.count > targetTriangles, targetTriangles > 0 else { return }
        let r = try collapse(targetTriangles, maxError, maxEdge, keepVertices: false, progress)
        positions = r.positions; normals = []; triangles = r.triangles
        compact()
    }

    /// Variante qui ne déplace aucun sommet et laisse les bords (donc les coutures de texture) intacts.
    /// Renvoie les triangles restants et leur indice d'origine.
    func simplifyTracked(targetTriangles: Int) -> [(Tri, Int32)] {
        let r = collapse(targetTriangles, .greatestFiniteMagnitude, .greatestFiniteMagnitude, keepVertices: true, nil)
        return Array(zip(r.triangles, r.faces))
    }

    private func collapse(_ targetTriangles: Int, _ maxError: Float, _ maxEdge: Float, keepVertices: Bool,
                          _ progress: ((Double) throws -> Void)?) rethrows -> (positions: [V3], triangles: [Tri], faces: [Int32]) {
        let start = triangles.count
        let nv = positions.count
        var tv = triangles
        var faceID = (0..<Int32(triangles.count)).map { $0 }
        var pos = positions.map { SIMD3<Double>(Double($0.x), Double($0.y), Double($0.z)) }
        var q = [Quadric](repeating: Quadric(), count: nv)
        var alive = [Bool](repeating: true, count: tv.count)
        var normal = [SIMD3<Double>](repeating: SIMD3(0, 0, 0), count: tv.count)
        let border = borderVertices()
        @inline(__always) func cr(_ a: SIMD3<Double>, _ b: SIMD3<Double>) -> SIMD3<Double> {
            SIMD3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)
        }
        @inline(__always) func dt(_ a: SIMD3<Double>, _ b: SIMD3<Double>) -> Double { a.x * b.x + a.y * b.y + a.z * b.z }
        for (i, t) in tv.enumerated() {
            let a = pos[Int(t.x)], n = cr(pos[Int(t.y)] - a, pos[Int(t.z)] - a), l = dt(n, n).squareRoot()
            if l < 1e-14 { continue }
            normal[i] = n / l
            let k = Quadric(plane: n / l, -dt(n / l, a), weight: 1)
            q[Int(t.x)] = q[Int(t.x)] + k; q[Int(t.y)] = q[Int(t.y)] + k; q[Int(t.z)] = q[Int(t.z)] + k
        }
        // Les bords ouverts sont tenus par des plans perpendiculaires.
        var edgeFace = [UInt64: Int32]()
        let be = borderEdges()
        for (a, b) in be { edgeFace[UInt64(a) << 32 | UInt64(b)] = -1 }
        for (i, t) in tv.enumerated() where border[Int(t.x)] || border[Int(t.y)] {
            for (a, b) in [(t.x, t.y), (t.y, t.z), (t.z, t.x)] where edgeFace[UInt64(a) << 32 | UInt64(b)] != nil {
                let e = pos[Int(b)] - pos[Int(a)]
                let n = cr(e, normal[i]), l = dt(n, n).squareRoot()
                if l < 1e-14 { continue }
                let k = Quadric(plane: n / l, -dt(n / l, pos[Int(a)]), weight: 4)
                q[Int(a)] = q[Int(a)] + k; q[Int(b)] = q[Int(b)] + k
            }
        }
        edgeFace = [:]

        var refStart = [Int32](repeating: 0, count: nv + 1), refs = [Int32]()
        func rebuildRefs() {
            for i in refStart.indices { refStart[i] = 0 }
            for t in tv { refStart[Int(t.x) + 1] += 1; refStart[Int(t.y) + 1] += 1; refStart[Int(t.z) + 1] += 1 }
            for i in 0..<nv { refStart[i + 1] += refStart[i] }
            var cur = refStart
            refs = [Int32](repeating: 0, count: tv.count * 3)
            for (i, t) in tv.enumerated() {
                for v in [t.x, t.y, t.z] { refs[Int(cur[Int(v)])] = Int32(i); cur[Int(v)] += 1 }
            }
        }
        let cap = Double(maxError) * Double(maxError)
        let edgeCap = Double(maxEdge)
        var count = tv.count
        var dirty = [Bool](repeating: false, count: nv)

        for iteration in 0..<60 {
            if count <= targetTriangles { break }
            // Compactage puis reconstruction des références à chaque passe.
            var w = 0
            for i in 0..<tv.count where alive[i] { tv[w] = tv[i]; normal[w] = normal[i]; faceID[w] = faceID[i]; w += 1 }
            tv.removeLast(tv.count - w); normal.removeLast(normal.count - w); faceID.removeLast(faceID.count - w)
            alive = [Bool](repeating: true, count: w)
            rebuildRefs()
            for i in 0..<nv { dirty[i] = false }
            let threshold = min(1e-9 * pow(Double(iteration) + 3, 7), cap)
            let before = count
            for i in 0..<tv.count {
                if count <= targetTriangles { break }
                if !alive[i] { continue }
                for j in 0..<3 {
                    let t = tv[i]
                    var a = Int(j == 0 ? t.x : j == 1 ? t.y : t.z), b = Int(j == 0 ? t.y : j == 1 ? t.z : t.x)
                    if dirty[a] || dirty[b] { continue }
                    let k = q[a] + q[b]
                    var p = (pos[a] + pos[b]) * 0.5
                    var err: Double
                    if keepVertices {
                        // Le sommet `a` survit à sa place ; un sommet de bord ne disparaît jamais.
                        if border[a] && border[b] { continue }
                        if border[b] || !border[a] && k.error(pos[b]) < k.error(pos[a]) { swap(&a, &b) }
                        p = pos[a]; err = k.error(p)
                    } else if border[a] != border[b] {
                        // Un sommet intérieur peut rejoindre un bord, jamais l'inverse.
                        if border[b] { swap(&a, &b) }
                        p = pos[a]; err = k.error(p)
                    } else if !border[a], let o = k.optimum(), dt(o - p, o - p) < 4 * dt(pos[a] - pos[b], pos[a] - pos[b]) {
                        p = o; err = k.error(o)
                    } else {
                        let ea = k.error(pos[a]), eb = k.error(pos[b]), em = k.error(p)
                        err = min(ea, min(eb, em))
                        if err == ea { p = pos[a] } else if err == eb { p = pos[b] }
                    }
                    err = abs(err)
                    if err > threshold { continue }
                    // Refuse les retournements et les triangles filiformes.
                    var shared = 0
                    @inline(__always) func flips(_ v: Int, _ other: Int) -> Bool {
                        for r in Int(refStart[v])..<Int(refStart[v + 1]) {
                            let f = Int(refs[r])
                            if !alive[f] { continue }
                            let g = tv[f]
                            let x = Int(g.x), y = Int(g.y), z = Int(g.z)
                            if x == other || y == other || z == other { shared += 1; continue }
                            let (m, n) = x == v ? (y, z) : y == v ? (z, x) : (x, y)
                            var d1 = pos[m] - p, d2 = pos[n] - p
                            let l1 = dt(d1, d1).squareRoot(), l2 = dt(d2, d2).squareRoot()
                            if l1 < 1e-12 || l2 < 1e-12 || l1 > edgeCap || l2 > edgeCap { return true }
                            d1 /= l1; d2 /= l2
                            if abs(dt(d1, d2)) > 0.9995 { return true }
                            let nn = cr(d1, d2), ln = dt(nn, nn).squareRoot()
                            if dt(nn, normal[f]) < 0.3 * ln { return true }
                        }
                        return false
                    }
                    if flips(a, b) || flips(b, a) { continue }
                    if shared > 4 { continue }
                    // Deux sommets de bord reliés par une arête intérieure : les réunir pincerait la surface.
                    if border[a] && border[b] && shared > 2 { continue }
                    // Condition de lien : évite de coller deux nappes entre elles.
                    var common = 0
                    for r in Int(refStart[a])..<Int(refStart[a + 1]) where alive[Int(refs[r])] {
                        let g = tv[Int(refs[r])]
                        for v in [g.x, g.y, g.z] where Int(v) != a && Int(v) != b {
                            for r2 in Int(refStart[b])..<Int(refStart[b + 1]) where alive[Int(refs[r2])] {
                                let h = tv[Int(refs[r2])]
                                if h.x == v || h.y == v || h.z == v { common += 1; break }
                            }
                        }
                    }
                    // Chaque voisin commun est vu deux fois autour d'une arête intérieure.
                    if common > (shared <= 2 ? 2 : 4) { continue }
                    pos[a] = p; q[a] = k
                    dirty[a] = true; dirty[b] = true
                    for v in [a, b] {
                        for r in Int(refStart[v])..<Int(refStart[v + 1]) {
                            let f = Int(refs[r])
                            if !alive[f] { continue }
                            var g = tv[f]
                            if v == b {
                                if g.x == UInt32(b) { g.x = UInt32(a) }
                                if g.y == UInt32(b) { g.y = UInt32(a) }
                                if g.z == UInt32(b) { g.z = UInt32(a) }
                            }
                            if g.x == g.y || g.y == g.z || g.x == g.z { alive[f] = false; count -= 1; continue }
                            tv[f] = g
                            let n = cr(pos[Int(g.y)] - pos[Int(g.x)], pos[Int(g.z)] - pos[Int(g.x)])
                            let l = dt(n, n).squareRoot()
                            if l > 1e-14 { normal[f] = n / l }
                            // Les sommets voisins gardent leur position mais leurs références ont bougé.
                            dirty[Int(g.x)] = true; dirty[Int(g.y)] = true; dirty[Int(g.z)] = true
                        }
                    }
                    break
                }
            }
            try progress?(1 - Double(count - targetTriangles) / Double(max(1, start - targetTriangles)))
            if threshold >= cap && Double(before - count) < Double(before) * 0.01 { break }
        }
        let rest = tv.indices.filter { alive[$0] }
        return (pos.map { V3(Float($0.x), Float($0.y), Float($0.z)) }, rest.map { tv[$0] }, rest.map { faceID[$0] })
    }
}
