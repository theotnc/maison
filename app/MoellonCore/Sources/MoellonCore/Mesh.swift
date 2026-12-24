import Foundation

public struct Mesh: Sendable {
    public var positions: [V3]
    public var normals: [V3]
    public var triangles: [Tri]
    public init(positions: [V3] = [], normals: [V3] = [], triangles: [Tri] = []) {
        self.positions = positions; self.normals = normals; self.triangles = triangles
    }
    public var bounds: Bounds { Bounds(positions) }

    public func faceNormalArea(_ i: Int) -> (V3, Float) {
        let t = triangles[i]
        let a = positions[Int(t.x)], b = positions[Int(t.y)], c = positions[Int(t.z)]
        let n = cross(b - a, c - a), l = length(n)
        return (l > 1e-12 ? n / l : V3(0, 1, 0), l * 0.5)
    }
    public func centroid(_ i: Int) -> V3 {
        let t = triangles[i]
        return (positions[Int(t.x)] + positions[Int(t.y)] + positions[Int(t.z)]) / 3
    }
    public var area: Float { triangles.indices.reduce(0) { $0 + faceNormalArea($1).1 } }

    /// Normales lissées, pondérées par l'aire.
    public mutating func computeNormals() {
        var n = [V3](repeating: V3(0, 0, 0), count: positions.count)
        for t in triangles {
            let a = positions[Int(t.x)], b = positions[Int(t.y)], c = positions[Int(t.z)]
            let f = cross(b - a, c - a)
            n[Int(t.x)] += f; n[Int(t.y)] += f; n[Int(t.z)] += f
        }
        for i in n.indices { let v = normalize(n[i]); n[i] = v == V3(0, 0, 0) ? V3(0, 1, 0) : v }
        normals = n
    }

    /// Retire les sommets inutilisés et les triangles dégénérés.
    public mutating func compact() {
        var remap = [Int32](repeating: -1, count: positions.count)
        var pos = [V3](), nor = [V3](), tris = [Tri]()
        tris.reserveCapacity(triangles.count)
        let hasN = normals.count == positions.count
        @inline(__always) func m(_ i: UInt32) -> UInt32 {
            if remap[Int(i)] < 0 {
                remap[Int(i)] = Int32(pos.count)
                pos.append(positions[Int(i)])
                if hasN { nor.append(normals[Int(i)]) }
            }
            return UInt32(remap[Int(i)])
        }
        for t in triangles where t.x != t.y && t.y != t.z && t.x != t.z {
            tris.append(Tri(m(t.x), m(t.y), m(t.z)))
        }
        positions = pos; normals = nor; triangles = tris
    }

    /// Composantes connexes : identifiant par triangle.
    public func components() -> (labels: [Int32], count: Int) {
        var uf = UnionFind(positions.count)
        for t in triangles { uf.union(Int(t.x), Int(t.y)); uf.union(Int(t.x), Int(t.z)) }
        var ids = [Int32](repeating: -1, count: positions.count)
        var n: Int32 = 0
        var out = [Int32](repeating: 0, count: triangles.count)
        for (i, t) in triangles.enumerated() {
            let r = uf.find(Int(t.x))
            if ids[r] < 0 { ids[r] = n; n += 1 }
            out[i] = ids[r]
        }
        return (out, Int(n))
    }

