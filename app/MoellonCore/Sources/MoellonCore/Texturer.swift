import Foundation

public struct TextureOptions: Sendable {
    public var pageSize: Int
    public var maxPages: Int
    /// Densité visée, en pixels par mètre.
    public var texelsPerMeter: Float
    public var imageDimension: Int
    public init(pageSize: Int = 4096, maxPages: Int = 6, texelsPerMeter: Float = 500, imageDimension: Int = 1920) {
        self.pageSize = pageSize; self.maxPages = maxPages; self.texelsPerMeter = texelsPerMeter; self.imageDimension = imageDimension
    }
}

/// Texturage par projection des photos : chaque triangle reçoit la meilleure vue, les vues voisines
/// sont regroupées en îlots, puis exposition et raccords de couleur sont harmonisés.
public final class Texturer: @unchecked Sendable {
    private static let K = 5
    private struct Cam {
        let inv: M4, k: Intrinsics
        @inline(__always) func project(_ p: V3) -> V3 {
            let q = inv.point(p), z = -q.z, iz = z > 1e-6 ? 1 / z : 0
            return V3(k.fx * q.x * iz + k.cx, k.cy - k.fy * q.y * iz, z)
        }
    }
    private struct Chart {
        var frame: Int32
        var faces: [Int32]
        var lo: V2, hi: V2
        var scale: Float
        var x = 0, y = 0, w = 0, h = 0, page = 0
    }

    let mesh: Mesh, source: FrameSource, options: TextureOptions, progress: Progression
    private let cams: [Cam]
    private let usable: [Int]
    public private(set) var texturedFraction: Double = 0

    public init(mesh: Mesh, source: FrameSource, options: TextureOptions, progress: Progression = Progression()) {
        var m = mesh
        if m.normals.count != m.positions.count { m.computeNormals() }
        self.mesh = m; self.source = source; self.options = options; self.progress = progress
        cams = source.frames.map { f in
            // Tout le calcul se fait à la résolution de travail des photos.
            let s = min(1, Float(options.imageDimension) / Float(max(f.intrinsics.width, f.intrinsics.height)))
            let w = max(1, Int((Float(f.intrinsics.width) * s).rounded())), h = max(1, Int((Float(f.intrinsics.height) * s).rounded()))
            return Cam(inv: f.pose.rigidInverse, k: f.intrinsics.scaled(toWidth: w, height: h))
        }
        usable = source.frames.indices.filter { source.frames[$0].usable }
    }

    /// Renvoie le modèle (sans textures encodées) et les pages de l'atlas.
    public func run() throws -> (ScanModel, [ImageRGBA]) {
        let nf = mesh.triangles.count
        guard nf > 0 else { return (ScanModel(), []) }
        var labels = [Int32](repeating: -1, count: nf * Texturer.K)
        var scores = [Float](repeating: 0, count: nf * Texturer.K)
        var samples = [SIMD3<Float>](repeating: V3(0, 0, 0), count: nf * Texturer.K)
        try rankViews(&labels, &scores, &samples)
        let gains = solveGains(labels, samples)
        let face = chooseViews(labels, scores, samples, gains)
        var charts = buildCharts(face)
        let unseen = face.indices.filter { face[$0] < 0 }
        texturedFraction = 1 - Double(unseen.count) / Double(nf)
        let (pages, side, flat) = pack(&charts, unseen: unseen.count)
        return try bake(charts, gains: gains, unseen: unseen, pages: pages, side: side, flat: flat)
    }

    // MARK: 1. Visibilité et classement des vues

