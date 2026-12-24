import Foundation

/// Image RGBA 8 bits, origine en haut à gauche.
public struct ImageRGBA: Sendable {
    public let width: Int, height: Int
    public var px: [UInt8]
    public init(width: Int, height: Int, fill: (UInt8, UInt8, UInt8, UInt8) = (0, 0, 0, 255)) {
        self.width = width; self.height = height
        px = [UInt8](repeating: 0, count: width * height * 4)
        px.withUnsafeMutableBytes { raw in
            let p = raw.bindMemory(to: UInt32.self)
            let v = UInt32(fill.0) | UInt32(fill.1) << 8 | UInt32(fill.2) << 16 | UInt32(fill.3) << 24
            for i in 0..<p.count { p[i] = v }
        }
    }
    public init(width: Int, height: Int, px: [UInt8]) {
        precondition(px.count == width * height * 4)
        self.width = width; self.height = height; self.px = px
    }
    /// Couleur 0…255 par interpolation bilinéaire, coordonnées en pixels (centre du pixel à +0,5).
    public func sample(_ x: Float, _ y: Float) -> V3 {
        px.withUnsafeBufferPointer { ImageRGBA.sample($0.baseAddress!, width, height, x, y) }
    }
    @inlinable @inline(__always)
    public static func sample(_ p: UnsafePointer<UInt8>, _ w: Int, _ h: Int, _ x: Float, _ y: Float) -> V3 {
        let fx = Swift.min(Swift.max(x - 0.5, 0), Float(w - 1)), fy = Swift.min(Swift.max(y - 0.5, 0), Float(h - 1))
        let x0 = Int(fx), y0 = Int(fy)
        let x1 = Swift.min(x0 + 1, w - 1), y1 = Swift.min(y0 + 1, h - 1)
        let tx = fx - Float(x0), ty = fy - Float(y0)
        @inline(__always) func c(_ xx: Int, _ yy: Int) -> V3 {
            let q = p + (yy * w + xx) * 4
            return V3(Float(q[0]), Float(q[1]), Float(q[2]))
        }
        let a = c(x0, y0) * (1 - tx) + c(x1, y0) * tx
        let b = c(x0, y1) * (1 - tx) + c(x1, y1) * tx
        return a * (1 - ty) + b * ty
    }
    public func reduced(maxDimension m: Int) -> ImageRGBA {
        let s = Swift.max(width, height)
        guard s > m else { return self }
        let k = Float(m) / Float(s)
        let w = Swift.max(1, Int((Float(width) * k).rounded())), h = Swift.max(1, Int((Float(height) * k).rounded()))
        var out = ImageRGBA(width: w, height: h)
        let sw = width, sh = height
        px.withUnsafeBufferPointer { sb in
            out.px.withUnsafeMutableBufferPointer { db in
                let s = sb.baseAddress!, d = SharedPtr(db.baseAddress!)
                parallelRanges(h, grain: 16) { a, b in
                    for y in a..<b {
                        let y0 = y * sh / h, y1 = Swift.max(y0 + 1, (y + 1) * sh / h)
                        for x in 0..<w {
                            let x0 = x * sw / w, x1 = Swift.max(x0 + 1, (x + 1) * sw / w)
                            var r = 0, g = 0, bl = 0
                            for yy in y0..<y1 { for xx in x0..<x1 {
                                let q = s + (yy * sw + xx) * 4
                                r += Int(q[0]); g += Int(q[1]); bl += Int(q[2])
                            } }
                            let n = (y1 - y0) * (x1 - x0), o = (y * w + x) * 4
                            d[o] = UInt8(r / n); d[o + 1] = UInt8(g / n); d[o + 2] = UInt8(bl / n); d[o + 3] = 255
                        }
                    }
                }
            }
        }
        return out
    }
}

/// Encodage JPEG/PNG fourni par la plateforme (ImageIO sur iPad).
public protocol ImageEncoder: Sendable {
    func jpeg(_ image: ImageRGBA, quality: Double) throws -> Data
    func png(_ image: ImageRGBA) throws -> Data
    /// Image déjà encodée, éventuellement réduite. `nil` si le fichier est illisible.
    func resizedJPEG(_ data: Data, maxDimension: Int, quality: Double) throws -> Data
    /// PNG 16 bits en niveaux de gris.
    func gray16(_ v: [UInt16], width: Int, height: Int) throws -> Data
}
extension ImageEncoder {
    public func gray16(_ v: [UInt16], width: Int, height: Int) throws -> Data { PNGWriter.gray16(v, width: width, height: height) }
}

