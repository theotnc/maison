import Foundation

/// Petite police matricielle 5×7 et tracés simples, pour coter les images sans dépendre de la plateforme.
public struct Drawing {
    private static let font: [Character: [UInt8]] = [
        "-": [8, 8, 8, 8, 8], ".": [0, 0x60, 0x60, 0, 0], "/": [0x20, 0x10, 8, 4, 2], ":": [0, 0, 0x14, 0, 0], "+": [8, 8, 0x3E, 8, 8], "=": [0x14, 0x14, 0x14, 0x14, 0x14],
        "0": [0x3E, 0x51, 0x49, 0x45, 0x3E], "1": [0, 0x42, 0x7F, 0x40, 0], "2": [0x72, 0x49, 0x49, 0x49, 0x46], "3": [0x21, 0x41, 0x49, 0x4D, 0x33],
        "4": [0x18, 0x14, 0x12, 0x7F, 0x10], "5": [0x27, 0x45, 0x45, 0x45, 0x39], "6": [0x3C, 0x4A, 0x49, 0x49, 0x31], "7": [0x41, 0x21, 0x11, 9, 7],
        "8": [0x36, 0x49, 0x49, 0x49, 0x36], "9": [0x46, 0x49, 0x49, 0x29, 0x1E],
        "A": [0x7C, 0x12, 0x11, 0x12, 0x7C], "B": [0x7F, 0x49, 0x49, 0x49, 0x36], "C": [0x3E, 0x41, 0x41, 0x41, 0x22], "D": [0x7F, 0x41, 0x41, 0x41, 0x3E],
        "E": [0x7F, 0x49, 0x49, 0x49, 0x41], "F": [0x7F, 9, 9, 9, 1], "G": [0x3E, 0x41, 0x41, 0x51, 0x73], "H": [0x7F, 8, 8, 8, 0x7F], "I": [0, 0x41, 0x7F, 0x41, 0],
        "J": [0x20, 0x40, 0x41, 0x3F, 1], "K": [0x7F, 8, 0x14, 0x22, 0x41], "L": [0x7F, 0x40, 0x40, 0x40, 0x40], "M": [0x7F, 2, 0x1C, 2, 0x7F], "N": [0x7F, 4, 8, 0x10, 0x7F],
        "O": [0x3E, 0x41, 0x41, 0x41, 0x3E], "P": [0x7F, 9, 9, 9, 6], "Q": [0x3E, 0x41, 0x51, 0x21, 0x5E], "R": [0x7F, 9, 0x19, 0x29, 0x46], "S": [0x26, 0x49, 0x49, 0x49, 0x32],
        "T": [3, 1, 0x7F, 1, 3], "U": [0x3F, 0x40, 0x40, 0x40, 0x3F], "V": [0x1F, 0x20, 0x40, 0x20, 0x1F], "W": [0x3F, 0x40, 0x38, 0x40, 0x3F], "X": [0x63, 0x14, 8, 0x14, 0x63],
        "Y": [3, 4, 0x78, 4, 3], "Z": [0x61, 0x59, 0x49, 0x4D, 0x43],
    ]
    public var image: ImageRGBA
    public init(_ im: ImageRGBA) { image = im }

    public mutating func blend(_ x: Int, _ y: Int, _ c: SIMD3<UInt8>, _ a: Float) {
        guard x >= 0, y >= 0, x < image.width, y < image.height else { return }
        let o = (y * image.width + x) * 4
        for k in 0..<3 { image.px[o + k] = UInt8(Float(image.px[o + k]) * (1 - a) + Float(c[k]) * a) }
    }
    public mutating func rect(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: SIMD3<UInt8>, _ a: Float = 1) {
        for j in max(0, y)..<max(0, min(image.height, y + h)) { for i in max(0, x)..<max(0, min(image.width, x + w)) { blend(i, j, c, a) } }
    }
    public mutating func text(_ s: String, _ x: Int, _ y: Int, scale: Int = 2, color: SIMD3<UInt8> = SIMD3(40, 36, 32), halo: SIMD3<UInt8>? = SIMD3(255, 255, 255)) {
        let t = s.folding(options: .diacriticInsensitive, locale: Locale(identifier: "fr_FR")).uppercased()
        if let h = halo { rect(x - scale, y - scale, t.count * 6 * scale + scale, 9 * scale, h, 0.78) }
        for (i, ch) in t.enumerated() {
            guard let g = Drawing.font[ch] else { continue }
            for cx in 0..<5 { for cy in 0..<7 where g[cx] >> UInt8(cy) & 1 == 1 { rect(x + (i * 6 + cx) * scale, y + cy * scale, scale, scale, color) } }
        }
    }
    public mutating func paste(_ im: ImageRGBA, _ x: Int, _ y: Int) {
        let w = min(im.width, image.width - x)
        for j in 0..<im.height where y + j < image.height && w > 0 {
            let s = j * im.width * 4, d = ((y + j) * image.width + x) * 4
            image.px.replaceSubrange(d..<(d + w * 4), with: im.px[s..<(s + w * 4)])
        }
    }
}