    private func rankViews(_ labels: inout [Int32], _ scores: inout [Float], _ samples: inout [V3]) throws {
        let nf = mesh.triangles.count, nv = mesh.positions.count, K = Texturer.K
        let batch = max(2, min(8, ProcessInfo.processInfo.activeProcessorCount))
        let cap = options.texelsPerMeter * 1.3
        let positions = mesh.positions, tris = mesh.triangles
        var done = 0
        for start in stride(from: 0, to: usable.count, by: batch) {
            let ids = Array(usable[start..<min(usable.count, start + batch)])
            var res = [([Int32], [Float], [V3])](repeating: ([], [], []), count: ids.count)
            res.withUnsafeMutableBufferPointer { rp in
                let out = SharedPtr(rp.baseAddress!)
                parallelRanges(ids.count, grain: 1) { a, _ in
                    let fi = ids[a], cam = self.cams[fi], frame = self.source.frames[fi]
                    guard let small = self.source.color(fi, maxDimension: 480) else { return }
                    let depth = self.source.depth(fi)
                    let W = Float(cam.k.width), H = Float(cam.k.height)
                    // Tampon de profondeur du maillage vu par cette photo.
                    let zw = 400, zh = max(1, Int((400 * H / W).rounded()))
                    let kx = Float(zw) / W, ky = Float(zh) / H
                    var zbuf = [Float](repeating: .greatestFiniteMagnitude, count: zw * zh)
                    var proj = [V3](repeating: V3(0, 0, 0), count: nv)
                    for i in 0..<nv { proj[i] = cam.project(positions[i]) }
                    zbuf.withUnsafeMutableBufferPointer { z in
                        for t in tris {
                            let p = proj[Int(t.x)], q = proj[Int(t.y)], r = proj[Int(t.z)]
                            if p.z < 0.08 || q.z < 0.08 || r.z < 0.08 { continue }
                            let s = V3(kx, ky, 1)
                            Raster.depth(p * s, q * s, r * s, z.baseAddress!, zw, zh)
                        }
                    }
                    var ff = [Int32](), fs = [Float](), fc = [V3]()
                    let mx = W * 0.012, my = H * 0.012, sharp = max(0.05, frame.sharpness)
                    let sx = Float(small.width) / W, sy = Float(small.height) / H
                    small.px.withUnsafeBufferPointer { sp in
                        for i in 0..<nf {
                            let t = tris[i]
                            let p = proj[Int(t.x)], q = proj[Int(t.y)], r = proj[Int(t.z)]
                            if p.z < 0.15 || q.z < 0.15 || r.z < 0.15 { continue }
                            if p.x < mx || q.x < mx || r.x < mx || p.y < my || q.y < my || r.y < my { continue }
                            if p.x > W - mx || q.x > W - mx || r.x > W - mx || p.y > H - my || q.y > H - my || r.y > H - my { continue }
                            // Face visible : tourne dans le sens horaire à l'écran (axe y vers le bas).
                            let ap = (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)
                            if ap >= -1e-6 { continue }
                            let c = (p + q + r) / 3
                            let n = cross(positions[Int(t.y)] - positions[Int(t.x)], positions[Int(t.z)] - positions[Int(t.x)])
                            let am = length(n) * 0.5
                            if am < 1e-10 { continue }
                            let rho = cam.k.fx / c.z                    // px/m face à la caméra
                            let cosT = min(1, -ap * 0.5 / (am * rho * rho))
                            if cosT < 0.12 { continue }
                            // Occultation par le maillage, testée en 4 points.
                            let tol = 0.02 + 0.012 * c.z / max(cosT, 0.25)
                            @inline(__always) func hidden(_ v: V3) -> Bool {
                                let m = c + (v - c) * 0.75
                                let x = min(zw - 1, max(0, Int(m.x * kx))), y = min(zh - 1, max(0, Int(m.y * ky)))
                                return m.z > zbuf[y * zw + x] + tol
                            }
                            if hidden(c) || hidden(p) || hidden(q) || hidden(r) { continue }
                            // Objet de passage vu par le LiDAR devant la surface.
                            if let d = depth {
                                let x = min(d.width - 1, Int(c.x / W * Float(d.width))), y = min(d.height - 1, Int(c.y / H * Float(d.height)))
                                let m = d.z[y * d.width + x]
                                if m > 0.1, d.confidence[y * d.width + x] >= 1, m < c.z - (0.10 + 0.04 * c.z) { continue }
                            }
                            let ex = 2 * c.x / W - 1, ey = 2 * c.y / H - 1
                            let dens = min(rho, cap) / cap
                            let score = dens * dens * cosT * sharp * (1 - 0.35 * (ex * ex + ey * ey) * 0.5)
                            ff.append(Int32(i)); fs.append(score)
                            fc.append(ImageRGBA.sample(sp.baseAddress!, small.width, small.height, c.x * sx, c.y * sy))
                        }
                    }
                    out[a] = (ff, fs, fc)
                }
            }
            for (a, r) in res.enumerated() {
                let l = Int32(ids[a])
                for j in r.0.indices {
                    let b = Int(r.0[j]) * K, s = r.1[j]
                    if s <= scores[b + K - 1] { continue }
                    var k = K - 1
                    while k > 0 && scores[b + k - 1] < s {
                        scores[b + k] = scores[b + k - 1]; labels[b + k] = labels[b + k - 1]; samples[b + k] = samples[b + k - 1]; k -= 1
                    }
                    scores[b + k] = s; labels[b + k] = l; samples[b + k] = r.2[j]
                }
            }
            done += ids.count
            try progress.update(0.5 * Double(done) / Double(max(1, usable.count)))
        }
    }

    // MARK: 2. Exposition

