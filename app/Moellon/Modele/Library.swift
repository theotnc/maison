import Foundation
import Observation
import MoellonCore

/// Un projet ouvert dans l'app : sa fiche et son dossier.
@Observable
final class Project: Identifiable, Hashable {
    let folder: ProjectFolder
    var record: ProjectRecord
    /// Augmente à chaque nouveau traitement : la visionneuse recharge alors le modèle.
    var modelVersion = 0
    var id: UUID { record.id }
    init(folder: ProjectFolder, record: ProjectRecord) { self.folder = folder; self.record = record }
    static func == (a: Project, b: Project) -> Bool { a === b }
    func hash(into h: inout Hasher) { h.combine(ObjectIdentifier(self)) }

    var name: String { record.example ? String(localized: "Maison d'exemple") : record.info.name }
    var isProcessed: Bool { record.state == .traite }
    var canContinue: Bool { !record.example && FileManager.default.fileExists(atPath: folder.worldMap.path) }

    func save() {
        record.modified = Date()
        try? folder.write(record)
    }
    /// Images dans le repère de travail.
    func source() -> DiskSource { DiskSource(folder: folder, transform: record.frame, decode: AppleEncoder.decode) }
    func rawSource() -> DiskSource { DiskSource(folder: folder, decode: AppleEncoder.decode) }

    /// Place occupée sur l'iPad, en octets.
    func size() -> Int64 {
        guard let e = FileManager.default.enumerator(at: folder.url, includingPropertiesForKeys: [.totalFileAllocatedSizeKey]) else { return 0 }
        var n: Int64 = 0
        for case let u as URL in e { n += Int64((try? u.resourceValues(forKeys: [.totalFileAllocatedSizeKey]))?.totalFileAllocatedSize ?? 0) }
        return n
    }
    var info: ScanInfo {
        var i = record.info
        i.name = name
        return i
    }
}

/// Tous les scans enregistrés sur l'iPad.
@Observable
final class Library {
    private(set) var projects: [Project] = []
    private(set) var loaded = false
    let root: URL

    init(root: URL = URL.applicationSupportDirectory.appendingPathComponent("Scans", isDirectory: true)) { self.root = root }

    @MainActor
    func load() async {
        guard !loaded else { return }
        let root = root
        let found = await Task.detached(priority: .userInitiated) { () -> [(ProjectFolder, ProjectRecord)] in
            let fm = FileManager.default
            try? fm.createDirectory(at: root, withIntermediateDirectories: true)
            // Les parcours de test repartent toujours d'un exemple neuf.
            if !UserDefaults.standard.bool(forKey: "exempleInstalle") || CommandLine.arguments.contains("-essaiUI") {
                Library.installExample(in: root)
                UserDefaults.standard.set(true, forKey: "exempleInstalle")
            }
            let l = (try? fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)) ?? []
            return l.compactMap { u in
                let f = ProjectFolder(u)
                guard var r = try? f.readRecord() else { return nil }
                // Scan interrompu avant sa fin : on retrouve les images déjà écrites.
                if r.state == .capture, r.frameCount == 0 {
                    r.frameCount = f.readFrames().count
                    if r.frameCount == 0 { try? fm.removeItem(at: u); return nil }
                    try? f.write(r)
                }
                return (f, r)
            }
        }.value
        projects = found.map { Project(folder: $0.0, record: $0.1) }.sorted { $0.record.modified > $1.record.modified }
        loaded = true
    }

    static func installExample(in root: URL) {
        guard let u = Bundle.main.url(forResource: "Exemple", withExtension: "moellon") else { return }
        let dst = root.appendingPathComponent("exemple.moellon")
        try? FileManager.default.removeItem(at: dst)
        try? FileManager.default.copyItem(at: u, to: dst)
        guard var r = try? ProjectFolder(dst).readRecord() else { return }
        // L'exemple est livré sans texte, pour être écrit dans la langue de l'iPad.
        r.modified = Date()
        r.info.name = String(localized: "Maison d'exemple")
        for k in r.info.annotations.indices { r.info.annotations[k].text = r.info.annotations[k].kind == .mesure ? String(localized: "Largeur de la porte") : String(localized: "Souche à reprendre") }
        for i in r.info.rooms.indices { for k in r.info.rooms[i].items.indices { r.info.rooms[i].items[k].name = String(localized: "canapé") } }
        try? ProjectFolder(dst).write(r)
    }
    @MainActor
    func restoreExample() async {
        let r = root
        projects.removeAll { $0.record.example }
        await Task.detached { Library.installExample(in: r) }.value
        let f = ProjectFolder(root.appendingPathComponent("exemple.moellon"))
        if let rec = try? f.readRecord() { projects.insert(Project(folder: f, record: rec), at: 0) }
    }
    var hasExample: Bool { projects.contains { $0.record.example } }

    @MainActor
    func create(name: String, preset: ScanPreset) throws -> Project {
        let id = UUID()
        let f = ProjectFolder(root.appendingPathComponent("\(id.uuidString).moellon", isDirectory: true))
        try FileManager.default.createDirectory(at: f.images, withIntermediateDirectories: true)
        let r = ProjectRecord(id: id, info: ScanInfo(name: name, date: Date(), preset: preset, device: Device.model))
        try f.write(r)
        let p = Project(folder: f, record: r)
        projects.insert(p, at: 0)
        return p
    }
    @MainActor
    func delete(_ p: Project) {
        try? FileManager.default.removeItem(at: p.folder.url)
        projects.removeAll { $0 === p }
    }
    @MainActor
    func touch(_ p: Project) {
        p.save()
        projects.sort { $0.record.modified > $1.record.modified }
    }
    /// Nom proposé pour un nouveau scan, sans doublon.
    func suggestedName(_ preset: ScanPreset) -> String {
        let base = String(localized: preset.titre)
        let used = Set(projects.map { $0.record.info.name })
        if !used.contains(base) { return base }
        return (2...).lazy.map { "\(base) \($0)" }.first { !used.contains($0) }!
    }
}

enum Device {
    static var model: String {
        var s = utsname(); uname(&s)
        let id = withUnsafeBytes(of: &s.machine) { String(decoding: $0.prefix { $0 != 0 }, as: UTF8.self) }
        return ProcessInfo.processInfo.environment["SIMULATOR_MODEL_IDENTIFIER"] ?? id
    }
    /// Place libre pour des données importantes, en octets.
    static var freeSpace: Int64 {
        (try? URL.homeDirectory.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]))?.volumeAvailableCapacityForImportantUsage ?? .max
    }
}
