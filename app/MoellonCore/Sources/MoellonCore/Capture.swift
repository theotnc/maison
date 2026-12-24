import Foundation

/// Décide quand prendre une photo pendant le scan : assez de déplacement, image nette, suivi correct.
public struct KeyframeSelector: Sendable {
    public struct Rules: Sendable {
        public var distance: Float, angle: Float        // mètres, radians
        public var maxAngularSpeed: Float = 0.9          // rad/s : au-delà, l'image est filée
        public var maxSpeed: Float = 1.3                 // m/s
        public var minInterval: Double = 0.18
        public init(distance: Float, angle: Float) { self.distance = distance; self.angle = angle }
        public init(preset: ScanPreset) {
            switch preset {
            case .interieur: self.init(distance: 0.20, angle: 0.21)
            case .facade: self.init(distance: 0.35, angle: 0.21)
            case .jardin: self.init(distance: 0.45, angle: 0.24)
            }
        }
    }
    public enum Verdict: Equatable, Sendable { case attendre, tropVite, candidate }
    public var rules: Rules
    private var last: (pose: M4, time: Double)?
    private var previous: (pose: M4, time: Double)?
    private var sharp = [Float]()
    public private(set) var speed: Float = 0
    public private(set) var angularSpeed: Float = 0

    public init(rules: Rules) { self.rules = rules }
    public static func angle(_ a: M4, _ b: M4) -> Float {
        let t = dot(a.x, b.x) + dot(a.y, b.y) + dot(a.z, b.z)
        return acos(max(-1, min(1, (t - 1) / 2)))
    }
    /// À appeler à chaque image du suivi.
    public mutating func consider(pose: M4, time: Double) -> Verdict {
        if let p = previous, time > p.time {
            let dt = Float(time - p.time)
            speed = speed * 0.7 + length(pose.t - p.pose.t) / dt * 0.3
            angularSpeed = angularSpeed * 0.7 + KeyframeSelector.angle(pose, p.pose) / dt * 0.3
        }
        previous = (pose, time)
        let fast = angularSpeed > rules.maxAngularSpeed || speed > rules.maxSpeed
        guard let l = last else { return fast ? .tropVite : .candidate }
        guard time - l.time >= rules.minInterval else { return fast ? .tropVite : .attendre }
        let moved = length(pose.t - l.pose.t) / rules.distance + KeyframeSelector.angle(pose, l.pose) / rules.angle
        if moved < 1 { return fast ? .tropVite : .attendre }
        return fast ? .tropVite : .candidate
    }
    /// L'image candidate est-elle assez nette ? Au bout d'un déplacement double, on prend ce qu'on a.
    public mutating func accept(sharpness s: Float, pose: M4, time: Double) -> Bool {
        let ref = sharp.isEmpty ? 0 : sharp.sorted()[sharp.count / 2]
        var late = true
        if let l = last { late = length(pose.t - l.pose.t) / rules.distance + KeyframeSelector.angle(pose, l.pose) / rules.angle > 2 }
        sharp.append(s); if sharp.count > 40 { sharp.removeFirst() }
        guard s >= ref * 0.6 || late else { return false }
        last = (pose, time)
        return true
    }
    /// Netteté ramenée entre 0 et 1 par rapport aux images récentes.
    public func relative(_ s: Float) -> Float {
        let ref = sharp.isEmpty ? s : sharp.sorted()[sharp.count / 2]
        return ref > 0 ? min(1, s / ref * 0.8) : 1
    }
}

/// Carte des surfaces déjà photographiées, par cases de 10 cm : sert à montrer ce qui manque.
public final class CoverageMap: @unchecked Sendable {
    private var cells = [SIMD3<Int32>: UInt8]()
    private let lock = NSLock()
    public let cell: Float
    public init(cell: Float = 0.10) { self.cell = cell }
    @inline(__always) private func key(_ p: V3) -> SIMD3<Int32> { let q = (p / cell).rounded(.down); return SIMD3(Int32(q.x), Int32(q.y), Int32(q.z)) }
    public var count: Int { lock.lock(); defer { lock.unlock() }; return cells.count }
    /// Aire approximative couverte, en m².
    public var area: Float { Float(count) * cell * cell * 0.62 }
    public func removeAll() { lock.lock(); cells.removeAll(); lock.unlock() }