    /// Gain logarithmique par photo et par canal, à partir des surfaces vues plusieurs fois.
    private func solveGains(_ labels: [Int32], _ samples: [V3]) -> [V3] {
        let n = source.frames.count, K = Texturer.K
        var pairs = [UInt64: (V3, Float)]()
        let step = max(1, mesh.triangles.count / 60_000)
        @inline(__always) func lg(_ c: V3) -> V3 { V3(log(c.x + 6), log(c.y + 6), log(c.z + 6)) }
        for f in stride(from: 0, to: mesh.triangles.count, by: step) {
            for a in 0..<(K - 1) {
                let la = labels[f * K + a]; if la < 0 { break }
                for b in (a + 1)..<K {
                    let lb = labels[f * K + b]; if lb < 0 { break }
                    let ca = samples[f * K + a], cb = samples[f * K + b]
                    if ca.max() > 248 || cb.max() > 248 { continue }
                    let d = lg(ca) - lg(cb)
                    if abs(d.x) + abs(d.y) + abs(d.z) > 2.4 { continue }
                    let (x, y, s) = la < lb ? (la, lb, Float(1)) : (lb, la, Float(-1))
                    let k = UInt64(x) << 32 | UInt64(y)
                    let o = pairs[k] ?? (V3(0, 0, 0), 0)
                    pairs[k] = (o.0 + d * s, o.1 + 1)
                }
            }
        }
        var adj = [[(Int, V3, Float)]](repeating: [], count: n)
        for (k, v) in pairs where v.1 >= 6 {
            let a = Int(k >> 32), b = Int(k & 0xFFFFFFFF), m = v.0 / v.1, w = min(v.1, 400)
            adj[a].append((b, -m, w)); adj[b].append((a, m, w))
        }
        var g = [V3](repeating: V3(0, 0, 0), count: n)
        for _ in 0..<150 {
            for i in 0..<n where !adj[i].isEmpty {
                var s = V3(0, 0, 0), w: Float = 0
                for (j, d, q) in adj[i] { s += (g[j] + d) * q; w += q }
                g[i] = s / (w * 1.01)
            }
        }
        let used = g.indices.filter { !adj[$0].isEmpty }
        if !used.isEmpty {
            let mean = used.reduce(V3(0, 0, 0)) { $0 + g[$1] } / Float(used.count)
            for i in used { g[i] = pointwiseMax(V3(repeating: -0.8), pointwiseMin(V3(repeating: 0.8), g[i] - mean)) }
        }
        return g.map { V3(exp($0.x), exp($0.y), exp($0.z)) }
    }

    // MARK: 3. Choix d'une vue par triangle

    private func faceNeighbours() -> [Int32] {
        let t = mesh.triangles
        var e = [(UInt64, Int32)](); e.reserveCapacity(t.count * 3)
        for (i, f) in t.enumerated() {
            for (k, (a, b)) in [(f.x, f.y), (f.y, f.z), (f.z, f.x)].enumerated() {
                e.append((UInt64(min(a, b)) << 32 | UInt64(max(a, b)), Int32(i * 3 + k)))
            }
        }
        e.sort { $0.0 < $1.0 }
        var nb = [Int32](repeating: -1, count: t.count * 3)
        var i = 0
        while i < e.count {
            var j = i + 1
            while j < e.count && e[j].0 == e[i].0 { j += 1 }
            if j - i == 2 { nb[Int(e[i].1)] = e[i + 1].1 / 3; nb[Int(e[i + 1].1)] = e[i].1 / 3 }
            i = j
        }
        return nb
    }
    private lazy var neighbours = faceNeighbours()

