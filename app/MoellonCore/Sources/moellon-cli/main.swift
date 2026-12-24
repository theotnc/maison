import Foundation
import MoellonCore
import MoellonDemo

setvbuf(stdout, nil, _IOLBF, 0)
func chrono<T>(_ n: String, _ f: () throws -> T) rethrows -> T {
    let t = Date(); let r = try f()
    print(String(format: "%@ %.2f s", n, Date().timeIntervalSince(t))); return r
}
/// PNG non compressé : l'extension JPEG vient de l'encodeur de la plateforme, absent sous Linux.
struct PNGEncoder: ImageEncoder {
    func jpeg(_ image: ImageRGBA, quality: Double) throws -> Data { try pil(PNGWriter.rgba(image), quality) }
    func png(_ image: ImageRGBA) throws -> Data { PNGWriter.rgba(image) }
    func resizedJPEG(_ data: Data, maxDimension: Int, quality: Double) throws -> Data { throw CocoaError(.featureUnsupported) }
    /// Conversion par Pillow, uniquement pour cet outil de vérification.
    private func pil(_ d: Data, _ q: Double) throws -> Data {
        let a = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString), b = a.appendingPathExtension("jpg")
        try d.write(to: a); defer { try? FileManager.default.removeItem(at: a); try? FileManager.default.removeItem(at: b) }
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        p.arguments = ["python3", "-c", "import sys;from PIL import Image;Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2],quality=int(sys.argv[3]))", a.path, b.path, String(Int(q * 100))]
        try p.run(); p.waitUntilExit()
        return try Data(contentsOf: b)
    }
}
let args = Array(CommandLine.arguments.dropFirst())
let out = URL(fileURLWithPath: args.count > 1 ? args[1] : "/tmp/moellon")
try FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)

