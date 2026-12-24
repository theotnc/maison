import XCTest
import AVFoundation
import Metal
import MoellonCore
@testable import Moellon

/// Essais de l'app sur le scan d'exemple : lecture, rendu, exports, vidéo, traitement complet.
final class MoellonTests: XCTestCase {
    private var root: URL!
    private var project: Project!

    override func setUpWithError() throws {
        root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        Library.installExample(in: root)
        let f = ProjectFolder(root.appendingPathComponent("exemple.moellon"))
        project = Project(folder: f, record: try f.readRecord())
    }
    override func tearDown() { try? FileManager.default.removeItem(at: root) }

    func testExempleComplet() throws {
        let m = try XCTUnwrap(ScanModel(encoded: Data(contentsOf: project.folder.model)))
        XCTAssertGreaterThan(m.triangles.count, 100_000)
        let s = project.source()
        XCTAssertEqual(s.frames.count, project.record.frameCount)
        let im = try XCTUnwrap(s.color(0, maxDimension: 256))
        XCTAssertEqual(max(im.width, im.height), 256)
        XCTAssertNotNil(s.depth(3))
        XCTAssertEqual(project.record.info.rooms.count, 1)
    }

    func testImages() throws {
        var im = ImageRGBA(width: 40, height: 20)
        for i in 0..<800 { im.px[i * 4] = UInt8(i % 40 * 6); im.px[i * 4 + 1] = 90; im.px[i * 4 + 2] = 30 }
        let e = AppleEncoder()
        let back = try XCTUnwrap(AppleEncoder.decode(try e.png(im)))
        XCTAssertEqual(back.width, 40); XCTAssertEqual(back.height, 20)
        // Rouge à gauche faible, à droite fort : canaux et sens conservés.
        XCTAssertLessThan(back.px[0], 20); XCTAssertGreaterThan(back.px[39 * 4], 200); XCTAssertEqual(Int(back.px[1]), 90, accuracy: 4)
        XCTAssertTrue(try e.gray16([0, 1000, 65535, 7], width: 2, height: 2).starts(with: [0x89, 0x50, 0x4E, 0x47]))
        let text = Data(String(repeating: "moellon ", count: 500).utf8)
        XCTAssertLessThan(try XCTUnwrap(AppleEncoder.deflate(text)).count, 200)
    }

    func testRenduMetal() throws {
        guard GPU.device != nil else { throw XCTSkip("Pas de Metal ici") }
        let s = try ModelScene.load(project.folder.model), r = try ModelRenderer()
        let pose = M4.lookAt(eye: V3(-9.5, 6.2, 7.5), target: V3(0.3, 1, 0.4))
        var moyennes = [Double]()
        for mode in RenderOptions.Mode.allCases {
            var o = RenderOptions(); o.mode = mode; o.grid = mode != .photo; o.wire = mode == .relief
            let i = try r.snapshot(s, o, pose: pose, fovY: 0.9, width: 1200, height: 900)
            let d = try AppleEncoder.encode(i, type: .png)
            let a = XCTAttachment(data: d, uniformTypeIdentifier: "public.png"); a.name = "rendu-\(mode)"; a.lifetime = .keepAlways; add(a)
            let px = try XCTUnwrap(AppleEncoder.decode(d, 200)).px
            moyennes.append(stride(from: 0, to: px.count, by: 4).reduce(0.0) { $0 + Double(px[$1]) } / Double(px.count / 4))
        }
        // Le modèle occupe l'image : bien plus clair que le fond (19).
        for m in moyennes { XCTAssertGreaterThan(m, 45) }
        // Coupe : l'intérieur apparaît, le toit disparaît.
        var o = RenderOptions(); o.clip = Bounds(min: s.bounds.min, max: V3(s.bounds.max.x, 1.4, s.bounds.max.z))
        let i = try r.snapshot(s, o, pose: .lookAt(eye: V3(0, 14, 0.1), target: V3(0, 0, 0)), fovY: 0.9, width: 1200, height: 900)
        let a = XCTAttachment(data: try AppleEncoder.encode(i, type: .png), uniformTypeIdentifier: "public.png"); a.name = "coupe"; a.lifetime = .keepAlways; add(a)
    }

    func testTousLesExports() throws {
        for k in ExportKind.allCases {
            let u = try ExportService.write(k, folder: project.folder, crop: nil, info: project.info, source: project.source(), request: "Essai", progress: Progression(), into: root.appendingPathComponent("sorties"))
            let n = try XCTUnwrap(FileManager.default.attributesOfItem(atPath: u.path)[.size] as? NSNumber).intValue
            print("EXPORT", k.rawValue, u.lastPathComponent, n)
            XCTAssertGreaterThan(n, 1000, k.rawValue)
            if k == .claudeCompact { XCTAssertLessThan(n, 25_000_000) }
            if let dir = ProcessInfo.processInfo.environment["SORTIES"] {
                try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
                try? FileManager.default.copyItem(at: u, to: URL(fileURLWithPath: dir).appendingPathComponent(u.lastPathComponent))
            }
        }
    }