    private func chooseViews(_ labels: [Int32], _ scores: [Float], _ samples: [V3], _ gains: [V3]) -> [Int32] {
        let nf = mesh.triangles.count, K = Texturer.K, nb = neighbours
        // Coût propre : qualité relative + écart à la couleur médiane des vues (reflets, passants).
        var cost = [Float](repeating: 9, count: nf * K)
        for f in 0..<nf {
            let best = scores[f * K]
            if best <= 0 { continue }
            var n = 0
            while n < K && labels[f * K + n] >= 0 { n += 1 }
            var cols = [V3](); for j in 0..<n { cols.append(samples[f * K + j] * gains[Int(labels[f * K + j])]) }
            var med = V3(0, 0, 0)
            if n >= 3 { for c in 0..<3 { med[c] = cols.map { $0[c] }.sorted()[n / 2] } }
            for j in 0..<n {
                var c = 1 - scores[f * K + j] / best
                if n >= 3 { let d = cols[j] - med; c += min(1.2, max(0, length(d) - 25) / 60) }
                cost[f * K + j] = c
            }
        }
        var cur = [Int32](repeating: -1, count: nf)
        for f in 0..<nf where labels[f * K] >= 0 {
            var b = 0
            for j in 1..<K where labels[f * K + j] >= 0 && cost[f * K + j] < cost[f * K + b] { b = j }
            cur[f] = labels[f * K + b]
        }
        let lambda: Float = 0.32
        for it in 0..<14 {
            var changed = 0
            for i in 0..<nf {
                let f = it % 2 == 0 ? i : nf - 1 - i
                if cur[f] < 0 { continue }
                var bl = cur[f], bc = Float.greatestFiniteMagnitude
                for j in 0..<K {
                    let l = labels[f * K + j]; if l < 0 { break }
                    var c = cost[f * K + j]
                    for e in 0..<3 { let o = nb[f * 3 + e]; if o >= 0 && cur[Int(o)] != l { c += lambda } }
                    if c < bc { bc = c; bl = l }
                }
                if bl != cur[f] { cur[f] = bl; changed += 1 }
            }
            if changed * 2000 < nf { break }
        }
        return cur
    }

    // MARK: 4. Îlots et rangement

    private func buildCharts(_ face: [Int32]) -> [Chart] {
        let nb = neighbours, nf = face.count
        var id = [Int32](repeating: -1, count: nf), charts = [Chart]()
        var stack = [Int32]()
        let maxFaces = 200_000
        for s in 0..<nf where face[s] >= 0 && id[s] < 0 {
            let l = face[s], c = Int32(charts.count), cam = cams[Int(l)]
            var ch = Chart(frame: l, faces: [], lo: V2(1e9, 1e9), hi: V2(-1e9, -1e9), scale: 1)
            var ap: Float = 0, am: Float = 0
            stack.append(Int32(s)); id[s] = c
            while let f = stack.popLast() {
                ch.faces.append(f)
                let t = mesh.triangles[Int(f)]
                var q = [V2]()
                for v in [t.x, t.y, t.z] {
                    let p = cam.project(mesh.positions[Int(v)]), u = V2(p.x, p.y)
                    ch.lo = pointwiseMin(ch.lo, u); ch.hi = pointwiseMax(ch.hi, u); q.append(u)
                }
                ap += abs((q[1].x - q[0].x) * (q[2].y - q[0].y) - (q[1].y - q[0].y) * (q[2].x - q[0].x)) * 0.5
                am += mesh.faceNormalArea(Int(f)).1
                if ch.faces.count > maxFaces { continue }
                for e in 0..<3 {
                    let o = nb[Int(f) * 3 + e]
                    if o >= 0 && id[Int(o)] < 0 && face[Int(o)] == l { id[Int(o)] = c; stack.append(o) }
                }
            }
            let rho = (ap / max(am, 1e-9)).squareRoot()
            ch.scale = min(1, options.texelsPerMeter / max(rho, 1))
            charts.append(ch)
        }
        return charts
    }

    private static let pad = 3
    private static let cell = 5

    private func pack(_ charts: inout [Chart], unseen: Int) -> (pages: Int, side: Int, flat: (Int, Int, Int, Int)?) {
        let pad = Texturer.pad
        // Bloc des triangles jamais photographiés : une petite case unie chacun.
        let perRow = 200, flatW = perRow * Texturer.cell, flatH = ((unseen + perRow - 1) / perRow) * Texturer.cell
        func size(_ c: Chart, _ g: Float) -> (Int, Int) {
            let s = (c.hi - c.lo) * c.scale * g
            return (Int(s.x.rounded(.up)) + 2 * pad + 1, Int(s.y.rounded(.up)) + 2 * pad + 1)
        }
        func total(_ g: Float) -> Double { charts.reduce(Double(flatW * flatH)) { let (w, h) = size($1, g); return $0 + Double(w * h) } }
        let full = options.pageSize, capacity = Double(full * full * options.maxPages) * 0.86
        var g: Float = 1
        while total(g) > capacity && g > 0.02 { g *= 0.96 }
        while true {
            // Une seule page suffit ? Prendre la plus petite taille utile.
            var side = full
            if total(g) < Double(full * full / 4) * 0.80 { side = full / 2 }
            let items = charts.indices.map { (i: $0, s: size(charts[$0], g)) }.sorted { $0.s.1 != $1.s.1 ? $0.s.1 > $1.s.1 : $0.i < $1.i }
            var sky: [Skyline] = []
            var ok = true
            var flatPos: (Int, Int, Int, Int)?
            func place(_ w: Int, _ h: Int) -> (Int, Int, Int)? {
                for p in sky.indices { if let (x, y) = sky[p].insert(w, h) { return (p, x, y) } }
                guard sky.count < options.maxPages, w <= side, h <= side else { return nil }
                sky.append(Skyline(side: side))
                guard let (x, y) = sky[sky.count - 1].insert(w, h) else { return nil }
                return (sky.count - 1, x, y)
            }
            for (i, s) in items {
                guard let (p, x, y) = place(s.0, s.1) else { ok = false; break }
                charts[i].page = p; charts[i].x = x; charts[i].y = y; charts[i].w = s.0; charts[i].h = s.1
            }
            if ok, unseen > 0 {
                // Découpé en tranches si nécessaire serait rare : une page de 4096 contient 650 000 cases.
                if let (p, x, y) = place(flatW, min(flatH, side)) { flatPos = (p, x, y, perRow) } else { ok = false }
            }
            if ok || g < 0.02 {
                for i in charts.indices { charts[i].scale *= g }
                return (max(1, sky.count), side, flatPos)
            }
            g *= 0.94
        }
    }

