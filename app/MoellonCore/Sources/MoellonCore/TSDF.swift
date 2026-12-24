import Foundation

/// Table de hachage à adressage ouvert : clé de bloc → indice. Bien plus rapide que `Dictionary` ici.
struct BlockMap {
    private var keys: [UInt64], vals: [Int32], mask: Int
    private(set) var count = 0
    private static let vide = UInt64.max

    init(capacity: Int = 1 << 14) {
        var c = 1024
        while c < capacity * 2 { c <<= 1 }
        keys = [UInt64](repeating: BlockMap.vide, count: c)
        vals = [Int32](repeating: -1, count: c)
        mask = c - 1
    }
    @inline(__always) static func key(_ b: SIMD3<Int32>) -> UInt64 {
        let o: Int32 = 1 << 20
        return UInt64(UInt32(bitPattern: b.x &+ o) & 0x1FFFFF)
            | UInt64(UInt32(bitPattern: b.y &+ o) & 0x1FFFFF) << 21
            | UInt64(UInt32(bitPattern: b.z &+ o) & 0x1FFFFF) << 42
    }
    @inline(__always) private static func hash(_ k: UInt64) -> Int {
        var h = k &* 0x9E3779B97F4A7C15
        h ^= h >> 32
        return Int(truncatingIfNeeded: h & 0x7FFFFFFF)
    }
    @inline(__always) func find(_ k: UInt64) -> Int32 {
        var i = BlockMap.hash(k) & mask
        while true {
            let q = keys[i]
            if q == k { return vals[i] }
            if q == BlockMap.vide { return -1 }
            i = (i + 1) & mask
        }
    }
    /// Insère la clé si absente ; renvoie (indice, nouveau).
    @inline(__always) mutating func insert(_ k: UInt64, _ v: Int32) -> (Int32, Bool) {
        if (count + 1) * 2 > keys.count { grow() }
        var i = BlockMap.hash(k) & mask
        while true {
            let q = keys[i]
            if q == k { return (vals[i], false) }
            if q == BlockMap.vide { keys[i] = k; vals[i] = v; count += 1; return (v, true) }
            i = (i + 1) & mask
        }
    }
    private mutating func grow() {
        let ok = keys, ov = vals
        keys = [UInt64](repeating: BlockMap.vide, count: ok.count * 2)
        vals = [Int32](repeating: -1, count: ok.count * 2)
        mask = keys.count - 1
        for j in 0..<ok.count where ok[j] != BlockMap.vide {
            var i = BlockMap.hash(ok[j]) & mask
            while keys[i] != BlockMap.vide { i = (i + 1) & mask }
            keys[i] = ok[j]; vals[i] = ov[j]
        }
    }
}

struct Voxel {
    var d: Int16 = 32767   // distance signée tronquée, normalisée
    var w: UInt16 = 0      // poids cumulé ×32
}

public struct FusionOptions: Sendable {
    public var voxel: Float
    public var maxDepth: Float
    public var minConfidence: UInt8
    public var maxBlocks: Int
    /// Poids cumulé minimal pour qu'un voxel participe à la surface.
    public var minWeight: Float
    public init(voxel: Float = 0.02, maxDepth: Float = 5, minConfidence: UInt8 = 1, maxBlocks: Int = 400_000, minWeight: Float = 0.45) {
        self.voxel = voxel; self.maxDepth = maxDepth; self.minConfidence = minConfidence
        self.maxBlocks = maxBlocks; self.minWeight = minWeight
    }
}

/// Fusion volumique des cartes de profondeur (TSDF en blocs de 8³ voxels, alloués à la demande).
public final class TSDFVolume: @unchecked Sendable {
    public let options: FusionOptions
    let voxel: Float, trunc: Float
    private var map = BlockMap()
    private(set) var coords: [SIMD3<Int32>] = []
    private var chunks: [UnsafeMutablePointer<Voxel>] = []
    private static let chunkBlocks = 512
    public private(set) var saturated = false

