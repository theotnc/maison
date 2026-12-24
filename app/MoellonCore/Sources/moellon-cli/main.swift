import Foundation
import MoellonCore
import MoellonDemo

setvbuf(stdout, nil, _IOLBF, 0)
func chrono<T>(_ n: String, _ f: () throws -> T) rethrows -> T {
    let t = Date(); let r = try f()
    print(String(format: "%@ %.2f s", n, Date().timeIntervalSince(t))); return r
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
default: print("commandes : apercu, essai")
}