    // MARK: 5. Écriture des textures

    private func bake(_ charts: [Chart], gains: [V3], unseen: [Int], pages: Int, side: Int,
                      flat: (Int, Int, Int, Int)?) throws -> (ScanModel, [ImageRGBA]) {
        let pad = Texturer.pad, tris = mesh.triangles, positions = mesh.positions
        var model = ScanModel()
        let nfOut = charts.reduce(0) { $0 + $1.faces.count } + unseen.count
        model.triangles.reserveCapacity(nfOut); model.page.reserveCapacity(nfOut)
        // Dédoublement des sommets par îlot.
        var stamp = [Int32](repeating: -1, count: positions.count), index = [UInt32](repeating: 0, count: positions.count)
        var orig = [UInt32](), vframe = [Int32](), img = [V2]()
        var triStart = [Int](), vStart = [Int](), faceOrder = [Int32]()
        for (ci, c) in charts.enumerated() {
            triStart.append(model.triangles.count); vStart.append(orig.count)
            let cam = cams[Int(c.frame)]
            func v(_ i: UInt32) -> UInt32 {
                let k = Int(i)
                if stamp[k] != Int32(ci) {
                    stamp[k] = Int32(ci); index[k] = UInt32(orig.count)
                    let p = cam.project(positions[k])
                    orig.append(i); vframe.append(c.frame); img.append(V2(p.x, p.y))
                    let ux = Float(c.x + pad) + (p.x - c.lo.x) * c.scale, uy = Float(c.y + pad) + (p.y - c.lo.y) * c.scale
                    model.uvs.append(V2(ux, uy) / Float(side))
                }
                return index[k]
            }
            for f in c.faces {
                let t = tris[Int(f)]
                model.triangles.append(Tri(v(t.x), v(t.y), v(t.z))); model.page.append(UInt16(c.page)); faceOrder.append(f)
            }
        }
        triStart.append(model.triangles.count); vStart.append(orig.count)
        let nSeen = orig.count

        // Couleur de chaque sommet dans sa photo, par petites images.
        var byFrame = [Int32: [Int]]()
        for (i, c) in charts.enumerated() { byFrame[c.frame, default: []].append(i) }
        let frames = byFrame.keys.sorted()
        var vcol = [V3](repeating: V3(0, 0, 0), count: nSeen)
        vcol.withUnsafeMutableBufferPointer { vp in
            guard let base = vp.baseAddress else { return }
            let out = SharedPtr(base)
            parallelRanges(frames.count, grain: 1) { a, _ in
                let f = frames[a], cam = self.cams[Int(f)]
                guard let im = self.source.color(Int(f), maxDimension: 720) else { return }
                let sx = Float(im.width) / Float(cam.k.width), sy = Float(im.height) / Float(cam.k.height), g = gains[Int(f)]
                for ci in byFrame[f]! { for i in vStart[ci]..<vStart[ci + 1] {
                    let q = img[i]
                    var s = V3(0, 0, 0)
                    for d in [V2(0, 0), V2(1.2, 0), V2(-1.2, 0), V2(0, 1.2), V2(0, -1.2)] { s += im.sample(q.x * sx + d.x, q.y * sy + d.y) }
                    out[i] = s / 5 * g
                } }
            }
        }
        try progress.update(0.62)
        // Raccords : aux coutures, chaque îlot est tiré vers la moyenne, puis la correction se diffuse.
        var sum = [V3](repeating: V3(0, 0, 0), count: positions.count), cnt = [Float](repeating: 0, count: positions.count)
        for i in 0..<nSeen { sum[Int(orig[i])] += vcol[i]; cnt[Int(orig[i])] += 1 }
        var off = [V3](repeating: V3(0, 0, 0), count: nSeen), fixed = [Bool](repeating: false, count: nSeen)
        for i in 0..<nSeen where cnt[Int(orig[i])] > 1 {
            let d = sum[Int(orig[i])] / cnt[Int(orig[i])] - vcol[i]
            // Écart trop fort : ce n'est pas une différence d'exposition mais un bord d'objet mal aligné.
            if abs(d.x) + abs(d.y) + abs(d.z) > 75 { continue }
            off[i] = d; fixed[i] = true
        }
        var acc = [V3](repeating: V3(0, 0, 0), count: nSeen), deg = [Float](repeating: 0, count: nSeen)
        for _ in 0..<60 {
            for i in 0..<nSeen { acc[i] = V3(0, 0, 0); deg[i] = 0 }
            for t in model.triangles {
                let a = Int(t.x), b = Int(t.y), c = Int(t.z), s = off[a] + off[b] + off[c]
                acc[a] += s - off[a]; acc[b] += s - off[b]; acc[c] += s - off[c]
                deg[a] += 2; deg[b] += 2; deg[c] += 2
            }
            for i in 0..<nSeen where !fixed[i] && deg[i] > 0 { off[i] = acc[i] / deg[i] * 0.985 }
        }
        try progress.update(0.66)

        // Recopie des photos dans l'atlas.
        let bufs = (0..<pages).map { _ -> UnsafeMutablePointer<UInt8> in
            let p = UnsafeMutablePointer<UInt8>.allocate(capacity: side * side * 4)
            p.withMemoryRebound(to: UInt32.self, capacity: side * side) { $0.initialize(repeating: 0xFF80_8890, count: side * side) }
            return p
        }
        defer { for b in bufs { b.deallocate() } }
        let conc = max(2, min(4, ProcessInfo.processInfo.activeProcessorCount))
        var done = 0
        for start in stride(from: 0, to: frames.count, by: conc) {
            let ids = Array(frames[start..<min(frames.count, start + conc)])
            let uvs = model.uvs, mt = model.triangles
            parallelRanges(ids.count, grain: 1) { a, _ in
                let f = ids[a]
                guard let im = self.source.color(Int(f), maxDimension: self.options.imageDimension) else { return }
                let cam = self.cams[Int(f)], g = gains[Int(f)]
                let rx = Float(im.width) / Float(cam.k.width), ry = Float(im.height) / Float(cam.k.height)
                im.px.withUnsafeBufferPointer { ip in
                    let src = ip.baseAddress!, iw = im.width, ih = im.height
                    for ci in byFrame[f]! {
                        let c = charts[ci], dst = bufs[c.page], inv = 1 / c.scale
                        let multi = c.scale < 0.7
                        @inline(__always) func fetch(_ px: Int, _ py: Int) -> V3 {
                            let x = c.lo.x + (Float(px - c.x - pad) + 0.5) * inv, y = c.lo.y + (Float(py - c.y - pad) + 0.5) * inv
                            if !multi { return ImageRGBA.sample(src, iw, ih, x * rx, y * ry) * g }
                            let h = inv * 0.25
                            let s0 = ImageRGBA.sample(src, iw, ih, (x - h) * rx, (y - h) * ry) + ImageRGBA.sample(src, iw, ih, (x + h) * rx, (y - h) * ry)
                            let s1 = ImageRGBA.sample(src, iw, ih, (x - h) * rx, (y + h) * ry) + ImageRGBA.sample(src, iw, ih, (x + h) * rx, (y + h) * ry)
                            return (s0 + s1) * 0.25 * g
                        }
                        @inline(__always) func put(_ px: Int, _ py: Int, _ v: V3) {
                            let o = dst + (py * side + px) * 4
                            o[0] = UInt8(clamp(v.x + 0.5, 0, 255)); o[1] = UInt8(clamp(v.y + 0.5, 0, 255)); o[2] = UInt8(clamp(v.z + 0.5, 0, 255)); o[3] = 255
                        }
                        // Fond de l'îlot : évite les liserés au filtrage.
                        for py in c.y..<min(side, c.y + c.h) { for px in c.x..<min(side, c.x + c.w) { put(px, py, fetch(px, py)) } }
                        for pass in 0..<2 {
                            let grow: Float = pass == 0 ? 1.8 : 0
                            for ti in triStart[ci]..<triStart[ci + 1] {
                                let t = mt[ti]
                                let p = uvs[Int(t.x)] * Float(side), q = uvs[Int(t.y)] * Float(side), r = uvs[Int(t.z)] * Float(side)
                                let oa = off[Int(t.x)], ob = off[Int(t.y)], oc = off[Int(t.z)]
                                if pass == 1 && oa == V3(0, 0, 0) && ob == oa && oc == oa { continue }
                                Raster.fill(p, q, r, grow: grow, clip: (c.x, c.y, min(side, c.x + c.w), min(side, c.y + c.h))) { px, py, wa, wb, wc in
                                    put(px, py, fetch(px, py) + oa * wa + ob * wb + oc * wc)
                                }
                            }
                        }
                    }
                }
            }
            done += ids.count
            try progress.update(0.66 + 0.34 * Double(done) / Double(max(1, frames.count)))
        }

        // Triangles jamais photographiés : couleur des voisins, propagée sur le maillage.
        var base = [V3](repeating: V3(0, 0, 0), count: positions.count), known = [Bool](repeating: false, count: positions.count)
        for i in 0..<positions.count where cnt[i] > 0 { base[i] = sum[i] / cnt[i]; known[i] = true }
        if !unseen.isEmpty, let fl = flat {
            var frontier = unseen
            for _ in 0..<200 where !frontier.isEmpty {
                var add = [Int: (V3, Float)](), rest = [Int]()
                for f in frontier {
                    let t = tris[f], v = [Int(t.x), Int(t.y), Int(t.z)], k = v.filter { known[$0] }
                    if k.count == 3 { continue }
                    if !k.isEmpty {
                        let m = k.reduce(V3(0, 0, 0)) { $0 + base[$1] } / Float(k.count)
                        for x in v where !known[x] { let o = add[x] ?? (V3(0, 0, 0), 0); add[x] = (o.0 + m, o.1 + 1) }
                    }
                    rest.append(f)
                }
                if add.isEmpty { break }
                for (x, s) in add { base[x] = s.0 / s.1; known[x] = true }
                frontier = rest
            }
            let cell = Texturer.cell
            for (n, f) in unseen.enumerated() {
                let cx = fl.1 + (n % fl.3) * cell, cy = min(fl.2 + (n / fl.3) * cell, side - cell)
                let t = tris[f]
                let c = [t.x, t.y, t.z].map { known[Int($0)] ? base[Int($0)] : V3(150, 146, 138) }
                let b = UInt32(orig.count)
                for (k, v) in [t.x, t.y, t.z].enumerated() {
                    orig.append(v)
                    model.uvs.append(V2(Float(cx) + (k == 1 ? 3.5 : 1.5), Float(cy) + (k == 2 ? 3.5 : 1.5)) / Float(side))
                }
                model.triangles.append(Tri(b, b + 1, b + 2)); model.page.append(UInt16(fl.0)); faceOrder.append(Int32(f))
                for y in 0..<cell { for x in 0..<cell {
                    let u = clamp((Float(x) - 1) / 2, 0, 1), v = clamp((Float(y) - 1) / 2, 0, 1), k = max(1, u + v)
                    let m = c[0] * max(0, 1 - u - v) + c[1] * (u / k) + c[2] * (v / k), o = bufs[fl.0] + ((cy + y) * side + cx + x) * 4
                    o[0] = UInt8(clamp(m.x, 0, 255)); o[1] = UInt8(clamp(m.y, 0, 255)); o[2] = UInt8(clamp(m.z, 0, 255)); o[3] = 255
                } }
            }
        }
        model.positions = orig.map { positions[Int($0)] }
        model.normals = orig.map { mesh.normals[Int($0)] }
        model.colors = orig.enumerated().map { i, v in
            let c = known[Int(v)] ? base[Int(v)] : V3(150, 146, 138)
            _ = i
            return SIMD3(UInt8(clamp(c.x, 0, 255)), UInt8(clamp(c.y, 0, 255)), UInt8(clamp(c.z, 0, 255)))
        }
        model.category = [UInt8](repeating: 0, count: model.triangles.count)
        sourceFace = faceOrder
        let images = bufs.map { b in ImageRGBA(width: side, height: side, px: Array(UnsafeBufferPointer(start: b, count: side * side * 4))) }
        return (model, images)
    }
    /// Pour chaque triangle du modèle, son triangle d'origine dans le maillage.
    public private(set) var sourceFace: [Int32] = []
}

