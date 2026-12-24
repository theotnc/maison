import Foundation

public struct RayHit: Sendable {
    public var distance: Float
    public var triangle: Int
    public var point: V3
}

/// Hiérarchie de volumes englobants : lancer de rayon et point le plus proche sur un maillage.
public final class BVH: @unchecked Sendable {
    private struct Node { var lo: V3; var hi: V3; var first: Int32; var count: Int32 }   // count = 0 : nœud interne, first = enfant gauche
    private var nodes: [Node] = []
    private var order: [Int32]
    private let v0: [V3], e1: [V3], e2: [V3]

    public init(positions: [V3], triangles: [Tri]) {
        let n = triangles.count
        var a = [V3](), b = [V3](), c = [V3](), cen = [V3](), lo = [V3](), hi = [V3]()
        a.reserveCapacity(n); b.reserveCapacity(n); c.reserveCapacity(n)
        cen.reserveCapacity(n); lo.reserveCapacity(n); hi.reserveCapacity(n)
        for t in triangles {
            let p = positions[Int(t.x)], q = positions[Int(t.y)], r = positions[Int(t.z)]
            a.append(p); b.append(q - p); c.append(r - p)
            let l = pointwiseMin(p, pointwiseMin(q, r)), h = pointwiseMax(p, pointwiseMax(q, r))
            lo.append(l); hi.append(h); cen.append((l + h) * 0.5)
        }
        order = (0..<Int32(n)).map { $0 }
        nodes.reserveCapacity(max(1, n / 2))
        guard n > 0 else { v0 = a; e1 = b; e2 = c; return }
        var stack: [(Int, Int, Int)] = []
        nodes.append(Node(lo: V3(), hi: V3(), first: 0, count: 0))
        stack.append((0, 0, n))
        while let (ni, s, e) = stack.popLast() {
            var l = V3(repeating: .greatestFiniteMagnitude), h = -l, cl = l, ch = h
            for i in s..<e {
                let t = Int(order[i])
                l = pointwiseMin(l, lo[t]); h = pointwiseMax(h, hi[t])
                cl = pointwiseMin(cl, cen[t]); ch = pointwiseMax(ch, cen[t])
            }
            nodes[ni].lo = l; nodes[ni].hi = h
            let ext = ch - cl
            let ax = ext.x > ext.y ? (ext.x > ext.z ? 0 : 2) : (ext.y > ext.z ? 1 : 2)
            if e - s <= 4 || ext[ax] < 1e-9 && e - s <= 64 {
                nodes[ni].first = Int32(s); nodes[ni].count = Int32(e - s); continue
            }
            var mid = (s + e) / 2
            if ext[ax] >= 1e-9 {
                // Découpe SAH sur 12 classes.
                let B = 12, k = Float(B) * 0.9999 / ext[ax]
                var cnt = [Int](repeating: 0, count: B), bl = [V3](repeating: V3(repeating: .greatestFiniteMagnitude), count: B)
                var bh = [V3](repeating: V3(repeating: -.greatestFiniteMagnitude), count: B)
                for i in s..<e {
                    let t = Int(order[i]), b = min(B - 1, max(0, Int((cen[t][ax] - cl[ax]) * k)))
                    cnt[b] += 1; bl[b] = pointwiseMin(bl[b], lo[t]); bh[b] = pointwiseMax(bh[b], hi[t])
                }
                func half(_ l: V3, _ h: V3) -> Float { let d = h - l; return d.x * d.y + d.y * d.z + d.z * d.x }
                var right = [Float](repeating: 0, count: B), rl = bl[B - 1], rh = bh[B - 1], rc = 0
                for b in stride(from: B - 1, to: 0, by: -1) {
                    if cnt[b] > 0 { rl = pointwiseMin(rl, bl[b]); rh = pointwiseMax(rh, bh[b]); rc += cnt[b] }
                    right[b] = rc > 0 ? half(rl, rh) * Float(rc) : 0
                }
                var ll = bl[0], lh = bh[0], lc = 0, best = Float.greatestFiniteMagnitude, bb = -1
                for b in 0..<(B - 1) {
                    if cnt[b] > 0 { ll = pointwiseMin(ll, bl[b]); lh = pointwiseMax(lh, bh[b]); lc += cnt[b] }
                    if lc == 0 || lc == e - s { continue }
                    let cost = half(ll, lh) * Float(lc) + right[b + 1]
                    if cost < best { best = cost; bb = b }
                }
                if bb >= 0 {
                    let cut = bb
                    var i = s, j = e - 1
                    while i <= j {
                        let t = Int(order[i]), b = min(B - 1, max(0, Int((cen[t][ax] - cl[ax]) * k)))
                        if b <= cut { i += 1 } else { order.swapAt(i, j); j -= 1 }
                    }
                    if i > s && i < e { mid = i }
                }
            }
            let left = nodes.count
            nodes.append(Node(lo: V3(), hi: V3(), first: 0, count: 0))
            nodes.append(Node(lo: V3(), hi: V3(), first: 0, count: 0))
            nodes[ni].first = Int32(left); nodes[ni].count = 0
            stack.append((left, s, mid)); stack.append((left + 1, mid, e))
        }
        v0 = a; e1 = b; e2 = c
    }

