import Foundation
import Observation
import MoellonCore

enum ExportKind: String, CaseIterable, Identifiable {
    case claudeCompact, claudeComplet, glb, fbx, obj, usdz, ply, plans, dataset
    var id: String { rawValue }
    var titre: LocalizedStringResource {
        switch self {
        case .claudeCompact: "Pack Claude compact"; case .claudeComplet: "Pack Claude complet"
        case .glb: "GLB"; case .fbx: "FBX"; case .obj: "OBJ"; case .usdz: "USDZ"; case .ply: "PLY"
        case .plans: "Plans SVG et DXF"; case .dataset: "Photos et poses"
        }
    }
    var detail: LocalizedStringResource {
        switch self {
        case .claudeCompact: "Moins de 25 Mo : modèle, vues cotées, plans et 24 photos situées dans l'espace."
        case .claudeComplet: "Même contenu en pleine finesse, avec 90 photos. Pour Claude Code."
        case .glb: "Le plus universel : Blender, web, Windows, Android."
        case .fbx: "Blender, SketchUp, 3ds Max, Unreal, Unity. Textures incluses."
        case .obj: "Format classique avec matériaux et textures, livré en ZIP."
        case .usdz: "Réalité augmentée sur iPhone et iPad."
        case .ply: "Maillage coloré pour MeshLab ou CloudCompare."
        case .plans: "Coupes de chaque niveau, à l'échelle, pour AutoCAD ou Illustrator."
        case .dataset: "Toutes les photos, profondeurs LiDAR et positions : gaussian splatting, RealityScan."
        }
    }
    var icone: String {
        switch self {
        case .claudeCompact, .claudeComplet: "sparkles"; case .glb, .fbx, .obj, .ply: "cube.fill"; case .usdz: "arkit"; case .plans: "square.split.bottomrightquarter"; case .dataset: "photo.stack"
        }
    }
}

/// Écrit les fichiers d'export dans Documents/Exports, visibles dans l'app Fichiers.
@Observable
final class ExportService {
    private(set) var enCours: ExportKind?
    private(set) var fraction = 0.0
    @ObservationIgnored private var progression: Progression?

    static var directory: URL { URL.documentsDirectory.appendingPathComponent("Exports", isDirectory: true) }
    func cancel() { progression?.cancel() }

    @MainActor
    func run(_ k: ExportKind, project: Project, consigne: String) async throws -> URL {
        enCours = k; fraction = 0
        defer { enCours = nil }
        let p = Progression { [weak self] f, _ in DispatchQueue.main.async { self?.fraction = f } }
        progression = p
        let folder = project.folder, crop = project.record.crop, info = project.info, src = project.source()
        return try await Task.detached(priority: .userInitiated) {
            try ExportService.write(k, folder: folder, crop: crop, info: info, source: src, request: consigne, progress: p, into: ExportService.directory)
        }.value
    }

    /// Point d'entrée sans interface, aussi utilisé par les tests.
    static func write(_ k: ExportKind, folder: ProjectFolder, crop: Bounds?, info: ScanInfo, source: DiskSource, request: String, progress p: Progression, into dir: URL) throws -> URL {
        let fm = FileManager.default
        try fm.createDirectory(at: dir, withIntermediateDirectories: true)
        guard var m = ScanModel(encoded: try Data(contentsOf: folder.model, options: .mappedIfSafe)) else { throw ModelScene.Erreur.fichier }
        if let c = crop { m = m.cropped(to: c) }
        guard !m.triangles.isEmpty else { throw PipelineError.noSurface }
        let name = Exporter.slug(info.name)
        func out(_ s: String) -> URL { let u = dir.appendingPathComponent(s); try? fm.removeItem(at: u); return u }
        let tmp = fm.temporaryDirectory.appendingPathComponent("export-\(UUID().uuidString)", isDirectory: true)
        defer { try? fm.removeItem(at: tmp) }
        func zip(_ u: URL) throws -> URL {
            try p.step("archive", from: 0.94, to: 1)
            try ZipWriter.directory(tmp, to: u, root: u.deletingPathExtension().lastPathComponent, deflate: AppleEncoder.deflate)
            return u
        }
        try p.update(0.05)
        switch k {
        case .glb: let u = out("\(name).glb"); try Exporter.glb(m, name: info.name).write(to: u); return u
        case .fbx: let u = out("\(name).fbx"); try Exporter.fbx(m, name: info.name).write(to: u); return u
        case .ply: let u = out("\(name).ply"); try Exporter.ply(m, name: info.name).write(to: u); return u
        case .usdz: let u = out("\(name).usdz"); try Exporter.usdz(m, name: info.name, to: u); return u
        case .obj:
            for (f, d) in Exporter.obj(m, name: name) {
                let u = tmp.appendingPathComponent(f)
                try fm.createDirectory(at: u.deletingLastPathComponent(), withIntermediateDirectories: true); try d.write(to: u)
            }
            return try zip(out("\(name)-obj.zip"))
        case .plans:
            try fm.createDirectory(at: tmp, withIntermediateDirectories: true)
            for (n, plan, _) in PlanBuilder.plans(m, rooms: info.rooms, title: info.name, levels: info.levels) {
                try Data(PlanBuilder.svg(plan, annotations: info.annotations).utf8).write(to: tmp.appendingPathComponent("\(n).svg"))
                try Data(PlanBuilder.dxf(plan).utf8).write(to: tmp.appendingPathComponent("\(n).dxf"))
            }
            return try zip(out("\(name)-plans.zip"))
        case .dataset:
            try DatasetExport.write(to: tmp, source: source, model: m, rawPhoto: source.raw, encoder: AppleEncoder(), progress: p)
            // De quoi relancer le traitement de Moellon sur ordinateur (`moellon-cli traiter`).
            let brut = tmp.appendingPathComponent("moellon", isDirectory: true)
            try FileManager.default.createDirectory(at: brut, withIntermediateDirectories: true)
            for u in [folder.record, folder.frames, folder.labels] + folder.readFrames().map({ folder.depth($0.id) }) where FileManager.default.fileExists(atPath: u.path) {
                try FileManager.default.copyItem(at: u, to: brut.appendingPathComponent(u.lastPathComponent))
            }
            return try zip(out("\(name)-photos.zip"))
        case .claudeCompact, .claudeComplet:
            let pages = m.textures.compactMap { AppleEncoder.decode($0.data) }
            let o = ClaudePackOptions(size: k == .claudeCompact ? .compact : .complet, request: request)
            try ClaudePack(info: info, model: m, pages: pages, source: source, rawPhoto: source.raw, encoder: AppleEncoder(), options: o, progress: p).write(to: tmp)
            return try zip(out("\(name)-claude\(k == .claudeComplet ? "-complet" : "").zip"))
        }
    }
}
