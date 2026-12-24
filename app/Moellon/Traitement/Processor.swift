import Foundation
import Observation
import UIKit
import MoellonCore

/// Lance le traitement d'un projet et en suit l'avancement.
@Observable
final class Processor {
    enum Etat: Equatable { case attente, enCours, fini, echec(String) }
    private(set) var etat = Etat.attente
    private(set) var fraction = 0.0
    private(set) var etape: LocalizedStringResource = "Préparation"
    /// Remarque affichée à la fin, si une étape facultative n'a pas abouti.
    private(set) var remarque: LocalizedStringResource?
    @ObservationIgnored private var progression: Progression?

    func cancel() { progression?.cancel() }

    static func titre(_ k: String) -> LocalizedStringResource {
        switch k {
        case "fusion": "Fusion des mesures LiDAR"
        case "surface": "Reconstruction de la surface"
        case "simplification": "Simplification du maillage"
        case "textures": "Projection des photos"
        case "categories": "Murs, sols, toiture, végétation…"
        case "photo": "Photogrammétrie des parties hautes"
        case "enregistrement": "Enregistrement"
        default: "Préparation"
        }
    }

    @MainActor
    func run(_ project: Project, quality: ScanQuality, photogrammetry: Bool) async -> Bool {
        etat = .enCours; fraction = 0; remarque = nil
        UIApplication.shared.isIdleTimerDisabled = true
        let bg = UIApplication.shared.beginBackgroundTask(withName: "Traitement") { [weak self] in self?.cancel() }
        defer { UIApplication.shared.isIdleTimerDisabled = false; UIApplication.shared.endBackgroundTask(bg) }
        let split = photogrammetry ? 0.55 : 0.0
        let show: @Sendable (Double, String) -> Void = { [weak self] f, l in
            DispatchQueue.main.async { guard let s = self, s.etat == .enCours else { return }; s.fraction = max(s.fraction, min(1, f)); s.etape = Processor.titre(l) }
        }
        do {
            var extra: Mesh?
            if photogrammetry {
                let p = Progression { f, _ in show(f * split, "photo") }
                progression = p
                do { extra = try await Photogrammetry.complement(for: project, progress: p) }
                catch let e where !(e is Annulation) { remarque = "Les parties hautes n'ont pas pu être complétées par la photogrammétrie. Le modèle LiDAR est intact." }
            }
            let p = Progression { f, l in show(split + f * (0.96 - split), l) }
            progression = p
            let folder = project.folder, preset = project.record.info.preset, old = project.record, complement = extra
            let r = try await Task.detached(priority: .userInitiated) { try Processor.reconstruct(folder: folder, preset: preset, quality: quality, complement: complement, record: old, progress: p, show: show) }.value
            if photogrammetry, extra != nil, !r.completed { remarque = "Le recalage photo n'était pas assez précis : seul le relevé LiDAR a été gardé." }
            var rec = r.record
            rec.info.name = project.record.info.name
            project.record = rec
            project.save()
            project.modelVersion += 1
            fraction = 1; etat = .fini
            return true
        } catch is Annulation {
            etat = .attente
        } catch PipelineError.noSurface, PipelineError.noFrames {
            etat = .echec(String(localized: "Pas assez de surface scannée. Reprenez le scan en restant entre 1 et 4 m des murs et du sol."))
        } catch {
            etat = .echec(error.localizedDescription)
        }
        return false
    }

    private static func reconstruct(folder: ProjectFolder, preset: ScanPreset, quality: ScanQuality, complement: Mesh?, record: ProjectRecord, progress: Progression,
                                    show: @Sendable (Double, String) -> Void) throws -> (record: ProjectRecord, completed: Bool) {
        let src = DiskSource(folder: folder, decode: AppleEncoder.decode)
        let labels = (try? Data(contentsOf: folder.labels)).flatMap { SurfaceLabels(encoded: $0) } ?? SurfaceLabels()
        let out = try Pipeline.run(src, labels: labels, complement: complement, options: ProcessingOptions(preset: preset, quality: quality), progress: progress)
        show(0.97, "enregistrement")
        let frame = Semantics.workingFrame(out.model)
        var m = out.model.transformed(by: frame)
        let enc = AppleEncoder()
        m.textures = try out.pages.map { p in try autoreleasepool { EncodedTexture(width: p.width, height: p.height, data: try enc.jpeg(p, quality: 0.88), ext: "jpg") } }
        try m.encoded().write(to: folder.model, options: .atomic)
        var r = record
        r.move(to: frame)
        r.state = .traite; r.quality = quality
        r.info.report = out.report
        r.info.engine = out.report.completed ? "lidar + photogrammetrie" : "lidar"
        r.info.levels = Semantics.levels(m)
        r.frameCount = src.frames.count
        if let d = GPU.device, let s = try? ModelScene(m, device: d), let g = try? ModelRenderer() {
            var o = RenderOptions(); o.grid = false; o.background = SIMD3(0.90, 0.88, 0.84)
            let path = CameraPath.orbite(m.bounds, fovY: 0.8, aspect: 4 / 3, elevation: 0.5)
            if let i = try? g.snapshot(s, o, pose: path.pose(at: 0.62), fovY: 0.8, width: 1200, height: 900), let j = try? AppleEncoder.encode(i, type: .jpeg, quality: 0.85) { try? j.write(to: folder.thumbnail, options: .atomic) }
        }
        return (r, out.report.completed)
    }
}
