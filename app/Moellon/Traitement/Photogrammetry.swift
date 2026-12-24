import Foundation
import ModelIO
import RealityKit
import MoellonCore

/// Complète le LiDAR (portée 5 m) par la photogrammétrie d'Apple : toitures, étages, grands arbres.
enum Photogrammetry {
    enum Erreur: Error { case indisponible, sansResultat, recalage }

#if targetEnvironment(simulator)
    static let available = false
    static func complement(for project: Project, progress: Progression) async throws -> Mesh { throw Erreur.indisponible }
#else
    static var available: Bool { PhotogrammetrySession.isSupported }

    /// Surface photogrammétrique recalée dans le repère ARKit du projet.
    static func complement(for project: Project, progress: Progression) async throws -> Mesh {
        guard available else { throw Erreur.indisponible }
        let fm = FileManager.default
        let dir = fm.temporaryDirectory.appendingPathComponent("photogrammetrie-\(UUID().uuidString)", isDirectory: true)
        let input = dir.appendingPathComponent("images", isDirectory: true), out = dir.appendingPathComponent("modele.usdz")
        try fm.createDirectory(at: input, withIntermediateDirectories: true)
        defer { try? fm.removeItem(at: dir) }
        // Au-delà de 220 images, la mémoire de l'iPad ne suit plus : on échantillonne régulièrement.
        let frames = project.rawSource().frames.filter(\.usable)
        guard frames.count >= 20 else { throw Erreur.sansResultat }
        let step = max(1, Float(frames.count) / 220)
        var poses = [String: V3]()
        for k in stride(from: Float(0), to: Float(frames.count), by: step) {
            let f = frames[Int(k)], u = input.appendingPathComponent(f.stem + ".jpg")
            do { try fm.linkItem(at: project.folder.photo(f.id), to: u) } catch { try fm.copyItem(at: project.folder.photo(f.id), to: u) }
            poses[f.stem] = f.pose.t
        }
        var c = PhotogrammetrySession.Configuration()
        c.sampleOrdering = .sequential
        c.featureSensitivity = .high
        c.isObjectMaskingEnabled = false
        let s = try PhotogrammetrySession(input: input, configuration: c)
        try s.process(requests: [.modelFile(url: out, detail: .reduced), .poses])
        var found: PhotogrammetrySession.Poses?
        for try await o in s.outputs {
            if progress.isCancelled { s.cancel(); throw Annulation() }
            switch o {
            case .requestProgress(let r, let f): if case .modelFile = r { try progress.update(f) }
            case .requestComplete(_, .poses(let p)): found = p
            case .requestError(_, let e): throw e
            case .processingCancelled: throw Annulation()
            case .processingComplete: break
            default: break
            }
            if case .processingComplete = o { break }
        }
        guard let p = found else { throw Erreur.sansResultat }
        var a = [V3](), b = [V3]()
        for (k, pose) in p.posesBySample {
            guard let u = p.urlsBySample[k], let q = poses[u.deletingPathExtension().lastPathComponent] else { continue }
            a.append(pose.translation); b.append(q)
        }
        guard a.count >= 10, let sim = Similarity.fit(from: a, to: b) else { throw Erreur.recalage }
        var m = try read(out)
        for i in m.positions.indices { m.positions[i] = sim.apply(m.positions[i]) }
        return m
    }
#endif

    /// Géométrie d'un fichier USDZ.
    static func read(_ u: URL) throws -> Mesh {
        let asset = MDLAsset(url: u)
        var m = Mesh()
        func visit(_ o: MDLObject, _ parent: simd_float4x4) {
            let t = parent * (o.transform?.matrix ?? matrix_identity_float4x4)
            if let g = o as? MDLMesh, let v = g.vertexAttributeData(forAttributeNamed: MDLVertexAttributePosition, as: .float3) {
                let base = UInt32(m.positions.count)
                for i in 0..<g.vertexCount {
                    let p = v.dataStart.advanced(by: i * v.stride).assumingMemoryBound(to: Float.self)
                    let q = t * SIMD4(p[0], p[1], p[2], 1)
                    m.positions.append(V3(q.x, q.y, q.z))
                }
                for case let s as MDLSubmesh in g.submeshes ?? [] where s.geometryType == .triangles {
                    let b = s.indexBuffer(asIndexType: .uInt32), map = b.map()
                    let x = map.bytes.assumingMemoryBound(to: UInt32.self)
                    for i in 0..<(s.indexCount / 3) { m.triangles.append(Tri(x[i * 3] + base, x[i * 3 + 1] + base, x[i * 3 + 2] + base)) }
                }
            }
            for c in o.children.objects { visit(c, t) }
        }
        for i in 0..<asset.count { visit(asset.object(at: i), matrix_identity_float4x4) }
        guard !m.triangles.isEmpty else { throw Erreur.sansResultat }
        return m
    }
}