    /// Sépare les nappes collées : une arête partagée par plus de deux triangles, ou un sommet reliant
    /// deux surfaces distinctes, est dédoublé. Nécessaire à une simplification saine.
    public mutating func makeManifold() {
        let nt = triangles.count
        guard nt > 0 else { return }
        // Demi-arêtes triées : (min, max) puis sens.
        var he = [(UInt64, Int32)](); he.reserveCapacity(nt * 3)
        for (i, t) in triangles.enumerated() {
            for (k, (a, b)) in [(t.x, t.y), (t.y, t.z), (t.z, t.x)].enumerated() {
                he.append((UInt64(min(a, b)) << 33 | UInt64(max(a, b)) << 1 | (a < b ? 0 : 1), Int32(i * 3 + k)))
            }
        }
        he.sort { $0.0 != $1.0 ? $0.0 < $1.0 : $0.1 < $1.1 }
        // Coins de triangles réunis en éventails autour de chaque sommet.
        var uf = UnionFind(nt * 3)
        func join(_ p: Int32, _ q: Int32) {
            let f = Int(p) / 3, g = Int(q) / 3, k = Int(p) % 3, l = Int(q) % 3
            uf.union(f * 3 + k, g * 3 + (l + 1) % 3)
            uf.union(f * 3 + (k + 1) % 3, g * 3 + l)
        }
        var i = 0
        while i < he.count {
            var j = i, m = i
            while j < he.count && he[j].0 >> 1 == he[i].0 >> 1 { if he[j].0 & 1 == 0 { m = j + 1 }; j += 1 }
            var fw = Array(he[i..<m].map { $0.1 }), bw = Array(he[m..<j].map { $0.1 })
            if fw.count == 1 && bw.count == 1 { join(fw[0], bw[0]) }
            else {
                // Appariement qui garde les surfaces les plus lisses.
                while !fw.isEmpty && !bw.isEmpty {
                    var best = (0, 0, -Float.greatestFiniteMagnitude)
                    for (x, p) in fw.enumerated() { for (y, q) in bw.enumerated() {
                        let d = dot(faceNormalArea(Int(p) / 3).0, faceNormalArea(Int(q) / 3).0)
                        if d > best.2 { best = (x, y, d) }
                    } }
                    join(fw.remove(at: best.0), bw.remove(at: best.1))
                }
            }
            i = j
        }
        let hasN = normals.count == positions.count
        var owner = [Int32](repeating: -1, count: positions.count), dup = [Int: UInt32]()
        for f in 0..<nt {
            for k in 0..<3 {
                let c = f * 3 + k, r = uf.find(c), v = Int(triangles[f][k])
                if owner[v] < 0 { owner[v] = Int32(r) }
                if owner[v] == Int32(r) { continue }
                if let d = dup[r] { triangles[f][k] = d; continue }
                let d = UInt32(positions.count)
                positions.append(positions[v]); if hasN { normals.append(normals[v]) }
                dup[r] = d; triangles[f][k] = d
            }
        }
    }

    /// Supprime les îlots flottants : garde les morceaux assez étendus.
    public mutating func removeSmallComponents(minArea: Float, minExtent: Float) {
        let (lab, n) = components()
        guard n > 1 else { return }
        var area = [Float](repeating: 0, count: n), box = [Bounds](repeating: .empty, count: n)
        for i in triangles.indices {
            let l = Int(lab[i]), t = triangles[i]
            area[l] += faceNormalArea(i).1
            box[l].insert(positions[Int(t.x)]); box[l].insert(positions[Int(t.y)]); box[l].insert(positions[Int(t.z)])
        }
        let keep = (0..<n).map { area[$0] >= minArea && length(box[$0].size) >= minExtent }
        triangles = triangles.indices.filter { keep[Int(lab[$0])] }.map { triangles[$0] }
        compact()
    }

    /// Voisinage sommet → sommets, au format compact (début, liste).
    func vertexNeighbours() -> (start: [Int32], list: [UInt32]) {
        var deg = [Int32](repeating: 0, count: positions.count + 1)
        for t in triangles { deg[Int(t.x) + 1] += 2; deg[Int(t.y) + 1] += 2; deg[Int(t.z) + 1] += 2 }
        for i in 0..<positions.count { deg[i + 1] += deg[i] }
        var cur = deg, list = [UInt32](repeating: 0, count: Int(deg[positions.count]))
        @inline(__always) func add(_ a: UInt32, _ b: UInt32) { list[Int(cur[Int(a)])] = b; cur[Int(a)] += 1 }
        for t in triangles {
            add(t.x, t.y); add(t.x, t.z); add(t.y, t.z); add(t.y, t.x); add(t.z, t.x); add(t.z, t.y)
        }
        return (deg, list)
    }

    /// Lissage de Taubin (sans rétrécissement). Les bords ouverts restent en place.
    public mutating func smooth(iterations: Int, lambda: Float = 0.5, mu: Float = -0.53) {
        guard iterations > 0, !triangles.isEmpty else { return }
        let (start, list) = vertexNeighbours()
        let border = borderVertices()
        var src = positions, dst = positions
        for it in 0..<(iterations * 2) {
            let k = it % 2 == 0 ? lambda : mu
            src.withUnsafeBufferPointer { s in dst.withUnsafeMutableBufferPointer { d in
                let o = SharedPtr(d.baseAddress!)
                parallelRanges(s.count, grain: 8192) { a, b in
                    for i in a..<b {
                        let p = s[i], x = Int(start[i]), y = Int(start[i + 1])
                        if border[i] || x == y { o[i] = p; continue }
                        var m = V3(0, 0, 0)
                        for j in x..<y { m += s[Int(list[j])] }
                        o[i] = p + (m / Float(y - x) - p) * k
                    }
                }
            } }
            swap(&src, &dst)
        }
        positions = src
    }