    public init(options: FusionOptions) {
        self.options = options
        voxel = options.voxel
        trunc = max(options.voxel * 3.5, 0.04)
    }
    deinit { for c in chunks { c.deallocate() } }

    public var blockCount: Int { coords.count }

    @inline(__always) private func block(_ i: Int) -> UnsafeMutablePointer<Voxel> {
        chunks[i / TSDFVolume.chunkBlocks] + (i % TSDFVolume.chunkBlocks) * 512
    }
    private func allocate(_ b: SIMD3<Int32>) {
        let k = BlockMap.key(b)
        if map.find(k) >= 0 { return }
        guard coords.count < options.maxBlocks else { saturated = true; return }
        let (_, new) = map.insert(k, Int32(coords.count))
        guard new else { return }
        if coords.count % TSDFVolume.chunkBlocks == 0 {
            let p = UnsafeMutablePointer<Voxel>.allocate(capacity: TSDFVolume.chunkBlocks * 512)
            p.initialize(repeating: Voxel(), count: TSDFVolume.chunkBlocks * 512)
            chunks.append(p)
        }
        coords.append(b)
    }

    public func integrate(_ depth: DepthMap, pose: M4, intrinsics full: Intrinsics) {
        let k = full.scaled(toWidth: depth.width, height: depth.height)
        let w = depth.width, h = depth.height
        let maxD = options.maxDepth, minC = options.minConfidence
        let bs = voxel * 8
        // 1. Blocs touchés par la surface observée.
        let step = trunc > bs ? bs * 0.5 : trunc
        let stride2 = max(1, Int((bs * 0.5) * k.fx / maxD))
        depth.z.withUnsafeBufferPointer { z in depth.confidence.withUnsafeBufferPointer { c in
            for v in stride(from: 0, to: h, by: min(2, stride2)) {
                for u in stride(from: 0, to: w, by: min(2, stride2)) {
                    let i = v * w + u, d = z[i]
                    guard d > 0.15, d < maxD, c[i] >= minC else { continue }
                    let ray = V3((Float(u) + 0.5 - k.cx) / k.fx, -(Float(v) + 0.5 - k.cy) / k.fy, -1)
                    var t = d - trunc
                    while t <= d + trunc + 1e-4 {
                        let p = pose.point(ray * t) / bs
                        allocate(SIMD3<Int32>(Int32(p.x.rounded(.down)), Int32(p.y.rounded(.down)), Int32(p.z.rounded(.down))))
                        t += step
                    }
                }
            }
        } }
        // 2. Mise à jour de tous les blocs dans le champ, y compris l'espace libre devant la surface
        //    (efface les passants et objets déplacés).
        let inv = pose.rigidInverse
        let n = coords.count
        let r = bs * 0.8661
        var visible = [Int32](); visible.reserveCapacity(4096)
        let hx = max(k.cx, Float(w) - k.cx) / k.fx, hy = max(k.cy, Float(h) - k.cy) / k.fy
        let nx = (1 + hx * hx).squareRoot(), ny = (1 + hy * hy).squareRoot()
        for i in 0..<n {
            let c = V3(Float(coords[i].x) + 0.5, Float(coords[i].y) + 0.5, Float(coords[i].z) + 0.5) * bs
            let q = inv.point(c), zc = -q.z
            if zc < -r || zc > maxD + r { continue }
            if abs(q.x) > zc * hx + r * nx || abs(q.y) > zc * hy + r * ny { continue }
            visible.append(Int32(i))
        }
        let vx = voxel, tr = trunc, invT = 1 / trunc
        let ex = inv.x * vx, ey = inv.y * vx, ez = inv.z * vx
        depth.z.withUnsafeBufferPointer { zb in depth.confidence.withUnsafeBufferPointer { cb in
            visible.withUnsafeBufferPointer { vis in
                let zp = zb.baseAddress!, cp = cb.baseAddress!, vp = vis.baseAddress
                guard let vp else { return }
                parallelRanges(vis.count, grain: 64) { a, b in
                    for q in a..<b {
                        let bi = Int(vp[q])
                        let bc = self.coords[bi], vox = self.block(bi)
                        let o = inv.point(V3(Float(bc.x * 8), Float(bc.y * 8), Float(bc.z * 8)) * vx)
                        for zz in 0..<8 { for yy in 0..<8 {
                            var p = o + ez * Float(zz) + ey * Float(yy)
                            let row = vox + (zz * 64 + yy * 8)
                            for xx in 0..<8 {
                                defer { p += ex }
                                let zc = -p.z
                                if zc < 0.1 { continue }
                                let iz = 1 / zc
                                let u = k.fx * p.x * iz + k.cx, v = k.cy - k.fy * p.y * iz
                                if u < 0 || v < 0 || u >= Float(w) || v >= Float(h) { continue }
                                let ui = Int(u), vi = Int(v), idx = vi * w + ui
                                var d = zp[idx]
                                let conf = cp[idx]
                                if d < 0.15 || d >= maxD || conf < minC { continue }
                                if d - zc < -tr * 1.5 { continue }
                                // Interpolation bilinéaire en 1/z (exacte sur un plan), sauf sur les arêtes.
                                let fu = u - 0.5, fv = v - 0.5
                                let u0 = Int(max(fu, 0)), v0 = Int(max(fv, 0))
                                if u0 + 1 < w && v0 + 1 < h {
                                    let j = v0 * w + u0
                                    let d00 = zp[j], d10 = zp[j + 1], d01 = zp[j + w], d11 = zp[j + w + 1]
                                    let lo = min(min(d00, d10), min(d01, d11)), hi = max(max(d00, d10), max(d01, d11))
                                    if lo > 0.15 && hi - lo < 0.06 * lo {
                                        let tu = min(max(fu - Float(u0), 0), 1), tv = min(max(fv - Float(v0), 0), 1)
                                        let aa = (1 / d00) * (1 - tu) + (1 / d10) * tu
                                        let bb = (1 / d01) * (1 - tu) + (1 / d11) * tu
                                        d = 1 / (aa * (1 - tv) + bb * tv)
                                    }
                                }
                                let sdf = d - zc
                                if sdf < -tr { continue }
                                let t = min(1, sdf * invT)
                                var wn: Float = (conf >= 2 ? 1 : 0.35) / (0.6 + 0.10 * d * d)
                                if t >= 1 { wn *= 0.25 } else if t < 0 { wn *= 1 + 0.6 * t }
                                let wi = max(1, wn * 32)
                                let old = row[xx], ow = Float(old.w)
                                let nw = ow + wi
                                let nd = (Float(old.d) * ow + t * 32767 * wi) / nw
                                row[xx].d = Int16(max(-32767, min(32767, nd)))
                                row[xx].w = UInt16(min(nw, 32 * 60))
                            }
                        } }
                    }
                }
            }
        } }
    }