    /// Premier triangle touché. `accept` permet d'ignorer des triangles (zone rognée par exemple).
    public func raycast(origin o: V3, direction d: V3, maxDistance: Float = .greatestFiniteMagnitude,
                        any: Bool = false, accept: ((Int, V3) -> Bool)? = nil) -> RayHit? {
        guard !v0.isEmpty else { return nil }
        let inv = V3(1 / (abs(d.x) < 1e-12 ? 1e-12 : d.x), 1 / (abs(d.y) < 1e-12 ? 1e-12 : d.y), 1 / (abs(d.z) < 1e-12 ? 1e-12 : d.z))
        var best = maxDistance, hit = -1
        return withUnsafeTemporaryAllocation(of: Int32.self, capacity: 96) { stack in
            var sp = 0
            stack[0] = 0; sp = 1
            nodes.withUnsafeBufferPointer { nodes in order.withUnsafeBufferPointer { order in
                @inline(__always) func box(_ n: Node) -> Float {
                    let a = (n.lo - o) * inv, b = (n.hi - o) * inv
                    let l = pointwiseMin(a, b), h = pointwiseMax(a, b)
                    let t0 = max(l.x, max(l.y, l.z)), t1 = min(h.x, min(h.y, h.z))
                    return t1 >= max(t0, 0) && t0 < best ? max(t0, 0) : .greatestFiniteMagnitude
                }
                while sp > 0 {
                    sp -= 1
                    let n = nodes[Int(stack[sp])]
                    if box(n) == .greatestFiniteMagnitude { continue }
                    if n.count > 0 {
                        for i in Int(n.first)..<Int(n.first + n.count) {
                            let t = Int(order[i])
                            let p = cross(d, e2[t]), det = dot(e1[t], p)
                            if abs(det) < 1e-14 { continue }
                            let iv = 1 / det, s = o - v0[t], u = dot(s, p) * iv
                            if u < 0 || u > 1 { continue }
                            let q = cross(s, e1[t]), v = dot(d, q) * iv
                            if v < 0 || u + v > 1 { continue }
                            let dist = dot(e2[t], q) * iv
                            if dist > 1e-5 && dist < best && (accept?(t, o + d * dist) ?? true) {
                                best = dist; hit = t
                                if any { sp = 0; break }
                            }
                        }
                    } else {
                        let l = Int(n.first)
                        let dl = box(nodes[l]), dr = box(nodes[l + 1])
                        let near = dl <= dr ? l : l + 1, far = dl <= dr ? l + 1 : l
                        if max(dl, dr) != .greatestFiniteMagnitude { stack[sp] = Int32(far); sp += 1 }
                        if min(dl, dr) != .greatestFiniteMagnitude { stack[sp] = Int32(near); sp += 1 }
                    }
                }
            } }
            return hit < 0 ? nil : RayHit(distance: best, triangle: hit, point: o + d * best)
        }
    }

    /// Distance au triangle le plus proche, bornée par `maxDistance`.
    public func distance(to p: V3, maxDistance: Float = .greatestFiniteMagnitude) -> Float {
        guard !v0.isEmpty else { return maxDistance }
        var best = maxDistance * maxDistance
        if !best.isFinite { best = .greatestFiniteMagnitude }
        var stack: [Int32] = [0]
        func box(_ n: Node) -> Float { let q = pointwiseMax(pointwiseMax(n.lo - p, p - n.hi), V3(0, 0, 0)); return dot(q, q) }
        while let i = stack.popLast() {
            let n = nodes[Int(i)]
            if box(n) >= best { continue }
            if n.count > 0 {
                for j in Int(n.first)..<Int(n.first + n.count) {
                    let t = Int(order[j]); best = min(best, BVH.dist2(p, v0[t], e1[t], e2[t]))
                }
            } else {
                let l = nodes[Int(n.first)], r = nodes[Int(n.first) + 1]
                if box(l) < box(r) { stack.append(n.first + 1); stack.append(n.first) }
                else { stack.append(n.first); stack.append(n.first + 1) }
            }
        }
        return best.squareRoot()
    }
    private static func dist2(_ p: V3, _ a: V3, _ ab: V3, _ ac: V3) -> Float {
        let ap = p - a, d1 = dot(ab, ap), d2 = dot(ac, ap)
        if d1 <= 0 && d2 <= 0 { return dot(ap, ap) }
        let bp = ap - ab, d3 = dot(ab, bp), d4 = dot(ac, bp)
        if d3 >= 0 && d4 <= d3 { return dot(bp, bp) }
        let vc = d1 * d4 - d3 * d2
        if vc <= 0 && d1 >= 0 && d3 <= 0 { let r = ap - ab * (d1 / (d1 - d3)); return dot(r, r) }
        let cp = ap - ac, d5 = dot(ab, cp), d6 = dot(ac, cp)
        if d6 >= 0 && d5 <= d6 { return dot(cp, cp) }
        let vb = d5 * d2 - d1 * d6
        if vb <= 0 && d2 >= 0 && d6 <= 0 { let r = ap - ac * (d2 / (d2 - d6)); return dot(r, r) }
        let va = d3 * d6 - d5 * d4
        if va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0 {
            let r = bp - (ac - ab) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))); return dot(r, r)
        }
        let s = va + vb + vc
        if s <= 0 { return dot(ap, ap) }
        let r = ap - ab * (vb / s) - ac * (vc / s)
        return dot(r, r)
    }
}
