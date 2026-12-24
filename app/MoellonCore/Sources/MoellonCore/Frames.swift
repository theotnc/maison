import Foundation

/// Paramètres internes d'une caméra sténopé, en pixels de l'image `width`×`height`.
public struct Intrinsics: Codable, Equatable, Sendable {
    public var fx: Float, fy: Float, cx: Float, cy: Float
    public var width: Int, height: Int
    public init(fx: Float, fy: Float, cx: Float, cy: Float, width: Int, height: Int) {
        self.fx = fx; self.fy = fy; self.cx = cx; self.cy = cy; self.width = width; self.height = height
    }
    public func scaled(toWidth w: Int, height h: Int) -> Intrinsics {
        let sx = Float(w) / Float(width), sy = Float(h) / Float(height)
        return Intrinsics(fx: fx * sx, fy: fy * sy, cx: cx * sx, cy: cy * sy, width: w, height: h)
    }
}

/// Image clé : une photo, sa carte de profondeur et sa position dans l'espace.
/// La pose suit la convention ARKit (x à droite, y en haut, regard vers -z), en mètres, Y vertical.
public struct Keyframe: Codable, Sendable, Identifiable {
    public var id: Int
    public var time: Double
    public var pose: M4
    public var intrinsics: Intrinsics
    public var depthWidth: Int, depthHeight: Int
    /// Netteté relative, 0…1.
    public var sharpness: Float
    /// Quantité de lumière reçue par le capteur (durée × sensibilité), pour l'harmonisation des couleurs.
    public var exposure: Float
    /// Ancre ARKit de référence et pose relative à celle-ci : permet de corriger la dérive après coup.
    public var anchor: String?
    public var anchorRelative: M4?
    /// Faux : image prise en suivi dégradé, gardée pour mémoire mais ignorée au traitement.
    public var usable: Bool

    public init(id: Int, time: Double, pose: M4, intrinsics: Intrinsics, depthWidth: Int, depthHeight: Int,
                sharpness: Float = 1, exposure: Float = 1, anchor: String? = nil, anchorRelative: M4? = nil, usable: Bool = true) {
        self.id = id; self.time = time; self.pose = pose; self.intrinsics = intrinsics
        self.depthWidth = depthWidth; self.depthHeight = depthHeight
        self.sharpness = sharpness; self.exposure = exposure
        self.anchor = anchor; self.anchorRelative = anchorRelative; self.usable = usable
    }

    public static func stem(_ id: Int) -> String {
        let s = String(id)
        return String(repeating: "0", count: max(0, 5 - s.count)) + s
    }
    public var stem: String { Keyframe.stem(id) }

    /// Projette un point du monde ; `nil` s'il est derrière la caméra. Renvoie (u, v, distance axiale).
    public func project(_ p: V3) -> V3? {
        let q = pose.rigidInverse.point(p)
        let z = -q.z
        guard z > 0.01 else { return nil }
        return V3(intrinsics.fx * q.x / z + intrinsics.cx, intrinsics.cy - intrinsics.fy * q.y / z, z)
    }
}

/// Profondeur en mètres (0 = inconnue) et confiance ARKit 0…2.
public struct DepthMap: Sendable {
    public let width: Int, height: Int
    public var z: [Float]
    public var confidence: [UInt8]
    public init(width: Int, height: Int, z: [Float], confidence: [UInt8]) {
        precondition(z.count == width * height && confidence.count == z.count)
        self.width = width; self.height = height; self.z = z; self.confidence = confidence
    }

    /// Format disque : UInt16 millimètres puis UInt8 confiance.
    public func encoded() -> Data {
        var d = Data(capacity: z.count * 3)
        var mm = [UInt16](repeating: 0, count: z.count)
        for i in 0..<z.count { let v = z[i]; mm[i] = v.isFinite && v > 0 ? UInt16(min(65535, v * 1000 + 0.5)) : 0 }
        mm.withUnsafeBytes { d.append(contentsOf: $0) }
        d.append(contentsOf: confidence)
        return d
    }
    public init?(data: Data, width: Int, height: Int) {
        let n = width * height
        guard n > 0, data.count == n * 3 else { return nil }
        var z = [Float](repeating: 0, count: n), c = [UInt8](repeating: 0, count: n)
        data.withUnsafeBytes { raw in
            for i in 0..<n { z[i] = Float(raw.loadUnaligned(fromByteOffset: i * 2, as: UInt16.self)) * 0.001 }
            for i in 0..<n { c[i] = raw[n * 2 + i] }
        }
        self.init(width: width, height: height, z: z, confidence: c)
    }
    public var millimetres: [UInt16] { z.map { $0.isFinite && $0 > 0 ? UInt16(min(65535, $0 * 1000 + 0.5)) : 0 } }
}

/// Accès aux données d'une capture, quel que soit leur stockage.
public protocol FrameSource: Sendable {
    var frames: [Keyframe] { get }
    func depth(_ index: Int) -> DepthMap?
    func color(_ index: Int, maxDimension: Int) -> ImageRGBA?
}
