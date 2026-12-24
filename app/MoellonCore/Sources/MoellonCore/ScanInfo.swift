import Foundation

/// Tout ce que l'app sait d'un scan, en dehors de la géométrie.
public struct ScanInfo: Codable, Sendable {
    public var name: String
    public var date: Date
    public var preset: ScanPreset
    public var device: String
    public var engine: String            // "lidar" ou "photogrammetrie"
    public var report: ProcessingReport?
    /// Azimut (degrés, 0…360) de l'axe -Z du scan par rapport au nord magnétique.
    public var northAzimuth: Float?
    public var annotations: [Annotation]
    public var rooms: [RoomPlanData]
    public var levels: [Level]
    public var notes: String
    public init(name: String, date: Date, preset: ScanPreset, device: String, engine: String = "lidar", report: ProcessingReport? = nil,
                northAzimuth: Float? = nil, annotations: [Annotation] = [], rooms: [RoomPlanData] = [], levels: [Level] = [], notes: String = "") {
        self.name = name; self.date = date; self.preset = preset; self.device = device; self.engine = engine; self.report = report
        self.northAzimuth = northAzimuth; self.annotations = annotations; self.rooms = rooms; self.levels = levels; self.notes = notes
    }
    /// Point cardinal vers lequel regarde une direction horizontale du scan.
    public func azimuth(of d: V3) -> Float? {
        guard let n = northAzimuth else { return nil }
        let a = atan2(d.x, -d.z) * 180 / .pi + n
        return (a.truncatingRemainder(dividingBy: 360) + 360).truncatingRemainder(dividingBy: 360)
    }
    public static func cardinal(_ az: Float) -> String {
        ["nord", "nord-est", "est", "sud-est", "sud", "sud-ouest", "ouest", "nord-ouest"][Int(((az + 22.5) / 45).rounded(.down)) % 8]
    }
}
