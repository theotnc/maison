import Foundation

/// Nature des surfaces. Les valeurs 0…7 sont celles d'ARKit (`ARMeshClassification`).
public enum Category: UInt8, CaseIterable, Codable, Sendable {
    case autre = 0, mur, sol, plafond, table, siege, fenetre, porte
    case terrain, vegetation, toiture

    /// Identifiant stable, sans accent, utilisé dans tous les fichiers exportés.
    public var key: String {
        switch self {
        case .autre: return "autre"
        case .mur: return "mur"
        case .sol: return "sol"
        case .plafond: return "plafond"
        case .table: return "table"
        case .siege: return "siege"
        case .fenetre: return "fenetre"
        case .porte: return "porte"
        case .terrain: return "terrain"
        case .vegetation: return "vegetation"
        case .toiture: return "toiture"
        }
    }
    public var color: SIMD3<UInt8> {
        switch self {
        case .autre: return SIMD3(168, 162, 152)
        case .mur: return SIMD3(232, 201, 160)
        case .sol: return SIMD3(176, 125, 82)
        case .plafond: return SIMD3(224, 226, 230)
        case .table: return SIMD3(214, 140, 69)
        case .siege: return SIMD3(196, 92, 84)
        case .fenetre: return SIMD3(104, 168, 212)
        case .porte: return SIMD3(120, 84, 160)
        case .terrain: return SIMD3(134, 160, 84)
        case .vegetation: return SIMD3(62, 124, 72)
        case .toiture: return SIMD3(178, 74, 52)
        }
    }
}

public struct EncodedTexture: Sendable {
    public var width: Int, height: Int
    public var data: Data
    public var ext: String          // "jpg" ou "png"
    public init(width: Int, height: Int, data: Data, ext: String) {
        self.width = width; self.height = height; self.data = data; self.ext = ext
    }
    public var mime: String { ext == "png" ? "image/png" : "image/jpeg" }
}

/// Modèle final : maillage dédoublé aux coutures, une page de texture et une catégorie par triangle.
/// UV : origine en haut à gauche (convention glTF).
public struct ScanModel: Sendable {
    public var positions: [V3] = []
    public var normals: [V3] = []
    public var uvs: [V2] = []
    public var colors: [SIMD3<UInt8>] = []
    public var triangles: [Tri] = []
    public var page: [UInt16] = []
    public var category: [UInt8] = []
    public var textures: [EncodedTexture] = []
    public init() {}

    public var bounds: Bounds { Bounds(positions) }
    public var mesh: Mesh { Mesh(positions: positions, normals: normals, triangles: triangles) }

    /// Garde les triangles choisis et retire les sommets inutiles.
    public func filtered(_ keep: (Int) -> Bool) -> ScanModel {
        var out = ScanModel()
        out.textures = textures
        var remap = [Int32](repeating: -1, count: positions.count)
        func m(_ i: UInt32) -> UInt32 {
            let k = Int(i)
            if remap[k] < 0 {
                remap[k] = Int32(out.positions.count)
                out.positions.append(positions[k])
                if !normals.isEmpty { out.normals.append(normals[k]) }
                if !uvs.isEmpty { out.uvs.append(uvs[k]) }
                if !colors.isEmpty { out.colors.append(colors[k]) }
            }
            return UInt32(remap[k])
        }
        for i in triangles.indices where keep(i) {
            let t = triangles[i]
            out.triangles.append(Tri(m(t.x), m(t.y), m(t.z)))
            if !page.isEmpty { out.page.append(page[i]) }
            if !category.isEmpty { out.category.append(category[i]) }
        }
        return out
    }
    public func cropped(to b: Bounds) -> ScanModel {
        filtered { i in
            let t = triangles[i]
            return b.contains((positions[Int(t.x)] + positions[Int(t.y)] + positions[Int(t.z)]) / 3)
        }
    }

    // MARK: Fichier interne « .mln »

    public func encoded() -> Data {
        var d = Data()
        func u32(_ v: Int) { var x = UInt32(v); withUnsafeBytes(of: &x) { d.append(contentsOf: $0) } }
        func arr<T>(_ a: [T]) { u32(a.count); a.withUnsafeBytes { d.append(contentsOf: $0) } }
        d.append(contentsOf: Array("MLN1".utf8))
        arr(positions.flatMap { [$0.x, $0.y, $0.z] }); arr(normals.flatMap { [$0.x, $0.y, $0.z] })
        arr(uvs.flatMap { [$0.x, $0.y] }); arr(colors.flatMap { [$0.x, $0.y, $0.z] })
        arr(triangles.flatMap { [$0.x, $0.y, $0.z] }); arr(page); arr(category)
        u32(textures.count)
        for t in textures { u32(t.width); u32(t.height); arr(Array(t.ext.utf8)); u32(t.data.count); d.append(t.data) }
        return d
    }
    public init?(encoded d: Data) {
        guard d.count > 4, d.prefix(4).elementsEqual("MLN1".utf8) else { return nil }
        var o = 4
        var ok = true
        d.withUnsafeBytes { raw in
            func u32() -> Int {
                guard ok, o + 4 <= raw.count else { ok = false; return 0 }
                defer { o += 4 }
                return Int(raw.loadUnaligned(fromByteOffset: o, as: UInt32.self))
            }
            func arr<T>(_ z: T) -> [T] {
                let n = u32(), b = n * MemoryLayout<T>.stride
                guard ok, o + b <= raw.count else { ok = false; return [] }
                defer { o += b }
                return [T](unsafeUninitializedCapacity: n) { p, c in
                    if b > 0 { UnsafeMutableRawPointer(p.baseAddress!).copyMemory(from: raw.baseAddress! + o, byteCount: b) }
                    c = n
                }
            }
            func v3(_ a: [Float]) -> [V3] { (0..<(a.count / 3)).map { V3(a[$0 * 3], a[$0 * 3 + 1], a[$0 * 3 + 2]) } }
            positions = v3(arr(Float(0))); normals = v3(arr(Float(0)))
            let uv = arr(Float(0)); uvs = (0..<(uv.count / 2)).map { V2(uv[$0 * 2], uv[$0 * 2 + 1]) }
            let c = arr(UInt8(0)); colors = (0..<(c.count / 3)).map { SIMD3(c[$0 * 3], c[$0 * 3 + 1], c[$0 * 3 + 2]) }
            let t = arr(UInt32(0)); triangles = (0..<(t.count / 3)).map { Tri(t[$0 * 3], t[$0 * 3 + 1], t[$0 * 3 + 2]) }
            page = arr(UInt16(0)); category = arr(UInt8(0))
            let n = u32()
            for _ in 0..<n where ok {
                let w = u32(), h = u32(), e = String(decoding: arr(UInt8(0)), as: UTF8.self), b = u32()
                guard ok, o + b <= raw.count else { ok = false; break }
                textures.append(EncodedTexture(width: w, height: h, data: Data(raw[o..<(o + b)]), ext: e)); o += b
            }
        }
        let n = UInt32(positions.count)
        guard ok, triangles.allSatisfy({ $0.x < n && $0.y < n && $0.z < n }),
              page.isEmpty || page.count == triangles.count, category.isEmpty || category.count == triangles.count else { return nil }
    }
}