/// PNG sans compression : suffisant pour les tests et indépendant de la plateforme.
public enum PNGWriter {
    public static func rgba(_ im: ImageRGBA) -> Data {
        encode(width: im.width, height: im.height, depth: 8, color: 6, rowBytes: im.width * 4) { row, out in
            out.append(contentsOf: im.px[(row * im.width * 4)..<((row + 1) * im.width * 4)])
        }
    }
    /// Niveaux de gris 16 bits (profondeur en millimètres).
    public static func gray16(_ v: [UInt16], width: Int, height: Int) -> Data {
        encode(width: width, height: height, depth: 16, color: 0, rowBytes: width * 2) { row, out in
            for x in 0..<width {
                let s = v[row * width + x]
                out.append(UInt8(s >> 8)); out.append(UInt8(s & 255))
            }
        }
    }
    private static func encode(width: Int, height: Int, depth: UInt8, color: UInt8, rowBytes: Int,
                               row: (Int, inout [UInt8]) -> Void) -> Data {
        var raw = [UInt8](); raw.reserveCapacity(height * (rowBytes + 1))
        for y in 0..<height { raw.append(0); row(y, &raw) }
        var z: [UInt8] = [0x78, 0x01]
        z.reserveCapacity(raw.count + raw.count / 65535 * 5 + 16)
        var i = 0
        repeat {
            let n = Swift.min(65535, raw.count - i)
            z.append(i + n >= raw.count ? 1 : 0)
            z.append(UInt8(n & 255)); z.append(UInt8(n >> 8))
            z.append(UInt8(~n & 255)); z.append(UInt8((~n >> 8) & 255))
            z.append(contentsOf: raw[i..<(i + n)])
            i += n
        } while i < raw.count
        var a: UInt32 = 1, b: UInt32 = 0
        for v in raw { a = (a + UInt32(v)) % 65521; b = (b + a) % 65521 }
        z.append(contentsOf: be(b << 16 | a))
        var out = Data([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
        func chunk(_ type: String, _ d: [UInt8]) {
            let body = Array(type.utf8) + d
            out.append(contentsOf: be(UInt32(d.count))); out.append(contentsOf: body)
            out.append(contentsOf: be(CRC32.checksum(body)))
        }
        chunk("IHDR", be(UInt32(width)) + be(UInt32(height)) + [depth, color, 0, 0, 0])
        chunk("IDAT", z)
        chunk("IEND", [])
        return out
    }
    private static func be(_ v: UInt32) -> [UInt8] { [UInt8(v >> 24), UInt8(v >> 16 & 255), UInt8(v >> 8 & 255), UInt8(v & 255)] }
}

public enum CRC32 {
    // Tables « slicing-by-8 » : les textures et photos pèsent plusieurs centaines de Mo.
    private static let tables: [[UInt32]] = {
        var t = [[UInt32]](repeating: [UInt32](repeating: 0, count: 256), count: 8)
        for i in 0..<256 {
            var c = UInt32(i)
            for _ in 0..<8 { c = c & 1 != 0 ? 0xEDB88320 ^ (c >> 1) : c >> 1 }
            t[0][i] = c
        }
        for i in 0..<256 { for k in 1..<8 { t[k][i] = (t[k - 1][i] >> 8) ^ t[0][Int(t[k - 1][i] & 255)] } }
        return t
    }()
    private static let flat: [UInt32] = tables.flatMap { $0 }

    public static func update(_ crc: UInt32, _ raw: UnsafeRawBufferPointer) -> UInt32 {
        guard let base = raw.baseAddress else { return crc }
        var c = ~crc
        var i = 0
        let n = raw.count
        flat.withUnsafeBufferPointer { t in
            while i + 8 <= n {
                let lo = base.loadUnaligned(fromByteOffset: i, as: UInt32.self) ^ c
                let hi = base.loadUnaligned(fromByteOffset: i + 4, as: UInt32.self)
                let a = t[1792 + Int(lo & 255)] ^ t[1536 + Int(lo >> 8 & 255)]
                let b = t[1280 + Int(lo >> 16 & 255)] ^ t[1024 + Int(lo >> 24)]
                let d = t[768 + Int(hi & 255)] ^ t[512 + Int(hi >> 8 & 255)]
                let e = t[256 + Int(hi >> 16 & 255)] ^ t[Int(hi >> 24)]
                c = a ^ b ^ d ^ e
                i += 8
            }
            while i < n {
                c = t[Int((c ^ UInt32(base.load(fromByteOffset: i, as: UInt8.self))) & 255)] ^ (c >> 8)
                i += 1
            }
        }
        return ~c
    }
    public static func checksum(_ b: [UInt8]) -> UInt32 { b.withUnsafeBytes { update(0, $0) } }
    public static func checksum(_ d: Data) -> UInt32 { d.withUnsafeBytes { update(0, $0) } }
}
