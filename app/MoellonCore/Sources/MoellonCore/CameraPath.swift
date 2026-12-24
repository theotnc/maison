import Foundation

/// Trajectoire de caméra pour les vidéos : poses lissées, parcourues à vitesse régulière.
public struct CameraPath: Sendable {
    public enum Style: String, CaseIterable, Codable, Sendable { case orbite, survol, visite }
    public var poses: [M4]
    public var closed = false
    public init(poses: [M4], closed: Bool = false) { self.poses = poses; self.closed = closed }

    /// Pose à l'instant t ∈ [0, 1].
    public func pose(at t: Float) -> M4 {
        guard poses.count > 1 else { return poses.first ?? .identity }
        let n = closed ? poses.count : poses.count - 1
        let x = max(0, min(1, t)) * Float(n), i = min(Int(x), n - 1), f = x - Float(i)
        func p(_ k: Int) -> M4 { closed ? poses[(k + poses.count) % poses.count] : poses[max(0, min(poses.count - 1, k))] }
        let a = p(i - 1).t, b = p(i).t, c = p(i + 1).t, d = p(i + 2).t
        let f2 = f * f, f3 = f2 * f
        var q = b * 2 + (c - a) * f
        q += (a * 2 - b * 5 + c * 4 - d) * f2
        q += (b * 3 - a - c * 3 + d) * f3
        return Quat.slerp(Quat(p(i)), Quat(p(i + 1)), f).matrix(t: q * 0.5)
    }

    /// Tour complet autour du bâti, à bonne distance pour tout cadrer.
    public static func orbite(_ b: Bounds, fovY: Float, aspect: Float, elevation: Float = 0.42) -> CameraPath {
        let c = b.center, s = b.size, target = V3(c.x, b.min.y + s.y * 0.40, c.z)
        let ty = tan(fovY / 2) * 0.93, tx = ty * aspect          // 7 % de marge
        func poses(_ d: Float) -> [M4] {
            (0..<48).map { i in
                let a = Float(i) / 48 * 2 * .pi + 0.9
                return .lookAt(eye: target + V3(cos(a) * cos(elevation), sin(elevation), sin(a) * cos(elevation)) * d, target: target)
            }
        }
        // Plus petite distance qui garde les huit coins dans l'image sur tout le tour.
        var lo = length(s) * 0.3, hi = length(s) * 6 + 1
        for _ in 0..<22 {
            let d = (lo + hi) / 2
            let ok = poses(d).allSatisfy { p in
                let v = p.rigidInverse
                return (0..<8).allSatisfy { k in
                    let q = v.point(V3(k & 1 == 0 ? b.min.x : b.max.x, k & 2 == 0 ? b.min.y : b.max.y, k & 4 == 0 ? b.min.z : b.max.z))
                    return q.z < -0.1 && abs(q.x) < -q.z * tx && abs(q.y) < -q.z * ty
                }
            }
            if ok { hi = d } else { lo = d }
        }
        return CameraPath(poses: poses(hi), closed: true)
    }
    /// Descente en spirale, de la vue d'ensemble jusqu'à hauteur d'homme.
    public static func survol(_ b: Bounds, fovY: Float, aspect: Float) -> CameraPath {
        let o = orbite(b, fovY: fovY, aspect: aspect)
        let c = b.center, target = V3(c.x, b.min.y + b.size.y * 0.33, c.z)
        let d = length(o.poses[0].t - target)
        return CameraPath(poses: (0..<60).map { i in
            let t = Float(i) / 59, e = t * t * (3 - 2 * t)
            let el = 1.15 - 0.95 * e, a = 0.6 + 1.55 * .pi * t, dist = d * (1.12 - 0.42 * e)
            var eye = target + V3(cos(a) * cos(el), sin(el), sin(a) * cos(el)) * dist
            eye.y = max(eye.y, b.min.y + 1.5)
            return .lookAt(eye: eye, target: target)
        })
    }
    /// Reprend le chemin suivi pendant le scan, débarrassé de ses à-coups et parcouru à vitesse constante.
    public static func visite(_ frames: [Keyframe], maxPitch: Float = 0.35) -> CameraPath? {
        let f = frames.filter { $0.usable }
        guard f.count >= 4 else { return nil }
        var p = f.map { $0.pose.t }, d = f.map { k -> V3 in
            // Regard ramené près de l'horizontale : on évite les plans sur le sol ou le plafond.
            let v = -k.pose.z, h = V3(v.x, 0, v.z), l = length(h)
            guard l > 0.15 else { return V3(0, 0, 0) }
            return normalize(h / l + V3(0, max(-maxPitch, min(maxPitch, v.y / l)), 0))
        }
        func smooth(_ a: [V3], _ r: Int) -> [V3] {
            a.indices.map { i in
                var s = V3(0, 0, 0), w: Float = 0
                for k in max(0, i - r)...min(a.count - 1, i + r) { let g = exp(-Float((k - i) * (k - i)) / Float(r * r) * 2); s += a[k] * g; w += g }
                return s / w
            }
        }
        let r = max(2, min(9, f.count / 6))
        p = smooth(smooth(p, r), r); d = smooth(smooth(d, r + 3), r + 3)
        for i in d.indices { d[i] = length(d[i]) > 1e-3 ? normalize(d[i]) : (i > 0 ? d[i - 1] : V3(0, 0, -1)) }
        // Abscisse curviligne : déplacement et rotation comptent tous deux.
        var s = [Float(0)]
        for i in 1..<p.count { s.append(s[i - 1] + length(p[i] - p[i - 1]) + 0.7 * length(d[i] - d[i - 1])) }
        guard let total = s.last, total > 0.2 else { return nil }
        let n = max(8, min(400, Int(total / 0.35)))
        var out = [M4](), j = 0
        for k in 0..<n {
            let t = total * Float(k) / Float(n - 1)
            while j < s.count - 2 && s[j + 1] < t { j += 1 }
            let u = s[j + 1] > s[j] ? min(1, (t - s[j]) / (s[j + 1] - s[j])) : 0
            let e = p[j] + (p[j + 1] - p[j]) * u, v = d[j] + (d[j + 1] - d[j]) * u
            out.append(.lookAt(eye: e, target: e + v))
        }
        return CameraPath(poses: out)
    }
}