    public func add(_ d: DepthMap, pose: M4, intrinsics full: Intrinsics, maxDepth: Float) {
        let k = full.scaled(toWidth: d.width, height: d.height)
        var keys = Set<SIMD3<Int32>>()
        let step = 2
        func point(_ x: Int, _ y: Int) -> V3? {
            guard x < d.width, y < d.height else { return nil }
            let i = y * d.width + x, z = d.z[i]
            guard z > 0.1, z < maxDepth, d.confidence[i] > 0 else { return nil }
            return pose.point(V3((Float(x) + 0.5 - k.cx) / k.fx * z, -(Float(y) + 0.5 - k.cy) / k.fy * z, -z))
        }
        var row = (0..<d.width / step + 1).map { point($0 * step, 0) }
        for y in stride(from: 0, to: d.height, by: step) {
            let below = (0..<row.count).map { point($0 * step, y + step) }
            for x in row.indices {
                guard let p = row[x] else { continue }
                keys.insert(key(p))
                // Au loin ou en biais, deux mesures voisines s'écartent de plus d'une case : on relie celles d'une même surface.
                for q in [x + 1 < row.count ? row[x + 1] : nil, below[x], x + 1 < row.count ? below[x + 1] : nil] {
                    guard let q else { continue }
                    let l = length(q - p), n = Int(l / (cell * 0.6))
                    if n > 0 && l < 0.4 { for j in 1...n { keys.insert(key(p + (q - p) * (Float(j) / Float(n + 1)))) } }
                }
            }
            row = below
        }
        lock.lock(); for c in keys { cells[c] = min(250, (cells[c] ?? 0) + 1) }; lock.unlock()
    }
    /// Vue de dessus : cases de 20 cm couvertes, pour la carte affichée pendant le scan.
    public func footprint() -> [SIMD2<Int32>] {
        lock.lock(); defer { lock.unlock() }
        var o = Set<SIMD2<Int32>>()
        for k in cells.keys { o.insert(SIMD2(k.x >> 1, k.z >> 1)) }
        return Array(o)
    }
    /// Nombre de photos voyant ce point, cases voisines comprises.
    public func value(at p: V3) -> UInt8 {
        lock.lock(); defer { lock.unlock() }
        return unlocked(p)
    }
    @inline(__always) private func unlocked(_ p: V3) -> UInt8 {
        let k = key(p)
        if let v = cells[k] { return v }
        let f = p / cell - (p / cell).rounded(.down)
        for a in 0..<3 {
            var n = k
            n[a] += f[a] > 0.5 ? 1 : -1
            if let v = cells[n] { return v }
        }
        return 0
    }
    /// Remplit un octet par sommet : 0 à photographier, 255 vu au moins trois fois.
    public func fill(_ out: UnsafeMutablePointer<UInt8>, count: Int, position: (Int) -> V3) {
        lock.lock(); defer { lock.unlock() }
        for i in 0..<count { out[i] = UInt8(min(3, Int(unlocked(position(i)))) * 85) }
    }
}

/// Recale le repère du scan sur le nord magnétique en comparant ARKit et la boussole.
public struct NorthEstimator: Sendable {
    private var c: Float = 0, s: Float = 0, n: Float = 0
    public init() {}
    /// `rotation` : 9 valeurs en lignes de la matrice d'attitude CoreMotion (repère X nord magnétique, Z vertical).
    /// `gravity` : gravité dans le repère de l'appareil. Elle départage les deux conventions possibles de la matrice.
    public mutating func add(rotation r: [Float], gravity g: V3, cameraForward f: V3) {
        guard r.count == 9, length(g) > 0.5 else { return }
        func rows(_ v: V3) -> V3 { V3(r[0] * v.x + r[1] * v.y + r[2] * v.z, r[3] * v.x + r[4] * v.y + r[5] * v.z, r[6] * v.x + r[7] * v.y + r[8] * v.z) }
        func cols(_ v: V3) -> V3 { V3(r[0] * v.x + r[3] * v.y + r[6] * v.z, r[1] * v.x + r[4] * v.y + r[7] * v.z, r[2] * v.x + r[5] * v.y + r[8] * v.z) }
        let down = V3(0, 0, -1), g = normalize(g)
        let a = rows(g), b = cols(g)
        let useRows = length(a - down) < length(b - down)
        guard length((useRows ? a : b) - down) < 0.25 else { return }
        // La caméra arrière regarde vers -Z de l'appareil.
        let d = useRows ? rows(V3(0, 0, -1)) : cols(V3(0, 0, -1))
        let h = (d.x * d.x + d.y * d.y).squareRoot(), hf = (f.x * f.x + f.z * f.z).squareRoot()
        guard h > 0.5, hf > 0.5 else { return }                 // regard trop vertical : direction imprécise
        let az = atan2(-d.y, d.x) - atan2(f.x, -f.z)            // Y vers l'ouest dans ce repère
        c += cos(az); s += sin(az); n += 1
    }
    public var samples: Int { Int(n) }
    /// Concordance des relevés, 0…1. Faible près de masses métalliques.
    public var quality: Float { n > 0 ? (c * c + s * s).squareRoot() / n : 0 }
    /// Azimut en degrés de l'axe -Z du scan ; `nil` si les relevés sont trop rares ou incohérents.
    public var azimuth: Float? {
        guard n >= 30, quality > 0.9 else { return nil }
        let a = atan2(s, c) * 180 / .pi
        return a < 0 ? a + 360 : a
    }
}

/// Netteté d'une image de luminance : énergie du laplacien sur une grille éparse.
public func sharpness(luma p: UnsafePointer<UInt8>, width w: Int, height h: Int, bytesPerRow b: Int) -> Float {
    var sum: Float = 0, n: Float = 0, mean: Float = 0
    var y = 8
    while y < h - 8 {
        var x = 8
        while x < w - 8 {
            let i = y * b + x
            let c = Float(p[i])
            let l = 4 * c - Float(p[i - 2]) - Float(p[i + 2]) - Float(p[i - 2 * b]) - Float(p[i + 2 * b])
            sum += l * l; mean += c; n += 1
            x += 7
        }
        y += 7
    }
    guard n > 0 else { return 0 }
    return (sum / n).squareRoot() / (mean / n + 12)      // insensible à la luminosité
}
