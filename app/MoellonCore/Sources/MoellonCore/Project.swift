import Foundation

/// Fiche d'un projet de scan, enregistrée dans son dossier.
public struct ProjectRecord: Codable, Sendable, Identifiable {
    public enum State: String, Codable, Sendable { case capture, traite }
    public var id: UUID
    public var info: ScanInfo
    public var state: State
    /// Repère ARKit brut → repère de travail. `info` est toujours exprimé dans le repère de travail.
    public var frame: M4
    public var frameCount: Int
    public var coveredArea: Float
    public var quality: ScanQuality
    /// Boîte de rognage, non destructive.
    public var crop: Bounds?
    public var example: Bool
    public var modified: Date
    public init(id: UUID = UUID(), info: ScanInfo, state: State = .capture, frame: M4 = .identity, frameCount: Int = 0, coveredArea: Float = 0, quality: ScanQuality = .standard, crop: Bounds? = nil, example: Bool = false) {
        self.id = id; self.info = info; self.state = state; self.frame = frame; self.frameCount = frameCount
        self.coveredArea = coveredArea; self.quality = quality; self.crop = crop; self.example = example; self.modified = info.date
    }
    /// Passe au nouveau repère de travail en gardant mesures, plans et nord en place.
    public mutating func move(to f: M4) {
        let d = f * frame.rigidInverse
        info.annotations = info.annotations.map { $0.transformed(by: d) }
        info.rooms = info.rooms.map { $0.transformed(by: d) }
        info.northAzimuth = Semantics.azimuth(info.northAzimuth, after: d)
        crop = nil; frame = f
    }
}

/// Chemins à l'intérieur d'un dossier de projet.
public struct ProjectFolder: Sendable {
    public let url: URL
    public init(_ url: URL) { self.url = url }
    public var record: URL { url.appendingPathComponent("projet.json") }
    public var frames: URL { url.appendingPathComponent("images.jsonl") }
    public var images: URL { url.appendingPathComponent("images", isDirectory: true) }
    public var labels: URL { url.appendingPathComponent("etiquettes.bin") }
    public var worldMap: URL { url.appendingPathComponent("carte.arworldmap") }
    public var model: URL { url.appendingPathComponent("modele.mln") }
    public var thumbnail: URL { url.appendingPathComponent("apercu.jpg") }
    public func photo(_ id: Int) -> URL { images.appendingPathComponent(Keyframe.stem(id) + ".jpg") }
    public func depth(_ id: Int) -> URL { images.appendingPathComponent(Keyframe.stem(id) + ".z") }

    public func readRecord() throws -> ProjectRecord { try JSONDecoder().decode(ProjectRecord.self, from: Data(contentsOf: record)) }
    public func write(_ r: ProjectRecord) throws {
        let e = JSONEncoder(); e.outputFormatting = [.sortedKeys]
        try e.encode(r).write(to: record, options: .atomic)
    }
    /// Lit les images clés. Une dernière ligne tronquée (app interrompue en plein scan) est ignorée.
    public func readFrames() -> [Keyframe] {
        guard let d = try? Data(contentsOf: frames) else { return [] }
        let j = JSONDecoder()
        var last = [Int: Keyframe](), order = [Int]()
        for l in d.split(separator: 10) {
            guard let k = try? j.decode(Keyframe.self, from: Data(l)) else { continue }
            if last[k.id] == nil { order.append(k.id) }
            last[k.id] = k
        }
        return order.compactMap { last[$0] }
    }
    public func write(frames f: [Keyframe]) throws {
        let e = JSONEncoder(); var d = Data()
        for k in f { d.append(try e.encode(k)); d.append(10) }
        try d.write(to: frames, options: .atomic)
    }
    public static func line(_ k: Keyframe) throws -> Data { var d = try JSONEncoder().encode(k); d.append(10); return d }
}

/// Images d'un projet lues sur le disque, exprimées dans le repère voulu.
public final class DiskSource: FrameSource, @unchecked Sendable {
    public let folder: ProjectFolder
    public let frames: [Keyframe]
    private let decode: @Sendable (URL, Int) -> ImageRGBA?
    /// `decode` : lit un JPEG réduit à la dimension demandée.
    public init(folder: ProjectFolder, transform: M4 = .identity, decode: @escaping @Sendable (URL, Int) -> ImageRGBA?) {
        self.folder = folder; self.decode = decode
        frames = folder.readFrames().map { var k = $0; k.pose = transform * k.pose; return k }
    }
    public func depth(_ i: Int) -> DepthMap? {
        let k = frames[i]
        guard let d = try? Data(contentsOf: folder.depth(k.id)) else { return nil }
        return DepthMap(data: d, width: k.depthWidth, height: k.depthHeight)
    }
    public func color(_ i: Int, maxDimension: Int) -> ImageRGBA? { decode(folder.photo(frames[i].id), maxDimension) }
    public func raw(_ i: Int) -> Data? { try? Data(contentsOf: folder.photo(frames[i].id)) }
}
