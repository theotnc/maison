import Foundation
import ImageIO
import UniformTypeIdentifiers
import CoreGraphics
import Compression
import MoellonCore

/// Lecture et écriture d'images par ImageIO, pour le moteur.
struct AppleEncoder: ImageEncoder {
    enum Erreur: Error { case encodage }

    static func cgImage(_ im: ImageRGBA) -> CGImage? {
        guard let p = CGDataProvider(data: Data(im.px) as CFData) else { return nil }
        return CGImage(width: im.width, height: im.height, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: im.width * 4,
                       space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipLast.rawValue),
                       provider: p, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    }
    static func encode(_ cg: CGImage, type: UTType, quality: Double? = nil) throws -> Data {
        let d = NSMutableData()
        guard let dst = CGImageDestinationCreateWithData(d, type.identifier as CFString, 1, nil) else { throw Erreur.encodage }
        CGImageDestinationAddImage(dst, cg, quality.map { [kCGImageDestinationLossyCompressionQuality: $0] as CFDictionary })
        guard CGImageDestinationFinalize(dst) else { throw Erreur.encodage }
        return d as Data
    }
    func jpeg(_ image: ImageRGBA, quality: Double) throws -> Data {
        guard let c = AppleEncoder.cgImage(image) else { throw Erreur.encodage }
        return try AppleEncoder.encode(c, type: .jpeg, quality: quality)
    }
    func png(_ image: ImageRGBA) throws -> Data {
        guard let c = AppleEncoder.cgImage(image) else { throw Erreur.encodage }
        return try AppleEncoder.encode(c, type: .png)
    }
    func gray16(_ v: [UInt16], width: Int, height: Int) throws -> Data {
        let d = v.map { $0.bigEndian }.withUnsafeBytes { Data($0) }
        guard let p = CGDataProvider(data: d as CFData),
              let c = CGImage(width: width, height: height, bitsPerComponent: 16, bitsPerPixel: 16, bytesPerRow: width * 2,
                              space: CGColorSpace(name: CGColorSpace.linearGray)!, bitmapInfo: [.byteOrder16Big], provider: p, decode: nil, shouldInterpolate: false, intent: .defaultIntent)
        else { throw Erreur.encodage }
        return try AppleEncoder.encode(c, type: .png)
    }
    func resizedJPEG(_ data: Data, maxDimension: Int, quality: Double) throws -> Data {
        guard let s = CGImageSourceCreateWithData(data as CFData, nil), let c = AppleEncoder.thumbnail(s, maxDimension) else { throw Erreur.encodage }
        return try AppleEncoder.encode(c, type: .jpeg, quality: quality)
    }
    static func thumbnail(_ s: CGImageSource, _ maxDimension: Int) -> CGImage? {
        CGImageSourceCreateThumbnailAtIndex(s, 0, [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceThumbnailMaxPixelSize: maxDimension,
                                                   kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
    }
    /// Décode en RGBA, à la dimension demandée au plus.
    static func decode(_ s: CGImageSource, _ maxDimension: Int) -> ImageRGBA? {
        guard let c = thumbnail(s, maxDimension) else { return nil }
        let w = c.width, h = c.height
        var px = [UInt8](repeating: 255, count: w * h * 4)
        let ok = px.withUnsafeMutableBytes { b -> Bool in
            guard let g = CGContext(data: b.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                                    space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return false }
            g.draw(c, in: CGRect(x: 0, y: 0, width: w, height: h))
            return true
        }
        return ok ? ImageRGBA(width: w, height: h, px: px) : nil
    }
    @Sendable static func decode(_ u: URL, _ maxDimension: Int) -> ImageRGBA? {
        autoreleasepool { CGImageSourceCreateWithURL(u as CFURL, nil).flatMap { decode($0, maxDimension) } }
    }
    static func decode(_ d: Data, _ maxDimension: Int = 1 << 14) -> ImageRGBA? {
        autoreleasepool { CGImageSourceCreateWithData(d as CFData, nil).flatMap { decode($0, maxDimension) } }
    }
    /// Compression « deflate » brute des archives ZIP.
    static func deflate(_ d: Data) -> Data? {
        guard d.count > 64 else { return nil }
        var out = Data(count: d.count)
        let n = out.withUnsafeMutableBytes { o in d.withUnsafeBytes { i in
            compression_encode_buffer(o.bindMemory(to: UInt8.self).baseAddress!, d.count, i.bindMemory(to: UInt8.self).baseAddress!, d.count, nil, COMPRESSION_ZLIB)
        } }
        return n > 0 ? out.prefix(n) : nil
    }
}
