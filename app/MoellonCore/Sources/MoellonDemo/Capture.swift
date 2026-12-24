import Foundation
import MoellonCore

public struct CaptureOptions: Sendable {
    public var width = 1024, height = 768
    public var depthWidth = 256, depthHeight = 192
    public var maxDepth: Float = 5
    public var depthNoise: Float = 0        // écart type à 1 m, croît avec la distance
    public var poseNoise: Float = 0         // mètres
    public var exposureJitter: Float = 0
    public init() {}
}

/// Capture simulée : photos, profondeurs et poses calculées dans la scène de démonstration.
public final class SimulatedCapture: FrameSource, @unchecked Sendable {
    public let scene: DemoScene
    public let options: CaptureOptions
    public private(set) var frames: [Keyframe] = []
    private var truth: [M4] = []
    private let lock = NSLock()
    private var cache: [Int: ImageRGBA] = [:]
    /// Dossier où garder les photos calculées d'un essai à l'autre.
    public var cacheDirectory: URL?

    public init(scene: DemoScene, poses: [M4], options: CaptureOptions) {
        self.scene = scene; self.options = options
        let f = Float(options.width) * 0.74
        let k = Intrinsics(fx: f, fy: f, cx: Float(options.width) / 2 + 3, cy: Float(options.height) / 2 - 2, width: options.width, height: options.height)
        var rng = LCG(seed: 7)
        for (i, p) in poses.enumerated() {
            truth.append(p)
            var q = p
            if options.poseNoise > 0 { q.c3 += V4(rng.gauss(), rng.gauss(), rng.gauss(), 0) * options.poseNoise }
            let e = exp((rng.next() - 0.5) * 2 * options.exposureJitter)
            frames.append(Keyframe(id: i, time: Double(i) * 0.4, pose: q, intrinsics: k, depthWidth: options.depthWidth, depthHeight: options.depthHeight, exposure: e))
        }
    }
    private func ray(_ i: Int, _ u: Float, _ v: Float) -> (V3, V3) {
        let k = frames[i].intrinsics, p = truth[i]
        return (p.t, p.direction(V3((u - k.cx) / k.fx, -(v - k.cy) / k.fy, -1)))   // non normalisé : t = profondeur axiale
    }
    public func depth(_ i: Int) -> DepthMap? {
        let w = options.depthWidth, h = options.depthHeight
        var z = [Float](repeating: 0, count: w * h), c = [UInt8](repeating: 0, count: w * h)
        let sx = Float(options.width) / Float(w), sy = Float(options.height) / Float(h)
        z.withUnsafeMutableBufferPointer { zb in c.withUnsafeMutableBufferPointer { cb in
            let zo = SharedPtr(zb.baseAddress!), co = SharedPtr(cb.baseAddress!)
            parallelRanges(h, grain: 8) { a, b in
                var rng = LCG(seed: UInt64(i * 7919 + a + 1))
                for y in a..<b { for x in 0..<w {
                    let (o, d) = self.ray(i, (Float(x) + 0.5) * sx, (Float(y) + 0.5) * sy)
                    guard let hit = self.scene.bvh.raycast(origin: o, direction: d) else { continue }
                    let t = hit.distance
                    zo[y * w + x] = t + rng.gauss() * self.options.depthNoise * (0.4 + 0.6 * t)
                    co[y * w + x] = t < self.options.maxDepth ? 2 : 0
                } }
            }
        } }
        return DepthMap(width: w, height: h, z: z, confidence: c)
    }
    public func color(_ i: Int, maxDimension: Int) -> ImageRGBA? {
        lock.lock(); let c = cache[i]; lock.unlock()
        let file = cacheDirectory?.appendingPathComponent(cacheKey(i))
        var disk: ImageRGBA?
        if c == nil, let f = file, let d = try? Data(contentsOf: f), d.count == options.width * options.height * 4 {
            disk = ImageRGBA(width: options.width, height: options.height, px: [UInt8](d))
        }
        let full = c ?? disk ?? render(i)
        if c == nil, disk == nil, let f = file { try? Data(full.px).write(to: f) }
        if c == nil { lock.lock(); cache[i] = full; lock.unlock() }
        return full.reduced(maxDimension: maxDimension)
    }
    private func cacheKey(_ i: Int) -> String {
        var h: UInt64 = 1469598103934665603
        for v in truth[i].columnMajor + [frames[i].exposure, Float(options.width), Float(options.height)] { h = (h ^ UInt64(v.bitPattern)) &* 1099511628211 }
        return String(h, radix: 16) + ".rgba"
    }
    private func render(_ i: Int) -> ImageRGBA {
        let w = options.width, h = options.height
        var im = ImageRGBA(width: w, height: h)
        let gain = frames[i].exposure
        im.px.withUnsafeMutableBufferPointer { b in
            let o = SharedPtr(b.baseAddress!)
            parallelRanges(h, grain: 8) { a, b in
                for y in a..<b { for x in 0..<w {
                    let (org, d) = self.ray(i, Float(x) + 0.5, Float(y) + 0.5)
                    var c: V3
                    if let hit = self.scene.bvh.raycast(origin: org, direction: d) {
                        let t = self.scene.triangles[hit.triangle], P = self.scene.positions
                        var n = normalize(cross(P[Int(t.y)] - P[Int(t.x)], P[Int(t.z)] - P[Int(t.x)]))
                        if dot(n, d) > 0 { n = -n }
                        c = self.scene.shade(self.scene.mats[hit.triangle], hit.point, n)
                    } else {
                        let e = normalize(d).y
                        c = mix(V3(0.86, 0.90, 0.94), V3(0.42, 0.62, 0.88), smoothstep(0, 0.6, e))
                    }
                    c *= gain
                    let q = (y * w + x) * 4
                    for k in 0..<3 { o[q + k] = UInt8(clamp(pow(clamp(c[k], 0, 1), 1 / 1.35) * 255, 0, 255)) }
                } }
            }
        }
        return im
    }
}