/// Rangement de rectangles par ligne d'horizon.
struct Skyline {
    let side: Int
    private var seg: [(x: Int, y: Int, w: Int)]
    init(side: Int) { self.side = side; seg = [(0, 0, side)] }
    mutating func insert(_ w: Int, _ h: Int) -> (Int, Int)? {
        guard w <= side, h <= side else { return nil }
        var best = (-1, Int.max, Int.max)
        for i in seg.indices {
            let x = seg[i].x
            if x + w > side { break }
            var y = 0, left = w, j = i
            while left > 0 { y = max(y, seg[j].y); left -= seg[j].w; j += 1 }
            if y + h > side { continue }
            if y < best.1 || (y == best.1 && seg[i].w < best.2) { best = (i, y, seg[i].w) }
        }
        guard best.0 >= 0 else { return nil }
        let i = best.0, x = seg[i].x, y = best.1
        var cut = x + w, out = Array(seg[0..<i])
        out.append((x, y + h, w))
        for j in i..<seg.count {
            let s = seg[j]
            if s.x + s.w <= cut { continue }
            if s.x < cut { out.append((cut, s.y, s.x + s.w - cut)) } else { out.append(s) }
        }
        cut = 0
        // Fusion des paliers voisins de même hauteur.
        var m: [(x: Int, y: Int, w: Int)] = []
        for s in out { if let l = m.last, l.y == s.y { m[m.count - 1].w += s.w } else { m.append(s) } }
        seg = m
        return (x, y)
    }
}