    /// Arêtes de bord orientées (a → b) : chacune n'appartient qu'à un seul triangle.
    func borderEdges() -> [(UInt32, UInt32)] {
        var keys = [UInt64](); keys.reserveCapacity(triangles.count * 3)
        for t in triangles {
            for (a, b) in [(t.x, t.y), (t.y, t.z), (t.z, t.x)] {
                keys.append(UInt64(min(a, b)) << 33 | UInt64(max(a, b)) << 1 | (a < b ? 0 : 1))
            }
        }
        keys.sort()
        var out = [(UInt32, UInt32)]()
        var i = 0
        while i < keys.count {
            var j = i + 1
            while j < keys.count && keys[j] >> 1 == keys[i] >> 1 { j += 1 }
            if j - i == 1 {
                let lo = UInt32(keys[i] >> 33), hi = UInt32(keys[i] >> 1 & 0xFFFFFFFF)
                out.append(keys[i] & 1 == 0 ? (lo, hi) : (hi, lo))
            }
            i = j
        }
        return out
    }
    func borderVertices() -> [Bool] {
        var b = [Bool](repeating: false, count: positions.count)
        for (x, y) in borderEdges() { b[Int(x)] = true; b[Int(y)] = true }
        return b
    }

    /// Bouche les petits trous (contours fermés dont le périmètre ne dépasse pas `maxPerimeter`).
    @discardableResult
    public mutating func fillHoles(maxPerimeter: Float) -> Int {
        guard maxPerimeter > 0 else { return 0 }
        var next = [UInt32: UInt32](), ambiguous = Set<UInt32>()
        for (a, b) in borderEdges() {
            if next[a] != nil { ambiguous.insert(a) }
            next[a] = b
        }
        var seen = Set<UInt32>(), filled = 0
        for s in next.keys.sorted() where !seen.contains(s) && !ambiguous.contains(s) {
            var loop = [s], cur = s, ok = false, per: Float = 0
            while let n = next[cur] {
                per += length(positions[Int(n)] - positions[Int(cur)])
                if n == s { ok = true; break }
                if ambiguous.contains(n) || seen.contains(n) || per > maxPerimeter || loop.count > 400 { break }
                loop.append(n); cur = n
            }
            seen.formUnion(loop)
            guard ok, loop.count >= 3, per <= maxPerimeter else { continue }
            filled += 1
            // Le bord tourne dans le sens du triangle existant : le bouchon tourne à l'envers.
            if loop.count == 3 { triangles.append(Tri(loop[0], loop[2], loop[1])); continue }
            let c = loop.reduce(V3(0, 0, 0)) { $0 + positions[Int($1)] } / Float(loop.count)
            let ci = UInt32(positions.count)
            positions.append(c)
            if !normals.isEmpty { normals.append(V3(0, 1, 0)) }
            for i in loop.indices { triangles.append(Tri(loop[(i + 1) % loop.count], loop[i], ci)) }
        }
        return filled
    }
}

extension Mesh {
    /// Écart médian entre cette surface et `other`, mesuré là où les deux existent.
    public func gap(to other: Mesh) -> Float? {
        guard !positions.isEmpty, !other.triangles.isEmpty else { return nil }
        let b = BVH(positions: other.positions, triangles: other.triangles)
        var d = stride(from: 0, to: positions.count, by: max(1, positions.count / 4000)).map { b.distance(to: positions[$0], maxDistance: 1) }
        d.sort()
        return d[d.count / 2]
    }
    /// Ajoute les parties de `other` situées à plus de `tolerance` de cette surface.
    public mutating func complete(with other: Mesh, tolerance: Float = 0.12) {
        guard !triangles.isEmpty, !other.triangles.isEmpty else { return }
        let bvh = BVH(positions: positions, triangles: triangles)
        var far = [Bool](repeating: false, count: other.positions.count)
        far.withUnsafeMutableBufferPointer { b in
            let o = SharedPtr(b.baseAddress!)
            parallelRanges(other.positions.count, grain: 512) { s, e in
                for i in s..<e { o[i] = bvh.distance(to: other.positions[i], maxDistance: tolerance * 1.01) > tolerance }
            }
        }
        var add = Mesh(positions: other.positions, triangles: other.triangles.filter { far[Int($0.x)] && far[Int($0.y)] && far[Int($0.z)] })
        add.compact()
        add.removeSmallComponents(minArea: 0.5, minExtent: 0.8)
        let base = UInt32(positions.count)
        positions += add.positions
        if !normals.isEmpty { normals += [V3](repeating: V3(0, 1, 0), count: add.positions.count) }
        triangles += add.triangles.map { Tri($0.x + base, $0.y + base, $0.z + base) }
    }
}

public struct UnionFind {
    private var p: [Int32]
    public init(_ n: Int) { p = (0..<Int32(n)).map { $0 } }
    public mutating func find(_ i: Int) -> Int {
        var r = i
        while Int(p[r]) != r { p[r] = p[Int(p[r])]; r = Int(p[r]) }
        return r
    }
    public mutating func union(_ a: Int, _ b: Int) {
        let x = find(a), y = find(b)
        if x != y { p[max(x, y)] = Int32(min(x, y)) }
    }
}
