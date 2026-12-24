import Foundation
import Dispatch

public typealias V2 = SIMD2<Float>
public typealias V3 = SIMD3<Float>
public typealias V4 = SIMD4<Float>
public typealias Tri = SIMD3<UInt32>

@inlinable @inline(__always) public func dot(_ a: V3, _ b: V3) -> Float { a.x * b.x + a.y * b.y + a.z * b.z }
@inlinable @inline(__always) public func dot(_ a: V2, _ b: V2) -> Float { a.x * b.x + a.y * b.y }
@inlinable @inline(__always) public func cross(_ a: V3, _ b: V3) -> V3 {
    V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)
}
@inlinable @inline(__always) public func length(_ a: V3) -> Float { dot(a, a).squareRoot() }
@inlinable @inline(__always) public func length(_ a: V2) -> Float { dot(a, a).squareRoot() }
@inlinable @inline(__always) public func normalize(_ a: V3) -> V3 {
    let l = length(a)
    return l > 1e-20 ? a / l : V3(0, 0, 0)
}
@inlinable @inline(__always) public func mix(_ a: V3, _ b: V3, _ t: Float) -> V3 { a + (b - a) * t }
@inlinable @inline(__always) public func clamp(_ x: Float, _ a: Float, _ b: Float) -> Float { min(max(x, a), b) }
@inlinable @inline(__always) public func smoothstep(_ a: Float, _ b: Float, _ x: Float) -> Float {
    let t = clamp((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
}

/// Matrice 4×4 en colonnes, même disposition mémoire que `simd_float4x4`.
public struct M4: Codable, Equatable, Sendable {
    public var c0: V4, c1: V4, c2: V4, c3: V4

    @inlinable public init(_ c0: V4, _ c1: V4, _ c2: V4, _ c3: V4) {
        self.c0 = c0; self.c1 = c1; self.c2 = c2; self.c3 = c3
    }
    public static let identity = M4(V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(0, 0, 0, 1))

    @inlinable public init(x: V3, y: V3, z: V3, t: V3) {
        self.init(V4(x, 0), V4(y, 0), V4(z, 0), V4(t, 1))
    }
    /// 16 valeurs en colonnes.
    public init?(columnMajor a: [Float]) {
        guard a.count == 16 else { return nil }
        self.init(V4(a[0], a[1], a[2], a[3]), V4(a[4], a[5], a[6], a[7]),
                  V4(a[8], a[9], a[10], a[11]), V4(a[12], a[13], a[14], a[15]))
    }
    public var columnMajor: [Float] { [c0, c1, c2, c3].flatMap { [$0.x, $0.y, $0.z, $0.w] } }
    /// 4 lignes, comme attendu par numpy, Nerfstudio, Blender.
    public var rows: [[Float]] {
        (0..<4).map { [c0[$0], c1[$0], c2[$0], c3[$0]] }
    }

    @inlinable public var x: V3 { V3(c0.x, c0.y, c0.z) }
    @inlinable public var y: V3 { V3(c1.x, c1.y, c1.z) }
    @inlinable public var z: V3 { V3(c2.x, c2.y, c2.z) }
    @inlinable public var t: V3 { V3(c3.x, c3.y, c3.z) }

    @inlinable @inline(__always) public func point(_ p: V3) -> V3 { x * p.x + y * p.y + z * p.z + t }
    @inlinable @inline(__always) public func direction(_ p: V3) -> V3 { x * p.x + y * p.y + z * p.z }
    @inlinable public func apply(_ v: V4) -> V4 { c0 * v.x + c1 * v.y + c2 * v.z + c3 * v.w }

    @inlinable public static func * (a: M4, b: M4) -> M4 {
        M4(a.apply(b.c0), a.apply(b.c1), a.apply(b.c2), a.apply(b.c3))
    }
    /// Inverse d'une transformation rigide (rotation + translation).
    @inlinable public var rigidInverse: M4 {
        let rx = V3(x.x, y.x, z.x), ry = V3(x.y, y.y, z.y), rz = V3(x.z, y.z, z.z)
        return M4(x: rx, y: ry, z: rz, t: V3(-dot(x, t), -dot(y, t), -dot(z, t)))
    }

    public static func translation(_ t: V3) -> M4 { M4(x: V3(1, 0, 0), y: V3(0, 1, 0), z: V3(0, 0, 1), t: t) }
    public static func rotationY(_ a: Float) -> M4 {
        let c = Foundation.cos(a), s = Foundation.sin(a)
        return M4(x: V3(c, 0, -s), y: V3(0, 1, 0), z: V3(s, 0, c), t: V3(0, 0, 0))
    }
    /// Pose de caméra (caméra → monde), convention ARKit : x à droite, y en haut, regard vers -z.
    public static func lookAt(eye: V3, target: V3, up: V3 = V3(0, 1, 0)) -> M4 {
        let z = normalize(eye - target)
        var x = cross(up, z)
        if length(x) < 1e-5 { x = V3(1, 0, 0) }
        x = normalize(x)
        return M4(x: x, y: cross(z, x), z: z, t: eye)
    }
    /// Projection perspective, profondeur 0…1 (Metal).
    public static func perspective(fovY: Float, aspect: Float, near: Float, far: Float) -> M4 {
        let ys = 1 / Foundation.tan(fovY * 0.5), xs = ys / aspect, zs = far / (near - far)
        return M4(V4(xs, 0, 0, 0), V4(0, ys, 0, 0), V4(0, 0, zs, -1), V4(0, 0, zs * near, 0))
    }
    public static func orthographic(width: Float, height: Float, near: Float, far: Float) -> M4 {
        M4(V4(2 / width, 0, 0, 0), V4(0, 2 / height, 0, 0),
           V4(0, 0, 1 / (near - far), 0), V4(0, 0, near / (near - far), 1))
    }
}

/// Quaternion unitaire (x, y, z, w).
public struct Quat: Sendable, Equatable {
    public var v: V4
    public init(_ v: V4) { self.v = v }
    public init(_ m: M4) {
        let m00 = m.c0.x, m10 = m.c0.y, m20 = m.c0.z
        let m01 = m.c1.x, m11 = m.c1.y, m21 = m.c1.z
        let m02 = m.c2.x, m12 = m.c2.y, m22 = m.c2.z
        let tr = m00 + m11 + m22
        var q: V4
        if tr > 0 {
            let s = (tr + 1).squareRoot() * 2
            q = V4((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, s / 4)
        } else if m00 > m11 && m00 > m22 {
            let s = (1 + m00 - m11 - m22).squareRoot() * 2
            q = V4(s / 4, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
        } else if m11 > m22 {
            let s = (1 + m11 - m00 - m22).squareRoot() * 2
            q = V4((m01 + m10) / s, s / 4, (m12 + m21) / s, (m02 - m20) / s)
        } else {
            let s = (1 + m22 - m00 - m11).squareRoot() * 2
            q = V4((m02 + m20) / s, (m12 + m21) / s, s / 4, (m10 - m01) / s)
        }
        let l = (q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w).squareRoot()
        q /= l
        v = q
    }
    public func matrix(t: V3 = V3(0, 0, 0)) -> M4 {
        let x = v.x, y = v.y, z = v.z, w = v.w
        return M4(x: V3(1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)),
                  y: V3(2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)),
                  z: V3(2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)), t: t)
    }
    public static func slerp(_ a: Quat, _ b: Quat, _ t: Float) -> Quat {
        var d = (a.v * b.v).sum()
        var bv = b.v
        if d < 0 { d = -d; bv = -bv }
        if d > 0.9995 {
            let r = a.v + (bv - a.v) * t
            return Quat(r / (r * r).sum().squareRoot())
        }
        let th = acos(d), s = sin(th)
        return Quat(a.v * (sin((1 - t) * th) / s) + bv * (sin(t * th) / s))
    }
}

public struct Bounds: Codable, Equatable, Sendable {
    public var min: V3, max: V3
    public init(min: V3, max: V3) { self.min = min; self.max = max }
    public static let empty = Bounds(min: V3(repeating: .greatestFiniteMagnitude), max: V3(repeating: -.greatestFiniteMagnitude))
    public init<S: Sequence>(_ pts: S) where S.Element == V3 {
        self = .empty
        for p in pts { insert(p) }
    }
    @inlinable public mutating func insert(_ p: V3) {
        min = pointwiseMin(min, p); max = pointwiseMax(max, p)
    }
    public var isEmpty: Bool { min.x > max.x }
    public var size: V3 { isEmpty ? V3(0, 0, 0) : max - min }
    public var center: V3 { isEmpty ? V3(0, 0, 0) : (min + max) * 0.5 }
    public func contains(_ p: V3) -> Bool {
        p.x >= min.x && p.y >= min.y && p.z >= min.z && p.x <= max.x && p.y <= max.y && p.z <= max.z
    }
}

/// Boucle parallèle par tranches ; `body(début, fin)`.
public func parallelRanges(_ n: Int, grain: Int = 1024, _ body: @escaping (Int, Int) -> Void) {
    guard n > 0 else { return }
    let chunks = (n + grain - 1) / grain
    if chunks == 1 { body(0, n); return }
    DispatchQueue.concurrentPerform(iterations: chunks) { c in
        body(c * grain, Swift.min(n, (c + 1) * grain))
    }
}

/// Partage d'un pointeur entre fils d'exécution (chaque fil écrit dans sa propre zone).
public struct SharedPtr<T>: @unchecked Sendable {
    public let p: UnsafeMutablePointer<T>
    @inlinable public init(_ p: UnsafeMutablePointer<T>) { self.p = p }
    @inlinable public subscript(i: Int) -> T {
        get { p[i] }
        nonmutating set { p[i] = newValue }
    }
}

public struct Annulation: Error { public init() {} }

/// Suivi d'avancement et annulation des traitements longs.
public final class Progression: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    private let handler: @Sendable (Double, String) -> Void
    private var base = 0.0, span = 1.0, label = ""
    public init(_ handler: @escaping @Sendable (Double, String) -> Void = { _, _ in }) { self.handler = handler }
    public func cancel() { lock.lock(); cancelled = true; lock.unlock() }
    public var isCancelled: Bool { lock.lock(); defer { lock.unlock() }; return cancelled }
    public func step(_ label: String, from: Double, to: Double) throws {
        if isCancelled { throw Annulation() }
        lock.lock(); base = from; span = to - from; self.label = label; lock.unlock()
        handler(from, label)
    }
    public func update(_ f: Double) throws {
        if isCancelled { throw Annulation() }
        lock.lock(); let v = base + span * Swift.min(1, Swift.max(0, f)), l = label; lock.unlock()
        handler(v, l)
    }
}
