import Foundation

/// Type de lieu scanné : règle la finesse et la portée du traitement.
public enum ScanPreset: String, Codable, CaseIterable, Sendable { case interieur, facade, jardin }
public enum ScanQuality: String, Codable, CaseIterable, Sendable { case rapide, standard, maximale }

public struct ProcessingOptions: Sendable {
    public var fusion = FusionOptions()
    public var texture = TextureOptions()
    public var targetTriangles = 300_000
    public var maxEdge: Float = 0.40
    public var maxError: Float = 0.012
    public var smoothing = 2
    public var holePerimeter: Float = 0.7
    public init() {}
    public init(preset: ScanPreset, quality: ScanQuality) {
        switch preset {
        case .interieur: fusion.voxel = 0.020; fusion.maxDepth = 4.5; texture.texelsPerMeter = 550; holePerimeter = 0.7
        case .facade: fusion.voxel = 0.028; fusion.maxDepth = 5; texture.texelsPerMeter = 450; holePerimeter = 0.9
        case .jardin: fusion.voxel = 0.035; fusion.maxDepth = 5; texture.texelsPerMeter = 350; holePerimeter = 1.4; maxError = 0.02
        }
        switch quality {
        case .rapide: fusion.voxel *= 1.5; texture.texelsPerMeter *= 0.5; texture.maxPages = 2; texture.imageDimension = 1280; targetTriangles = 120_000
        case .standard: texture.maxPages = 6; targetTriangles = 300_000
        case .maximale: fusion.voxel *= 0.75; texture.texelsPerMeter *= 1.6; texture.maxPages = 12; targetTriangles = 800_000; maxError *= 0.6
        }
    }
}

public struct ProcessingReport: Codable, Sendable {
    public var framesUsed = 0
    public var voxel: Float = 0
    public var rawTriangles = 0
    public var triangles = 0
    public var texturePages = 0
    public var texturedFraction = 0.0
    public var seconds: [String: Double] = [:]
    /// Vrai si une surface photogrammétrique a complété le LiDAR.
    public var completed = false
    public init() {}
    public init(from d: Decoder) throws {
        let c = try d.container(keyedBy: CodingKeys.self)
        framesUsed = try c.decode(Int.self, forKey: .framesUsed); voxel = try c.decode(Float.self, forKey: .voxel)
        rawTriangles = try c.decode(Int.self, forKey: .rawTriangles); triangles = try c.decode(Int.self, forKey: .triangles)
        texturePages = try c.decode(Int.self, forKey: .texturePages); texturedFraction = try c.decode(Double.self, forKey: .texturedFraction)
        seconds = try c.decodeIfPresent([String: Double].self, forKey: .seconds) ?? [:]
        completed = try c.decodeIfPresent(Bool.self, forKey: .completed) ?? false      // absent des premiers fichiers
    }
}

public enum PipelineError: Error, Equatable { case noFrames, noSurface }

/// Traitement complet : profondeurs → surface → simplification → textures → catégories.
public enum Pipeline {
    /// `complement` : surface photogrammétrique déjà recalée, utilisée là où le LiDAR n'a rien vu.
    public static func run(_ src: FrameSource, labels: SurfaceLabels = SurfaceLabels(), complement: Mesh? = nil, options: ProcessingOptions,
                           progress: Progression = Progression()) throws -> (model: ScanModel, pages: [ImageRGBA], report: ProcessingReport) {
        var rep = ProcessingReport()
        var clock = Date()
        func lap(_ n: String) { rep.seconds[n] = Date().timeIntervalSince(clock); clock = Date() }
        let ids = src.frames.indices.filter { src.frames[$0].usable }
        guard !ids.isEmpty else { throw PipelineError.noFrames }
        rep.framesUsed = ids.count

        var fusion = options.fusion
        var mesh = Mesh()
        // Très grand lieu : si la mémoire prévue ne suffit pas, on recommence un cran moins fin.
        for attempt in 0..<4 {
            try progress.step("fusion", from: 0, to: 0.30)
            let vol = TSDFVolume(options: fusion)
            for (n, i) in ids.enumerated() {
                if let d = src.depth(i) { vol.integrate(d, pose: src.frames[i].pose, intrinsics: src.frames[i].intrinsics) }
                if n % 4 == 0 { try progress.update(Double(n) / Double(ids.count)) }
                if vol.saturated { break }
            }
            if vol.saturated && attempt < 3 { fusion.voxel *= 1.4; continue }
            lap("fusion")
            try progress.step("surface", from: 0.30, to: 0.38)
            mesh = vol.extract()
            break
        }
        rep.voxel = fusion.voxel; rep.rawTriangles = mesh.triangles.count
        guard !mesh.triangles.isEmpty else { throw PipelineError.noSurface }
        mesh.makeManifold()
        mesh.removeSmallComponents(minArea: 0.03, minExtent: 0.25)
        guard !mesh.triangles.isEmpty else { throw PipelineError.noSurface }
        try progress.update(0.4)
        mesh.fillHoles(maxPerimeter: options.holePerimeter)
        mesh.smooth(iterations: options.smoothing)
        // Un complément mal recalé abîmerait le modèle : on vérifie d'abord qu'il coïncide avec le LiDAR.
        if let c = complement, let gap = mesh.gap(to: c), gap < 0.15 {
            let n = mesh.triangles.count
            mesh.complete(with: c); rep.completed = mesh.triangles.count > n
        }
        lap("surface")

        try progress.step("simplification", from: 0.38, to: 0.50)
        try mesh.simplify(targetTriangles: options.targetTriangles, maxError: options.maxError, maxEdge: options.maxEdge) { try progress.update($0) }
        mesh.computeNormals()
        rep.triangles = mesh.triangles.count
        lap("simplification")

        try progress.step("textures", from: 0.50, to: 0.94)
        let tx = Texturer(mesh: mesh, source: src, options: options.texture, progress: progress)
        var (model, pages) = try tx.run()
        rep.texturePages = pages.count; rep.texturedFraction = tx.texturedFraction
        lap("textures")

        try progress.step("categories", from: 0.94, to: 1)
        // Les couleurs par sommet du modèle dédoublé sont ramenées sur le maillage d'origine.
        var vc = [SIMD3<UInt8>](repeating: SIMD3(150, 146, 138), count: mesh.positions.count)
        for (k, f) in tx.sourceFace.enumerated() {
            let a = model.triangles[k], b = mesh.triangles[Int(f)]
            vc[Int(b.x)] = model.colors[Int(a.x)]; vc[Int(b.y)] = model.colors[Int(a.y)]; vc[Int(b.z)] = model.colors[Int(a.z)]
        }
        let cats = Semantics.classify(mesh, colors: vc, labels: labels)
        for (k, f) in tx.sourceFace.enumerated() { model.category[k] = cats[Int(f)] }
        lap("categories")
        try progress.update(1)
        return (model, pages, rep)
    }
}