enum Raster {
    /// Écrit la profondeur minimale. Interpolation en 1/z : exacte en perspective.
    @inline(__always)
    static func depth(_ a: V3, _ b: V3, _ c: V3, _ z: UnsafeMutablePointer<Float>, _ w: Int, _ h: Int) {
        let x0 = min(a.x, min(b.x, c.x)), x1 = max(a.x, max(b.x, c.x)), y0 = min(a.y, min(b.y, c.y)), y1 = max(a.y, max(b.y, c.y))
        if x1 < 0 || y1 < 0 || x0 >= Float(w) || y0 >= Float(h) { return }
        let area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
        if abs(area) < 1e-9 { return }
        let inv = 1 / area, ia = 1 / a.z, ib = 1 / b.z, ic = 1 / c.z
        let ix0 = max(0, Int(x0)), ix1 = min(w - 1, Int(x1)), iy0 = max(0, Int(y0)), iy1 = min(h - 1, Int(y1))
        if ix0 > ix1 || iy0 > iy1 { return }
        for y in iy0...iy1 {
            let py = Float(y) + 0.5
            for x in ix0...ix1 {
                let px = Float(x) + 0.5
                let wa = ((b.x - px) * (c.y - py) - (b.y - py) * (c.x - px)) * inv
                let wb = ((c.x - px) * (a.y - py) - (c.y - py) * (a.x - px)) * inv
                let wc = 1 - wa - wb
                if wa < 0 || wb < 0 || wc < 0 { continue }
                let d = 1 / (wa * ia + wb * ib + wc * ic), i = y * w + x
                if d < z[i] { z[i] = d }
            }
        }
    }
    /// Parcourt les pixels d'un triangle élargi de `grow` pixels, poids barycentriques bornés.
    @inline(__always)
    static func fill(_ a: V2, _ b: V2, _ c: V2, grow: Float, clip: (Int, Int, Int, Int), _ body: (Int, Int, Float, Float, Float) -> Void) {
        let area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
        if abs(area) < 1e-9 { return }
        let inv = 1 / area
        let x0 = max(clip.0, Int((min(a.x, min(b.x, c.x)) - grow).rounded(.down))), x1 = min(clip.2 - 1, Int(max(a.x, max(b.x, c.x)) + grow))
        let y0 = max(clip.1, Int((min(a.y, min(b.y, c.y)) - grow).rounded(.down))), y1 = min(clip.3 - 1, Int(max(a.y, max(b.y, c.y)) + grow))
        if x0 > x1 || y0 > y1 { return }
        let g = grow * abs(inv)
        let ta = -g * length(c - b) - 1e-5, tb = -g * length(a - c) - 1e-5, tc = -g * length(b - a) - 1e-5
        for y in y0...y1 {
            let py = Float(y) + 0.5
            for x in x0...x1 {
                let px = Float(x) + 0.5
                var wa = ((b.x - px) * (c.y - py) - (b.y - py) * (c.x - px)) * inv
                var wb = ((c.x - px) * (a.y - py) - (c.y - py) * (a.x - px)) * inv
                var wc = 1 - wa - wb
                if wa < ta || wb < tb || wc < tc { continue }
                if grow > 0 {
                    wa = max(0, wa); wb = max(0, wb); wc = max(0, wc)
                    let s = 1 / (wa + wb + wc); wa *= s; wb *= s; wc *= s
                }
                body(x, y, wa, wb, wc)
            }
        }
    }
}
