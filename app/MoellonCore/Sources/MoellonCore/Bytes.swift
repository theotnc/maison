import Foundation

/// Tampon d'écriture rapide (texte et binaire petit-boutiste).
public struct ByteBuffer {
    public var bytes: [UInt8] = []
    public init(capacity: Int = 0) { bytes.reserveCapacity(capacity) }
    public var data: Data { Data(bytes) }
    @inline(__always) public mutating func text(_ s: String) { bytes.append(contentsOf: s.utf8) }
    @inline(__always) public mutating func raw(_ d: Data) { bytes.append(contentsOf: d) }
    @inline(__always) public mutating func u8(_ v: UInt8) { bytes.append(v) }
    @inline(__always) public mutating func value<T>(_ v: T) { withUnsafeBytes(of: v) { bytes.append(contentsOf: $0) } }
    @inline(__always) public mutating func array<T>(_ a: [T]) { a.withUnsafeBytes { bytes.append(contentsOf: $0) } }
    public mutating func pad(to n: Int, with v: UInt8 = 0) { while bytes.count % n != 0 { bytes.append(v) } }

    public mutating func int(_ v: Int) {
        if v < 0 { bytes.append(45); uint(UInt64(v.magnitude)) } else { uint(UInt64(v)) }
    }
    private mutating func uint(_ v: UInt64) {
        if v < 10 { bytes.append(48 + UInt8(v)); return }
        let s = bytes.count
        var x = v
        while x > 0 { bytes.append(48 + UInt8(x % 10)); x /= 10 }
        bytes[s...].reverse()
    }
    /// Décimal à virgule fixe, sans zéros inutiles.
    public mutating func fixed(_ v: Float, _ decimals: Int = 4) {
        guard v.isFinite else { bytes.append(48); return }
        var p: Double = 1
        for _ in 0..<decimals { p *= 10 }
        var n = Int64((Double(v) * p).rounded())
        if n == 0 { bytes.append(48); return }
        if n < 0 { bytes.append(45); n = -n }
        let ip = n / Int64(p)
        var fp = n % Int64(p)
        uint(UInt64(ip))
        if fp == 0 { return }
        bytes.append(46)
        let s = bytes.count
        for _ in 0..<decimals { bytes.append(48 + UInt8(fp % 10)); fp /= 10 }
        bytes[s...].reverse()
        while bytes.last == 48 { bytes.removeLast() }
    }
}

/// Archive ZIP écrite au fil de l'eau. Les médias sont stockés tels quels ; le texte peut être compressé
/// si la plateforme fournit `deflate`.
public final class ZipWriter {
    private let handle: FileHandle
    private var offset: UInt64 = 0
    private var central = ByteBuffer()
    private var count = 0
    private let alignment: Int
    private let deflate: ((Data) -> Data?)?
    private static let stored: Set<String> = ["jpg", "jpeg", "png", "glb", "usdz", "mp4", "zip", "heic"]

    public init(url: URL, alignment: Int = 1, deflate: ((Data) -> Data?)? = nil) throws {
        try? FileManager.default.removeItem(at: url)
        guard FileManager.default.createFile(atPath: url.path, contents: nil) else { throw CocoaError(.fileWriteUnknown) }
        handle = try FileHandle(forWritingTo: url)
        self.alignment = alignment; self.deflate = deflate
    }
    public func add(_ name: String, _ data: Data) throws {
        let ext = (name as NSString).pathExtension.lowercased()
        var body = data, method: UInt16 = 0
        if !ZipWriter.stored.contains(ext), data.count > 200, let f = deflate, let z = f(data), z.count < data.count { body = z; method = 8 }
        let crc = data.withUnsafeBytes { CRC32.update(0, $0) }
        guard offset + UInt64(body.count) < 0xFFFF_0000, count < 65_000 else { throw CocoaError(.fileWriteOutOfSpace) }
        let nb = Array(name.utf8)
        var extra = 0
        if alignment > 1 {
            let start = Int(offset) + 30 + nb.count
            extra = (alignment - start % alignment) % alignment
            if extra > 0 && extra < 4 { extra += alignment }
        }
        func common(_ b: inout ByteBuffer) {
            b.value(UInt16(20)); b.value(UInt16(0x0800)); b.value(method)
            b.value(UInt16(0)); b.value(UInt16(0x5A21))          // heure et date fixes : archives reproductibles
            b.value(crc); b.value(UInt32(body.count)); b.value(UInt32(data.count))
            b.value(UInt16(nb.count))
        }
        var h = ByteBuffer()
        h.value(UInt32(0x04034B50)); common(&h); h.value(UInt16(extra)); h.array(nb)
        if extra > 0 { h.value(UInt16(0x1986)); h.value(UInt16(extra - 4)); h.array([UInt8](repeating: 0, count: extra - 4)) }
        central.value(UInt32(0x02014B50)); central.value(UInt16(20)); common(&central)
        central.value(UInt16(0)); central.value(UInt16(0)); central.value(UInt16(0)); central.value(UInt16(0))
        central.value(UInt32(0)); central.value(UInt32(offset)); central.array(nb)
        try handle.write(contentsOf: h.data)
        try handle.write(contentsOf: body)
        offset += UInt64(h.bytes.count + body.count); count += 1
    }
    public func finish() throws {
        var e = ByteBuffer()
        e.value(UInt32(0x06054B50)); e.value(UInt16(0)); e.value(UInt16(0)); e.value(UInt16(count)); e.value(UInt16(count))
        e.value(UInt32(central.bytes.count)); e.value(UInt32(offset)); e.value(UInt16(0))
        try handle.write(contentsOf: central.data)
        try handle.write(contentsOf: e.data)
        try handle.close()
    }
    /// Archive un dossier entier, dans un ordre stable.
    public static func directory(_ dir: URL, to url: URL, root: String? = nil, deflate: ((Data) -> Data?)? = nil,
                                 progress: ((Double) throws -> Void)? = nil) throws {
        let z = try ZipWriter(url: url, deflate: deflate)
        let base = dir.standardizedFileURL.resolvingSymlinksInPath().path
        var files = [String]()
        if let en = FileManager.default.enumerator(atPath: base) {
            for case let f as String in en {
                var d: ObjCBool = false
                if FileManager.default.fileExists(atPath: base + "/" + f, isDirectory: &d), !d.boolValue { files.append(f) }
            }
        }
        files.sort()
        for (i, f) in files.enumerated() {
            try autoreleasepoolIfNeeded { try z.add((root.map { $0 + "/" } ?? "") + f, Data(contentsOf: URL(fileURLWithPath: base + "/" + f), options: .mappedIfSafe)) }
            try progress?(Double(i + 1) / Double(files.count))
        }
        try z.finish()
    }
}

@inline(__always) func autoreleasepoolIfNeeded<T>(_ f: () throws -> T) rethrows -> T {
    #if canImport(ObjectiveC)
    return try autoreleasepool(invoking: f)
    #else
    return try f()
    #endif
}