    func testVideo() async throws {
        guard GPU.device != nil else { throw XCTSkip("Pas de Metal ici") }
        let s = try ModelScene.load(project.folder.model)
        for style in CameraPath.Style.allCases {
            var v = VideoSettings(); v.style = style; v.duree = 1; v.format = style == .survol ? .portrait : .paysage
            let u = root.appendingPathComponent("\(style.rawValue).mp4")
            try await VideoExporter.write(v, scene: s, crop: nil, frames: project.source().frames, to: u, progress: Progression())
            let a = AVURLAsset(url: u), t = try await XCTUnwrapAsync(await a.loadTracks(withMediaType: .video).first)
            let z = try await t.load(.naturalSize), d = try await a.load(.duration).seconds
            XCTAssertEqual(z.width, style == .survol ? 1080 : 1920); XCTAssertEqual(d, 1, accuracy: 0.05)
            if let dir = ProcessInfo.processInfo.environment["SORTIES"] { try? FileManager.default.copyItem(at: u, to: URL(fileURLWithPath: dir).appendingPathComponent(u.lastPathComponent)) }
        }
        for f in VideoSettings.Format.allCases { for d in VideoSettings.Definition.allCases { var v = VideoSettings(); v.format = f; v.definition = d; XCTAssertEqual(v.size.width % 2 + v.size.height % 2, 0) } }
    }
    private func XCTUnwrapAsync<T>(_ v: T?) async throws -> T { try XCTUnwrap(v) }

    /// Chaîne de traitement de l'app, comme après un vrai scan.
    @MainActor
    func testTraitement() async throws {
        var r = project.record; r.example = false; r.state = .capture; r.info.levels = []
        project.record = r
        let avant = project.record.info.annotations[0].distance!
        try FileManager.default.removeItem(at: project.folder.model)
        let p = Processor()
        let ok = await p.run(project, quality: .rapide, photogrammetry: false)
        XCTAssertTrue(ok, "\(p.etat)")
        XCTAssertEqual(project.record.state, .traite)
        XCTAssertNotNil(ScanModel(encoded: try Data(contentsOf: project.folder.model)))
        XCTAssertEqual(project.record.info.annotations[0].distance!, avant, accuracy: 1e-3)
        XCTAssertEqual(project.record.info.levels.first?.y ?? 9, 0, accuracy: 0.05)
    }

    @MainActor
    func testBibliotheque() async throws {
        let l = Library(root: root)
        await l.load()
        XCTAssertTrue(l.hasExample)
        let p = try l.create(name: "Jardin", preset: .jardin)
        XCTAssertEqual(l.projects.count, 2)
        l.delete(p)
        XCTAssertEqual(l.projects.count, 1); XCTAssertFalse(FileManager.default.fileExists(atPath: p.folder.url.path))
    }

    func testCameraVisionneuse() {
        let c = ViewerController()
        let size = CGSize(width: 1000, height: 800)
        // Un point projeté puis relancé en rayon repasse par le même endroit.
        for cam in [c.home, { var k = c.home; k.pitch = .pi / 2; k.flat = true; return k }()] {
            let vp = cam.viewProjection(size), q = V3(1, 0.5, -1), h = vp * SIMD4(q, 1)
            XCTAssertLessThan(abs(h.x / h.w), 1); XCTAssertLessThan(abs(h.y / h.w), 1)
            let a = vp.inverse * SIMD4(h.x / h.w, h.y / h.w, 0, 1), b = vp.inverse * SIMD4(h.x / h.w, h.y / h.w, 1, 1)
            let o = V3(a.x, a.y, a.z) / a.w, d = simd_normalize(V3(b.x, b.y, b.z) / b.w - o)
            XCTAssertLessThan(simd_length(simd_cross(q - o, d)), 0.02)
        }
    }

    func testUnites() {
        XCTAssertEqual(Unite.imperial.longueur(1), "3′ 3" + (3.4).formatted(.number.precision(.fractionLength(1))).dropFirst() + "″")
        XCTAssertTrue(Unite.metrique.longueur(0.5).hasSuffix("cm")); XCTAssertTrue(Unite.metrique.longueur(5).hasSuffix("m"))
    }

    func testNoticeDeConfidentialite() throws {
        XCTAssertNotNil(Bundle.main.url(forResource: "PrivacyInfo", withExtension: "xcprivacy"))
        XCTAssertNotNil(Bundle.main.object(forInfoDictionaryKey: "NSCameraUsageDescription"))
        XCTAssertNotNil(Bundle.main.url(forResource: "Exemple", withExtension: "moellon"))
    }
}