    /// Extraction de la surface par « surface nets » : un sommet par cellule traversée, maillage propre et indexé.
    public func extract() -> Mesh {
        let n = coords.count
        guard n > 0 else { return Mesh() }
        let minW = UInt16(max(1, options.minWeight * 32))
        // Voisins (27) de chaque bloc.
        var nb = [Int32](repeating: -1, count: n * 27)
        nb.withUnsafeMutableBufferPointer { nbp in
            let o = SharedPtr(nbp.baseAddress!)
            parallelRanges(n, grain: 512) { a, b in
                for i in a..<b { for dz in -1...1 { for dy in -1...1 { for dx in -1...1 {
                    let c = self.coords[i] &+ SIMD3<Int32>(Int32(dx), Int32(dy), Int32(dz))
                    o[i * 27 + (dz + 1) * 9 + (dy + 1) * 3 + dx + 1] = self.map.find(BlockMap.key(c))
                } } } }
            }
        }
        var perBlock = [[V3]](repeating: [], count: n)
        var perLocal = [[UInt16]](repeating: [], count: n)
        let vx = voxel
        nb.withUnsafeBufferPointer { nbr in
            perBlock.withUnsafeMutableBufferPointer { pb in perLocal.withUnsafeMutableBufferPointer { pl in
                let outP = SharedPtr(pb.baseAddress!), outL = SharedPtr(pl.baseAddress!), nbp = nbr.baseAddress!
                parallelRanges(n, grain: 64) { a, b in
                    var s = [Voxel](repeating: Voxel(), count: 729)
                    for i in a..<b {
                        self.gather(i, nbp, &s)
                        var pts = [V3](), loc = [UInt16]()
                        let base = V3(Float(self.coords[i].x), Float(self.coords[i].y), Float(self.coords[i].z)) * 8
                        s.withUnsafeBufferPointer { s in
                            for z in 0..<8 { for y in 0..<8 { for x in 0..<8 {
                                let c0 = z * 81 + y * 9 + x
                                let ids = (c0, c0 + 1, c0 + 9, c0 + 10, c0 + 81, c0 + 82, c0 + 90, c0 + 91)
                                if s[ids.0].w < minW || s[ids.1].w < minW || s[ids.2].w < minW || s[ids.3].w < minW
                                    || s[ids.4].w < minW || s[ids.5].w < minW || s[ids.6].w < minW || s[ids.7].w < minW { continue }
                                let d = (Float(s[ids.0].d), Float(s[ids.1].d), Float(s[ids.2].d), Float(s[ids.3].d),
                                         Float(s[ids.4].d), Float(s[ids.5].d), Float(s[ids.6].d), Float(s[ids.7].d))
                                let neg = (d.0 < 0 ? 1 : 0) + (d.1 < 0 ? 1 : 0) + (d.2 < 0 ? 1 : 0) + (d.3 < 0 ? 1 : 0)
                                    + (d.4 < 0 ? 1 : 0) + (d.5 < 0 ? 1 : 0) + (d.6 < 0 ? 1 : 0) + (d.7 < 0 ? 1 : 0)
                                if neg == 0 || neg == 8 { continue }
                                var sum = V3(0, 0, 0), cnt: Float = 0
                                @inline(__always) func e(_ a: Float, _ b: Float, _ o: V3, _ ax: V3) {
                                    if (a < 0) != (b < 0) { sum += o + ax * (a / (a - b)); cnt += 1 }
                                }
                                let X = V3(1, 0, 0), Y = V3(0, 1, 0), Z = V3(0, 0, 1)
                                e(d.0, d.1, V3(0, 0, 0), X); e(d.2, d.3, V3(0, 1, 0), X); e(d.4, d.5, V3(0, 0, 1), X); e(d.6, d.7, V3(0, 1, 1), X)
                                e(d.0, d.2, V3(0, 0, 0), Y); e(d.1, d.3, V3(1, 0, 0), Y); e(d.4, d.6, V3(0, 0, 1), Y); e(d.5, d.7, V3(1, 0, 1), Y)
                                e(d.0, d.4, V3(0, 0, 0), Z); e(d.1, d.5, V3(1, 0, 0), Z); e(d.2, d.6, V3(0, 1, 0), Z); e(d.3, d.7, V3(1, 1, 0), Z)
                                pts.append((base + V3(Float(x), Float(y), Float(z)) + sum / cnt) * vx)
                                loc.append(UInt16(z * 64 + y * 8 + x))
                            } } }
                        }
                        outP[i] = pts; outL[i] = loc
                    }
                }
            } }
        }
        var offset = [Int32](repeating: 0, count: n + 1)
        for i in 0..<n { offset[i + 1] = offset[i] + Int32(perBlock[i].count) }
        var vid = [Int32](repeating: -1, count: n * 512)
        for i in 0..<n { for (j, l) in perLocal[i].enumerated() { vid[i * 512 + Int(l)] = offset[i] + Int32(j) } }
        let positions = perBlock.flatMap { $0 }
        perBlock = []; perLocal = []
        var perTri = [[Tri]](repeating: [], count: n)
        nb.withUnsafeBufferPointer { nbr in vid.withUnsafeBufferPointer { vidp in positions.withUnsafeBufferPointer { pos in
            perTri.withUnsafeMutableBufferPointer { pt in
                let out = SharedPtr(pt.baseAddress!), nbp = nbr.baseAddress!, vids = vidp.baseAddress!
                parallelRanges(n, grain: 64) { a, b in
                    var s = [Voxel](repeating: Voxel(), count: 729)
                    for i in a..<b {
                        self.gather(i, nbp, &s)
                        @inline(__always) func cell(_ x: Int, _ y: Int, _ z: Int) -> Int32 {
                            let bx = x < 0 ? 0 : 1, by = y < 0 ? 0 : 1, bz = z < 0 ? 0 : 1
                            let q = nbp[i * 27 + bz * 9 + by * 3 + bx]
                            if q < 0 { return -1 }
                            return vids[Int(q) * 512 + (z & 7) * 64 + (y & 7) * 8 + (x & 7)]
                        }
                        var tris = [Tri]()
                        @inline(__always) func quad(_ q0: Int32, _ q1: Int32, _ q2: Int32, _ q3: Int32, _ flip: Bool) {
                            if q0 < 0 || q1 < 0 || q2 < 0 || q3 < 0 { return }
                            let a = UInt32(q0), b = flip ? UInt32(q3) : UInt32(q1), c = UInt32(q2), d = flip ? UInt32(q1) : UInt32(q3)
                            let ac = pos[Int(a)] - pos[Int(c)], bd = pos[Int(b)] - pos[Int(d)]
                            if dot(ac, ac) <= dot(bd, bd) { tris.append(Tri(a, b, c)); tris.append(Tri(a, c, d)) }
                            else { tris.append(Tri(a, b, d)); tris.append(Tri(b, c, d)) }
                        }
                        for z in 0..<8 { for y in 0..<8 { for x in 0..<8 {
                            let c0 = z * 81 + y * 9 + x
                            let s0 = s[c0]
                            if s0.w < minW { continue }
                            let n0 = s0.d < 0
                            let sx = s[c0 + 1], sy = s[c0 + 9], sz = s[c0 + 81]
                            if sx.w >= minW && (sx.d < 0) != n0 {
                                quad(cell(x, y - 1, z - 1), cell(x, y, z - 1), cell(x, y, z), cell(x, y - 1, z), !n0)
                            }
                            if sy.w >= minW && (sy.d < 0) != n0 {
                                quad(cell(x - 1, y, z - 1), cell(x - 1, y, z), cell(x, y, z), cell(x, y, z - 1), !n0)
                            }
                            if sz.w >= minW && (sz.d < 0) != n0 {
                                quad(cell(x - 1, y - 1, z), cell(x, y - 1, z), cell(x, y, z), cell(x - 1, y, z), !n0)
                            }
                        } } }
                        out[i] = tris
                    }
                }
            }
        } } }
        return Mesh(positions: positions, triangles: perTri.flatMap { $0 })
    }

    /// Copie 9³ échantillons (le bloc et la première couche de ses voisins positifs).
    private func gather(_ i: Int, _ nb: UnsafePointer<Int32>, _ s: inout [Voxel]) {
        s.withUnsafeMutableBufferPointer { s in
            for bz in 0..<2 { for by in 0..<2 { for bx in 0..<2 {
                let q = nb[i * 27 + (bz + 1) * 9 + (by + 1) * 3 + bx + 1]
                let src = q >= 0 ? self.block(Int(q)) : nil
                let zr = bz == 0 ? 0..<8 : 8..<9, yr = by == 0 ? 0..<8 : 8..<9, xr = bx == 0 ? 0..<8 : 8..<9
                for z in zr { for y in yr { for x in xr {
                    s[z * 81 + y * 9 + x] = src.map { $0[(z & 7) * 64 + (y & 7) * 8 + (x & 7)] } ?? Voxel()
                } } }
            } } }
        }
    }
}