public struct LCG {
    var s: UInt64
    public init(seed: UInt64) { s = seed &* 0x9E3779B97F4A7C15 | 1 }
    public mutating func next() -> Float {
        s = s &* 6364136223846793005 &+ 1442695040888963407
        return Float((s >> 33) & 0xFFFFFF) / Float(0xFFFFFF)
    }
    public mutating func gauss() -> Float { (0..<6).reduce(Float(0)) { a, _ in a + next() } * 1.414 - 4.243 }
}

/// Parcours de caméra réalistes.
public enum DemoPaths {
    /// Visite continue : du portail à la terrasse, tour de la maison, puis les pièces.
    public static func walk(_ n: Int = 96) -> [M4] {
        let w: [(V3, V3)] = [
            (V3(0.2, 1.9, 14.2), V3(0, 1.8, 0)), (V3(0.4, 1.75, 10.5), V3(0, 1.7, 0)), (V3(-1.5, 1.7, 8.6), V3(-2.4, 1.4, 3)), (V3(-5.6, 1.7, 8.0), V3(-3.0, 1.5, 3)),
            (V3(-7.9, 1.7, 4.4), V3(-4, 1.7, 0.5)), (V3(-7.9, 1.7, 0.6), V3(-4, 1.7, -0.6)), (V3(-6.4, 1.7, -2.6), V3(-4, 1.7, -3.6)), (V3(-5.6, 1.7, -5.4), V3(-3, 1.8, -2.6)), (V3(-2.0, 1.7, -7.8), V3(-1, 1.8, -3)),
            (V3(3.0, 1.7, -7.8), V3(2, 1.8, -3)), (V3(7.2, 1.7, -5.6), V3(3, 1.8, -2)), (V3(6.9, 1.7, -1.8), V3(3, 1.7, 0.2)), (V3(6.5, 1.7, 1.4), V3(3, 1.7, 1.6)), (V3(7.2, 1.7, 5.4), V3(3, 1.6, 2)),
            (V3(4.4, 1.7, 8.2), V3(2, 1.6, 3)), (V3(1.2, 1.65, 7.0), V3(0, 1.4, 2)), (V3(0, 1.6, 4.8), V3(-0.4, 1.3, 1)), (V3(-0.3, 1.55, 2.9), V3(-3.4, 1.1, -0.5)),
            (V3(-1.0, 1.55, 1.9), V3(-4.2, 0.8, -1.8)), (V3(-1.5, 1.55, 0.4), V3(-4.0, 0.8, -3.2)), (V3(-1.4, 1.55, -1.4), V3(-3.6, 0.9, 0.8)), (V3(-2.2, 1.55, -1.2), V3(-1.8, 0.8, 2.6)),
            (V3(-1.6, 1.55, 0.6), V3(1.6, 1.0, 2.0)), (V3(-0.3, 1.55, 1.7), V3(3.0, 1.0, 2.0)), (V3(1.7, 1.55, 1.9), V3(4.2, 0.9, 2.6)), (V3(1.8, 1.55, 1.3), V3(3.2, 0.9, -1.8)),
            (V3(1.7, 1.55, 0.0), V3(3.6, 0.7, -2.6)), (V3(2.2, 1.55, -0.8), V3(4.4, 0.8, -2.0))]
        let p = CameraPath(poses: w.map { .lookAt(eye: $0.0, target: $0.1) })
        // Parcours à pas réguliers.
        let fine = (0...2000).map { p.pose(at: Float($0) / 2000) }
        var s = [Float(0)]
        for i in 1..<fine.count { s.append(s[i - 1] + length(fine[i].t - fine[i - 1].t) + 0.8 * KeyframeSelector.angle(fine[i], fine[i - 1])) }
        var out = [M4](), j = 0
        for k in 0..<n {
            let t = s.last! * Float(k) / Float(n - 1)
            while j < s.count - 1 && s[j] < t { j += 1 }
            let q = fine[j]
            out.append(.lookAt(eye: q.t, target: q.t - q.z))
        }
        return out
    }
    /// Tour de chaque pièce, regard au sol, à l'horizontale puis au plafond, comme on le ferait en vrai.
    public static func interior(_ per: Int = 10) -> [M4] {
        var out = [M4]()
        let spots: [(V3, Float)] = [(V3(-3.0, 1.5, 0.3), 0.5), (V3(-0.8, 1.5, -1.6), 0.4), (V3(-1.0, 1.5, 3.0), 0.3), (V3(-3.6, 1.5, 2.4), 0.4),
                                    (V3(2.6, 1.5, 2.2), 0.5), (V3(1.9, 1.5, -0.6), 0.3), (V3(4.2, 1.5, -0.7), 0.2)]
        for (c, r) in spots { for (k, pitch) in [Float(-1.0), -0.25, 0.55].enumerated() { for j in 0..<per {
            let a = (Float(j) + Float(k) / 3) / Float(per) * 2 * .pi, d = V3(cos(a), 0, sin(a))
            out.append(.lookAt(eye: c - d * r, target: c - d * r + d + V3(0, pitch, 0)))
        } } }
        return out
    }
    public static func exterior(_ m: Int = 30, garden: Bool = true) -> [M4] {
        var out = [M4]()
        func loop(_ rx: Float, _ rz: Float, _ y: Float, _ ty: Float, _ count: Int, _ inner: Float) {
            for j in 0..<count {
                let a = Float(j) / Float(count) * 2 * .pi
                // Suit un rectangle arrondi autour de la maison.
                let k = 1 / pow(pow(abs(cos(a)), 4) + pow(abs(sin(a)), 4), 0.25)
                let e = V3(cos(a) * rx * k, y, sin(a) * rz * k)
                out.append(.lookAt(eye: e, target: V3(e.x * inner, ty, e.z * inner)))
            }
        }
        loop(7.0, 6.2, 1.6, 0.0, m, 0.62); loop(7.6, 6.9, 1.6, 2.0, m, 0.5)
        loop(8.0, 7.4, 4.6, 3.0, m, 0.3); loop(7.0, 6.4, 8.4, 3.6, m, 0.25)
        guard garden else { return out }
        // Allers-retours dans le jardin, regard vers le bas puis au loin.
        for z in stride(from: Float(-9), through: 14, by: 2.6) { for i in 0..<(m / 2) {
            let x = -11 + 22 * Float(i) / Float(m / 2 - 1)
            if abs(x) < 5.8 && z > -4.8 && z < 4.8 { continue }
            let s: Float = i % 2 == 0 ? 1 : -1
            out.append(.lookAt(eye: V3(x, 1.75, z), target: V3(x + 0.5 * s, -0.6, z + 2.3 * s)))
        } }
        for i in 0..<m {
            let a = Float(i) / Float(m) * 2 * .pi
            out.append(.lookAt(eye: V3(cos(a) * 9.2, 1.6, 2 + sin(a) * 10), target: V3(cos(a) * 14, 0.7, 2 + sin(a) * 15)))
            out.append(.lookAt(eye: V3(cos(a) * 10.4, 5.2, 2 + sin(a) * 11.4), target: V3(cos(a) * 6, 0.4, 2 + sin(a) * 7)))
            // Vues prises à la perche au-dessus des haies et par-delà la clôture.
            out.append(.lookAt(eye: V3(cos(a) * 11.5, 4.4, 2 + sin(a) * 12.5), target: V3(cos(a) * 13.5, 0.2, 2 + sin(a) * 14.5)))
            let k = 1 / max(abs(cos(a)) / 14.6, abs(sin(a)) / 14.4)
            out.append(.lookAt(eye: V3(cos(a) * k, 2.2, 1.8 + sin(a) * k), target: V3(cos(a) * k * 0.7, 0.4, 1.8 + sin(a) * k * 0.7)))
        }
        // Tour de chaque arbre, sous le houppier puis au-dessus.
        for (t, h) in [(V3(-7.3, 0, 9.6), Float(2.6)), (V3(7.7, 0, 10.9), 2.3), (V3(-8.0, 0, -5.4), 2.8), (V3(8.9, 0, 1.6), 2.0)] {
            for (y, r, n) in [(Float(1.6), Float(3.1), 10), (h + 2.6, 2.6, 8)] { for j in 0..<n {
                let a = Float(j) / Float(n) * 2 * .pi + y
                out.append(.lookAt(eye: t + V3(cos(a) * r, y, sin(a) * r), target: t + V3(0, h, 0)))
            } }
        }
        return out
    }
}
