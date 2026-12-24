import Foundation

/// Rendu logiciel d'un modèle texturé : vues orthographiques cotées du Pack Claude, vignettes, tests.
public struct SoftRenderer {
    public enum Mode: Sendable { case texture, category, clay }
    public var width: Int, height: Int
    /// Monde → (x, y pixels, profondeur). Orthographique : profondeur en mètres croissante en s'éloignant.
    public enum Camera: Sendable {
        case ortho(origin: V3, right: V3, up: V3, pixelsPerMeter: Float)
        case perspective(pose: M4, k: Intrinsics)
    }
    public var background: (UInt8, UInt8, UInt8) = (255, 255, 255)
    /// Couleur de l'envers des surfaces : fait apparaître les murs coupés en plan.
    public var backface: (UInt8, UInt8, UInt8)? = (58, 54, 50)
    public init(width: Int, height: Int) { self.width = width; self.height = height }

    public func render(_ m: ScanModel, pages: [ImageRGBA], camera: Camera, mode: Mode = .texture, clip: Bounds? = nil) -> (image: ImageRGBA, depth: [Float]) {
        let W = width, H = height, n = m.positions.count
        var im = ImageRGBA(width: W, height: H, fill: (background.0, background.1, background.2, 255))
        var zb = [Float](repeating: .greatestFiniteMagnitude, count: W * H)
        guard n > 0 else { return (im, zb) }
        var pr = [V3](repeating: V3(0, 0, 0), count: n), persp = false
        switch camera {
        case let .ortho(o, r, u, s):
            let f = cross(u, r)          // direction du regard
            for i in 0..<n { let d = m.positions[i] - o; pr[i] = V3(dot(d, r) * s + Float(W) / 2, Float(H) / 2 - dot(d, u) * s, dot(d, f)) }
        case let .perspective(p, k0):
            persp = true
            let inv = p.rigidInverse, k = k0.scaled(toWidth: W, height: H)
            for i in 0..<n {
                let q = inv.point(m.positions[i]), z = -q.z, iz = z > 0.02 ? 1 / z : 0
                pr[i] = V3(k.fx * q.x * iz + k.cx, k.cy - k.fy * q.y * iz, z)
            }
        }
        let bands = max(1, H / 24)
        var lists = [[Int32]](repeating: [], count: bands)
        for (i, t) in m.triangles.enumerated() {
            let a = pr[Int(t.x)], b = pr[Int(t.y)], c = pr[Int(t.z)]
            if persp && (a.z < 0.05 || b.z < 0.05 || c.z < 0.05) { continue }
            let y0 = min(a.y, min(b.y, c.y)), y1 = max(a.y, max(b.y, c.y)), x0 = min(a.x, min(b.x, c.x)), x1 = max(a.x, max(b.x, c.x))
            if y1 < 0 || x1 < 0 || y0 >= Float(H) || x0 >= Float(W) { continue }
            let s = min(bands - 1, max(0, Int(y0)) * bands / H), e = min(bands - 1, min(H - 1, Int(y1)) * bands / H + 1)
            for q in s...max(s, e) { lists[q].append(Int32(i)) }
        }
        let side = pages.first.map { Float($0.width) } ?? 1
        im.px.withUnsafeMutableBufferPointer { ip in zb.withUnsafeMutableBufferPointer { zp in
            let I = SharedPtr(ip.baseAddress!), Z = SharedPtr(zp.baseAddress!)
            let L = lists, P = pr, bf = backface
            parallelRanges(bands, grain: 1) { q, _ in
                let y0 = (q * H + bands - 1) / bands, y1 = ((q + 1) * H + bands - 1) / bands
                for ti in L[q] {
                    let i = Int(ti), t = m.triangles[i]
                    let a = P[Int(t.x)], b = P[Int(t.y)], c = P[Int(t.z)]
                    let area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
                    if abs(area) < 1e-9 { continue }
                    let back = area > 0
                    if back && bf == nil { continue }
                    let ia = persp ? 1 / a.z : 1, ib = persp ? 1 / b.z : 1, ic = persp ? 1 / c.z : 1
                    let wp = clip != nil ? (m.positions[Int(t.x)], m.positions[Int(t.y)], m.positions[Int(t.z)]) : (a, a, a)
                    Raster.fill(V2(a.x, a.y), V2(b.x, b.y), V2(c.x, c.y), grow: 0, clip: (0, y0, W, y1)) { x, y, wa0, wb0, wc0 in
                        var wa = wa0, wb = wb0, wc = wc0, z: Float
                        if persp {
                            let s = 1 / (wa * ia + wb * ib + wc * ic)
                            wa *= ia * s; wb *= ib * s; wc *= ic * s; z = s
                        } else { z = wa * a.z + wb * b.z + wc * c.z }
                        let o = y * W + x
                        if z >= Z[o] { return }
                        if let cl = clip, !cl.contains(wp.0 * wa + wp.1 * wb + wp.2 * wc) { return }
                        Z[o] = z
                        var col: V3
                        if back { col = V3(Float(bf!.0), Float(bf!.1), Float(bf!.2)) }
                        else {
                            let nn = m.normals.isEmpty ? V3(0, 1, 0) : normalize(m.normals[Int(t.x)] * wa + m.normals[Int(t.y)] * wb + m.normals[Int(t.z)] * wc)
                            let sh = 0.62 + 0.38 * max(0, dot(nn, V3(0.40, 0.80, 0.447)))
                            switch mode {
                            case .texture:
                                if !pages.isEmpty, !m.uvs.isEmpty {
                                    let uv = m.uvs[Int(t.x)] * wa + m.uvs[Int(t.y)] * wb + m.uvs[Int(t.z)] * wc
                                    col = pages[Int(m.page[i])].sample(uv.x * side, uv.y * side)
                                } else {
                                    let q = m.colors[Int(t.x)]; col = V3(Float(q.x), Float(q.y), Float(q.z))
                                }
                            case .category:
                                let k = (Category(rawValue: m.category[i]) ?? .autre).color
                                col = V3(Float(k.x), Float(k.y), Float(k.z)) * sh
                            case .clay: col = V3(222, 214, 202) * sh
                            }
                        }
                        let d = o * 4
                        I[d] = UInt8(clamp(col.x, 0, 255)); I[d + 1] = UInt8(clamp(col.y, 0, 255)); I[d + 2] = UInt8(clamp(col.z, 0, 255)); I[d + 3] = 255
                    }
                }
            }
        } }
        return (im, zb)
    }
}