switch args.first ?? "" {
case "apercu":
    let s = DemoScene()
    var o = CaptureOptions(); o.maxDepth = 12
    let poses = [M4.lookAt(eye: V3(7.5, 2.4, 11), target: V3(0, 1.4, 1)), .lookAt(eye: V3(-2.6, 1.6, 0.4), target: V3(-3.6, 0.6, -3)),
                 .lookAt(eye: V3(-9, 6, 10), target: V3(0, 1, 0)), .lookAt(eye: V3(2.6, 1.6, 3.2), target: V3(3.6, 0.9, 0.5))]
    let c = SimulatedCapture(scene: s, poses: poses, options: o)
    for i in poses.indices { try chrono("image") { try PNGWriter.rgba(c.color(i, maxDimension: 4096)!).write(to: out.appendingPathComponent("apercu\(i).png")) } }
case "essai":
    // Maison + jardin complets : précision par rapport à la scène exacte, et rendus de contrôle.
    let s = DemoScene()
    var o = CaptureOptions(); o.maxDepth = 9; o.depthNoise = 0.004; o.poseNoise = 0.002; o.exposureJitter = 0.18
    let c = SimulatedCapture(scene: s, poses: DemoPaths.exterior() + DemoPaths.interior(), options: o)
    c.cacheDirectory = out.appendingPathComponent("cache"); try FileManager.default.createDirectory(at: c.cacheDirectory!, withIntermediateDirectories: true)
    print("images", c.frames.count)
    chrono("rendu des photos") { parallelRanges(c.frames.count, grain: 1) { a, _ in _ = c.color(a, maxDimension: 64) } }
    var p = ProcessingOptions(preset: .facade, quality: .standard); p.fusion.maxDepth = 9; p.texture.maxPages = 3
    if args.count > 2, let v = Float(args[2]) { p.fusion.voxel = v }
    let (m, pages, rep) = try chrono("traitement") { try Pipeline.run(c, options: p, progress: Progression { f, l in }) }
    print(rep)
    var e = [Float]()
    for i in stride(from: 0, to: m.positions.count, by: max(1, m.positions.count / 20000)) { e.append(s.bvh.distance(to: m.positions[i], maxDistance: 0.5)) }
    e.sort(); print("écart à la réalité (mm) médian", e[e.count / 2] * 1000, "95 %", e[e.count * 95 / 100] * 1000, "max", e.last! * 1000)
    print("niveaux", Semantics.levels(m), "angle", Semantics.mainAngle(m))
    print("aires", m.areaByCategory().map { "\($0.key.key) \(Int($0.value))" }.sorted())
    var saved = m; saved.textures = try pages.map { EncodedTexture(width: $0.width, height: $0.height, data: try PNGEncoder().jpeg($0, quality: 0.88), ext: "jpg") }
    try saved.encoded().write(to: out.appendingPathComponent("modele.mln"))
    for (i, g) in pages.enumerated() { try Data(g.px).write(to: out.appendingPathComponent("page\(i).rgba")) }
    try JSONEncoder().encode(rep).write(to: out.appendingPathComponent("rapport.json"))
    let r = SoftRenderer(width: 1400, height: 1000)
    let k = Intrinsics(fx: 1000, fy: 1000, cx: 700, cy: 500, width: 1400, height: 1000)
    let views: [(String, SoftRenderer.Camera, SoftRenderer.Mode, Bounds?)] = [
        ("ext", .perspective(pose: .lookAt(eye: V3(-9, 6, 10), target: V3(0, 1, 0)), k: k), .texture, nil),
        ("ext2", .perspective(pose: .lookAt(eye: V3(2.5, 1.7, 9), target: V3(0, 1.4, 3)), k: k), .texture, nil),
        ("cat", .perspective(pose: .lookAt(eye: V3(-9, 6, 10), target: V3(0, 1, 0)), k: k), .category, nil),
        ("int", .perspective(pose: .lookAt(eye: V3(-2.6, 1.6, 0.4), target: V3(-3.6, 0.6, -3)), k: k), .texture, nil),
        ("clay", .perspective(pose: .lookAt(eye: V3(-9, 6, 10), target: V3(0, 1, 0)), k: k), .clay, nil),
        ("plan", .ortho(origin: V3(0, 5, 0), right: V3(1, 0, 0), up: V3(0, 0, -1), pixelsPerMeter: 90), .texture, Bounds(min: V3(-50, -5, -50), max: V3(50, 1.5, 50)))]
    try chrono("vues") { for v in views { try PNGWriter.rgba(r.render(m, pages: pages, camera: v.1, mode: v.2, clip: v.3).image).write(to: out.appendingPathComponent("\(v.0).png")) } }
    for (i, g) in pages.enumerated() { try PNGWriter.rgba(g.reduced(maxDimension: 1024)).write(to: out.appendingPathComponent("page\(i).png")) }
case "leger":
    let m = ScanModel(encoded: try Data(contentsOf: out.appendingPathComponent("modele.mln")))!
    let l = chrono("allègement") { m.lightweight(to: 40_000) }
    print(l.triangles.count, l.positions.count)
    try Exporter.ply(l, name: "l").write(to: out.appendingPathComponent("leger.ply"))
case "exports":
    // Repart du modèle enregistré par « essai » et écrit tous les formats.
    let m = ScanModel(encoded: try Data(contentsOf: out.appendingPathComponent("modele.mln")))!
    let pages = try m.textures.enumerated().map { i, t in ImageRGBA(width: t.width, height: t.height, px: [UInt8](try Data(contentsOf: out.appendingPathComponent("page\(i).rgba")))) }
    let d = out.appendingPathComponent("exports"); try? FileManager.default.removeItem(at: d)
    try FileManager.default.createDirectory(at: d.appendingPathComponent("obj/textures"), withIntermediateDirectories: true)
    try chrono("glb") { try Exporter.glb(m, name: "demo").write(to: d.appendingPathComponent("demo.glb")) }
    try chrono("fbx") { try Exporter.fbx(m, name: "demo").write(to: d.appendingPathComponent("demo.fbx")) }
    try chrono("obj") { for (n, x) in Exporter.obj(m, name: "demo") { try x.write(to: d.appendingPathComponent("obj/" + n)) } }
    try chrono("ply") { try Exporter.ply(m, name: "demo").write(to: d.appendingPathComponent("demo.ply")) }
    try chrono("usdz") { try Exporter.usdz(m, name: "demo", to: d.appendingPathComponent("demo.usdz")) }
    var o = CaptureOptions(); o.maxDepth = 9; o.depthNoise = 0.004; o.poseNoise = 0.002; o.exposureJitter = 0.18
    let c = SimulatedCapture(scene: DemoScene(), poses: DemoPaths.exterior() + DemoPaths.interior(), options: o)
    c.cacheDirectory = out.appendingPathComponent("cache")
    var room = RoomPlanData()
    let q = [V2(-4.58, -3.58), V2(0.85, -3.58), V2(0.85, 3.58), V2(-4.58, 3.58)]
    for i in 0..<4 { room.walls.append(.init(a: q[i], b: q[(i + 1) % 4], base: 0, height: 2.7)) }
    room.openings = [.init(kind: .fenetre, a: V2(-3.9, 3.58), b: V2(-2.7, 3.58), sill: 0.9, height: 1.25), .init(kind: .porte, a: V2(-0.55, 3.58), b: V2(0.55, 3.58), sill: 0, height: 2.2)]
    room.items = [.init(name: "canapé", center: V3(-4.0, 0.4, -2.15), size: V3(1.1, 0.85, 2.3), yaw: 0)]
    let rep = try JSONDecoder().decode(ProcessingReport.self, from: try Data(contentsOf: out.appendingPathComponent("rapport.json")))
    let info = ScanInfo(name: "Maison de démonstration", date: Date(timeIntervalSince1970: 1_790_000_000), preset: .facade, device: "iPad Pro (simulé)", report: rep, northAzimuth: 12,
                        annotations: [Annotation(kind: .mesure, points: [V3(-0.55, 0.05, 4.0), V3(0.55, 0.05, 4.0)], text: "Largeur de la porte"),
                                      Annotation(kind: .note, points: [V3(2.74, 6.12, -0.55)], text: "Souche à reprendre")], rooms: [room], levels: Semantics.levels(m))
    try chrono("pack") { try ClaudePack(info: info, model: m, pages: pages, source: c, encoder: PNGEncoder(), options: ClaudePackOptions(size: .compact, request: "Préparer un plan de rénovation.")).write(to: d.appendingPathComponent("pack")) }
    try chrono("zip") { try ZipWriter.directory(d.appendingPathComponent("pack"), to: d.appendingPathComponent("pack.zip"), root: "demo") }
    try chrono("jeu de données") { try DatasetExport.write(to: d.appendingPathComponent("jeu"), source: c, model: m, rawPhoto: { $0 % 20 == 0 ? nil : Data([1]) }, encoder: PNGEncoder()) }
case "demo":
    // Projet d'exemple livré avec l'app, au même format qu'un vrai scan : moellon-cli demo <essai> <destination>
    let m0 = ScanModel(encoded: try Data(contentsOf: out.appendingPathComponent("modele.mln")))!
    let raw = try m0.textures.enumerated().map { i, t in ImageRGBA(width: t.width, height: t.height, px: [UInt8](try Data(contentsOf: out.appendingPathComponent("page\(i).rgba")))) }
    let dir = ProjectFolder(URL(fileURLWithPath: args[2]))
    try? FileManager.default.removeItem(at: dir.url)
    try FileManager.default.createDirectory(at: dir.images, withIntermediateDirectories: true)
    var m = chrono("allègement") { m0.simplifiedKeepingTexture(to: 220_000) }
    m.textures = try raw.map { let t = $0.reduced(maxDimension: 2560); return EncodedTexture(width: t.width, height: t.height, data: try PNGEncoder().jpeg(t, quality: 0.80), ext: "jpg") }
    try m.encoded().write(to: dir.model)
    var o = CaptureOptions(); o.width = 1024; o.height = 768; o.depthWidth = 128; o.depthHeight = 96; o.maxDepth = 5; o.depthNoise = 0.004
    let c = SimulatedCapture(scene: DemoScene(), poses: DemoPaths.walk(), options: o)
    c.cacheDirectory = out.appendingPathComponent("cache")
    try chrono("photos") {
        parallelRanges(c.frames.count, grain: 1) { a, _ in _ = c.color(a, maxDimension: 64) }
        for (i, f) in c.frames.enumerated() {
            try PNGEncoder().jpeg(c.color(i, maxDimension: 1024)!, quality: 0.80).write(to: dir.photo(f.id))
            try c.depth(i)!.encoded().write(to: dir.depth(f.id))
        }
    }
    try dir.write(frames: c.frames)
    var room = RoomPlanData()
    let q = [V2(-4.58, -3.58), V2(0.85, -3.58), V2(0.85, 3.58), V2(-4.58, 3.58)]
    for i in 0..<4 { room.walls.append(.init(a: q[i], b: q[(i + 1) % 4], base: 0, height: 2.7)) }
    room.openings = [.init(kind: .fenetre, a: V2(-3.9, 3.58), b: V2(-2.7, 3.58), sill: 0.9, height: 1.25), .init(kind: .porte, a: V2(-0.55, 3.58), b: V2(0.55, 3.58), sill: 0, height: 2.2)]
    room.items = [.init(name: "canape", center: V3(-4.0, 0.4, -2.15), size: V3(1.1, 0.85, 2.3), yaw: 0)]
    var rep = try JSONDecoder().decode(ProcessingReport.self, from: try Data(contentsOf: out.appendingPathComponent("rapport.json")))
    rep.triangles = m.triangles.count; rep.framesUsed = c.frames.count
    let info = ScanInfo(name: "Maison d'exemple", date: Date(timeIntervalSince1970: 1_790_000_000), preset: .facade, device: "Scan simulé", report: rep, northAzimuth: 12,
                        annotations: [Annotation(kind: .mesure, points: [V3(-0.55, 0.05, 4.0), V3(0.55, 0.05, 4.0)], text: ""), Annotation(kind: .note, points: [V3(2.74, 6.12, -0.55)], text: "")],
                        rooms: [room], levels: Semantics.levels(m))
    try dir.write(ProjectRecord(id: UUID(uuidString: "00000000-0000-4000-8000-000000000001")!, info: info, state: .traite, frameCount: c.frames.count, coveredArea: m.areaByCategory().values.reduce(0, +), example: true))
    let v = SoftRenderer(width: 1200, height: 900)
    try PNGEncoder().jpeg(v.render(m0, pages: raw, camera: .perspective(pose: .lookAt(eye: V3(-9.5, 6.2, 7.5), target: V3(0.3, 1.0, 0.4)), k: Intrinsics(fx: 820, fy: 820, cx: 600, cy: 450, width: 1200, height: 900))).image, quality: 0.85).write(to: dir.thumbnail)
    print(m.triangles.count, "triangles")
case "traiter":
    // Retraite un export « Photos et poses » décompressé, ou un dossier .moellon : moellon-cli traiter <dossier> <destination> [rapide|standard|maximale]
    var f = ProjectFolder(URL(fileURLWithPath: args[1]))
    let brut = f.url.appendingPathComponent("moellon"), fm = FileManager.default
    if fm.fileExists(atPath: brut.path) {
        let photos = f.url.appendingPathComponent("images")
        f = ProjectFolder(fm.temporaryDirectory.appendingPathComponent("scan-\(UUID().uuidString).moellon"))
        try fm.createDirectory(at: f.images, withIntermediateDirectories: true)
        for u in try fm.contentsOfDirectory(at: brut, includingPropertiesForKeys: nil) { try fm.createSymbolicLink(at: (u.pathExtension == "z" ? f.images : f.url).appendingPathComponent(u.lastPathComponent), withDestinationURL: u) }
        for u in try fm.contentsOfDirectory(at: photos, includingPropertiesForKeys: nil) { try fm.createSymbolicLink(at: f.images.appendingPathComponent(u.lastPathComponent), withDestinationURL: u) }
    }
    let dst = URL(fileURLWithPath: args[2])
    try FileManager.default.createDirectory(at: dst, withIntermediateDirectories: true)
    let rec = try f.readRecord()
    let src = DiskSource(folder: f) { u, n in
        let t = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString); defer { try? FileManager.default.removeItem(at: t) }
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        p.arguments = ["python3", "-c", "import sys;from PIL import Image;i=Image.open(sys.argv[1]).convert('RGBA');i.thumbnail((int(sys.argv[3]),)*2);open(sys.argv[2],'wb').write(i.width.to_bytes(4,'little')+i.height.to_bytes(4,'little')+i.tobytes())", u.path, t.path, String(n)]
        guard (try? p.run()) != nil else { return nil }
        p.waitUntilExit()
        guard let d = try? Data(contentsOf: t), d.count > 8 else { return nil }
        let w = d.withUnsafeBytes { Int($0.loadUnaligned(as: UInt32.self)) }, h = d.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self)) }
        return ImageRGBA(width: w, height: h, px: [UInt8](d.dropFirst(8)))
    }
    let labels = (try? Data(contentsOf: f.labels)).flatMap { SurfaceLabels(encoded: $0) } ?? SurfaceLabels()
    let r = try chrono("traitement") { try Pipeline.run(src, labels: labels, options: ProcessingOptions(preset: rec.info.preset, quality: ScanQuality(rawValue: args.count > 3 ? args[3] : "standard") ?? .standard)) }
    let frame = Semantics.workingFrame(r.model)
    var m = r.model.transformed(by: frame)
    m.textures = try r.pages.map { EncodedTexture(width: $0.width, height: $0.height, data: try PNGEncoder().jpeg($0, quality: 0.88), ext: "jpg") }
    try m.encoded().write(to: dst.appendingPathComponent("modele.mln"))
    try Exporter.glb(m, name: rec.info.name).write(to: dst.appendingPathComponent("modele.glb"))
    print(r.report); print("niveaux", Semantics.levels(m)); print("aires", m.areaByCategory().map { "\($0.key.key) \(Int($0.value))" }.sorted())
default: print("commandes : apercu, essai, leger, exports, demo, traiter")
}
