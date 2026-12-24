import XCTest
@testable import MoellonCore
import MoellonDemo

final class GeometryTests: XCTestCase {
    /// Cube fermé de côté 1.
    static func cube() -> Mesh {
        let p: [V3] = (0..<8).map { (i: Int) -> V3 in V3(Float(i & 1), Float((i >> 1) & 1), Float((i >> 2) & 1)) }
        let q: [(UInt32, UInt32, UInt32, UInt32)] = [(4, 5, 7, 6), (1, 0, 2, 3), (5, 1, 3, 7), (0, 4, 6, 2), (6, 7, 3, 2), (0, 1, 5, 4)]
        return Mesh(positions: p, triangles: q.flatMap { [Tri($0.0, $0.1, $0.2), Tri($0.0, $0.2, $0.3)] })
    }
    static func model() -> ScanModel {
        var m = cube(); m.computeNormals()
        var s = ScanModel()
        for (i, t) in m.triangles.enumerated() {
            let b = UInt32(s.positions.count)
            for v in [t.x, t.y, t.z] { s.positions.append(m.positions[Int(v)]); s.normals.append(m.faceNormalArea(i).0); s.uvs.append(V2(m.positions[Int(v)].x, m.positions[Int(v)].y)); s.colors.append(SIMD3(200, 100, 50)) }
            s.triangles.append(Tri(b, b + 1, b + 2)); s.page.append(UInt16(i % 2)); s.category.append(i < 8 ? 1 : 2)
        }
        let tex = PNGWriter.rgba(ImageRGBA(width: 4, height: 4, fill: (9, 8, 7, 255)))
        s.textures = (0..<2).map { _ in EncodedTexture(width: 4, height: 4, data: tex, ext: "png") }
        return s
    }

    func testMatricesEtQuaternions() {
        let m = M4.lookAt(eye: V3(1, 2, 3), target: V3(-4, 0.5, 2))
        let p = V3(0.3, -1.2, 5)
        XCTAssertLessThan(length(m.rigidInverse.point(m.point(p)) - p), 1e-5)
        XCTAssertLessThan(length(Quat(m).matrix().direction(p) - m.direction(p)), 1e-5)
        XCTAssertEqual(length(Quat.slerp(Quat(m), Quat(.identity), 1).matrix().direction(p) - p), 0, accuracy: 1e-5)
    }
    func testProjectionDansLImage() {
        let k = Intrinsics(fx: 500, fy: 500, cx: 320, cy: 240, width: 640, height: 480)
        let f = Keyframe(id: 0, time: 0, pose: .lookAt(eye: V3(0, 0, 5), target: V3(0, 0, 0)), intrinsics: k, depthWidth: 4, depthHeight: 4)
        let c = f.project(V3(0, 0, 0))!, up = f.project(V3(0, 1, 0))!, right = f.project(V3(1, 0, 0))!
        XCTAssertEqual(c.x, 320, accuracy: 1e-3); XCTAssertEqual(c.z, 5, accuracy: 1e-4)
        XCTAssertLessThan(up.y, 240); XCTAssertGreaterThan(right.x, 320)
        XCTAssertNil(f.project(V3(0, 0, 6)))
    }
    func testCubeFerme() {
        let c = Self.cube()
        XCTAssertEqual(c.area, 6, accuracy: 1e-5)
        XCTAssertTrue(c.borderEdges().isEmpty)
        for i in c.triangles.indices { XCTAssertGreaterThan(dot(c.faceNormalArea(i).0, c.centroid(i) - V3(0.5, 0.5, 0.5)), 0) }
    }
    func testBoucheUnTrou() {
        var c = Self.cube()
        c.triangles.removeFirst(2)
        XCTAssertEqual(c.borderEdges().count, 4)
        XCTAssertEqual(c.fillHoles(maxPerimeter: 3), 0)
        XCTAssertEqual(c.fillHoles(maxPerimeter: 5), 1)
        XCTAssertTrue(c.borderEdges().isEmpty)
        XCTAssertEqual(c.area, 6, accuracy: 1e-4)
        XCTAssertGreaterThan(c.faceNormalArea(c.triangles.count - 1).0.z, 0.9)
    }
    func testSepareLesNappesCollees() {
        // Deux cubes qui se touchent par une arête : 4 triangles sur la même arête.
        let a = Self.cube(); var m = a
        let off = UInt32(m.positions.count)
        m.positions += a.positions.map { $0 + V3(1, 1, 0) }
        m.triangles += a.triangles.map { Tri($0.x + off, $0.y + off, $0.z + off) }
        let w = Semantics.weld(m.positions)
        m.triangles = m.triangles.map { Tri(w[Int($0.x)], w[Int($0.y)], w[Int($0.z)]) }; m.compact()
        XCTAssertEqual(m.positions.count, 14)
        m.makeManifold()
        XCTAssertEqual(m.positions.count, 16)
        XCTAssertEqual(m.components().count, 2)
    }
    func testSimplificationDUnPlan() {
        // Plan 60×60 cases avec une bosse : le plan s'efface, la bosse reste.
        var m = Mesh(); let n = 60
        for j in 0...n { for i in 0...n {
            let x = Float(i) / Float(n) * 4, z = Float(j) / Float(n) * 4
            m.positions.append(V3(x, 0.3 * exp(-((x - 2) * (x - 2) + (z - 2) * (z - 2)) * 8), z))
        } }
        for j in 0..<UInt32(n) { for i in 0..<UInt32(n) { let a = j * UInt32(n + 1) + i, w = UInt32(n + 1); m.triangles += [Tri(a, a + w, a + 1), Tri(a + 1, a + w, a + w + 1)] } }
        let area = m.area
        m.simplify(targetTriangles: 700)
        XCTAssertLessThanOrEqual(m.triangles.count, 700)
        XCTAssertEqual(m.area, area, accuracy: 0.05)
        XCTAssertEqual(m.bounds.size.x, 4, accuracy: 1e-3)
        XCTAssertEqual(m.bounds.max.y, 0.3, accuracy: 0.02)
    }
    func testRayonEtDistance() {
        let c = Self.cube(), b = BVH(positions: c.positions, triangles: c.triangles)
        let h = b.raycast(origin: V3(0.3, 0.4, 5), direction: V3(0, 0, -1))!
        XCTAssertEqual(h.distance, 4, accuracy: 1e-5)
        XCTAssertNil(b.raycast(origin: V3(3, 0.4, 5), direction: V3(0, 0, -1)))
        XCTAssertEqual(b.distance(to: V3(0.5, 0.5, 1.25)), 0.25, accuracy: 1e-5)
        XCTAssertEqual(b.distance(to: V3(2, 2, 1)), Float(2).squareRoot(), accuracy: 1e-5)
    }
    func testAlignementSimilitude() {
        // Nuage déplacé, tourné, mis à l'échelle, avec 10 % de points aberrants.
        var g = LCG(seed: 3)
        let r = M4.lookAt(eye: V3(4, -2, 1), target: V3(0, 1, 7))
        let src = (0..<60).map { _ in V3(g.next(), g.next(), g.next()) * 6 }
        var dst = src.map { r.point($0 * 2.5) }
        for i in stride(from: 0, to: 60, by: 10) { dst[i] += V3(3, -2, 4) }
        let s = Similarity.fit(from: src, to: dst)!
        XCTAssertEqual(s.scale, 2.5, accuracy: 1e-3)
        for i in 0..<60 where i % 10 != 0 { XCTAssertLessThan(length(s.apply(src[i]) - dst[i]), 5e-3) }
    }
}

final class ExportTests: XCTestCase {
    let model = GeometryTests.model()

    func testAllerRetourInterne() {
        let r = ScanModel(encoded: model.encoded())!
        XCTAssertEqual(r.positions, model.positions); XCTAssertEqual(r.triangles, model.triangles); XCTAssertEqual(r.uvs, model.uvs)
        XCTAssertEqual(r.page, model.page); XCTAssertEqual(r.textures[1].data, model.textures[1].data)
        XCTAssertNil(ScanModel(encoded: model.encoded().dropLast(5)))
        XCTAssertNil(ScanModel(encoded: Data("n'importe quoi".utf8)))
    }
    func testNombres() {
        func f(_ v: Float, _ d: Int = 4) -> String { var b = ByteBuffer(); b.fixed(v, d); return String(decoding: b.bytes, as: UTF8.self) }
        XCTAssertEqual(f(1.5), "1.5"); XCTAssertEqual(f(-0.0625), "-0.0625"); XCTAssertEqual(f(0), "0"); XCTAssertEqual(f(-0.00001), "0")
        XCTAssertEqual(f(12.0304), "12.0304"); XCTAssertEqual(f(-7), "-7"); XCTAssertEqual(f(.nan), "0"); XCTAssertEqual(f(0.05, 2), "0.05")
    }
    func testCRC() { XCTAssertEqual(CRC32.checksum(Array("123456789".utf8)), 0xCBF43926) }
    func testOBJ() {
        let files = Exporter.obj(model, name: "essai")
        XCTAssertEqual(files.map { $0.0 }, ["essai.obj", "essai.mtl", "textures/texture_1.png", "textures/texture_2.png"])
        let t = String(decoding: files[0].1, as: UTF8.self)
        XCTAssertEqual(t.components(separatedBy: "\nf ").count - 1, 12)
        XCTAssertTrue(t.contains("o mur")); XCTAssertTrue(t.contains("o sol")); XCTAssertTrue(t.contains("mtllib essai.mtl"))
        XCTAssertEqual(t.components(separatedBy: "\nv ").count - 1, 16)       // 8 sommets soudés par objet
    }
    func testGLB() throws {
        let d = try Exporter.glb(model, name: "essai")
        XCTAssertEqual(d.count % 4, 0)
        let n = d.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: 12, as: UInt32.self)) }
        let j = try JSONSerialization.jsonObject(with: d[20..<(20 + n)]) as! [String: Any]
        XCTAssertEqual((j["meshes"] as! [[String: Any]]).map { $0["name"] as! String }, ["mur", "sol"])
        XCTAssertEqual((j["images"] as! [Any]).count, 2)
    }
    func testFBX() {
        let d = Exporter.fbx(model, name: "essai")
        XCTAssertTrue(d.starts(with: Data("Kaydara FBX Binary  ".utf8)))
        XCTAssertNotNil(d.range(of: Data("PolygonVertexIndex".utf8)))
        XCTAssertNotNil(d.range(of: model.textures[0].data))
    }
    func testUSDZAligne() throws {
        let u = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".usdz")
        defer { try? FileManager.default.removeItem(at: u) }
        try Exporter.usdz(model, name: "essai", to: u)
        let d = try Data(contentsOf: u)
        var o = 0, n = 0
        d.withUnsafeBytes { r in
            while r.loadUnaligned(fromByteOffset: o, as: UInt32.self) == 0x04034B50 {
                let size = Int(r.loadUnaligned(fromByteOffset: o + 18, as: UInt32.self))
                let s = o + 30 + Int(r.loadUnaligned(fromByteOffset: o + 26, as: UInt16.self)) + Int(r.loadUnaligned(fromByteOffset: o + 28, as: UInt16.self))
                XCTAssertEqual(s % 64, 0); XCTAssertEqual(r.loadUnaligned(fromByteOffset: o + 8, as: UInt16.self), 0)
                o = s + size; n += 1
            }
        }
        XCTAssertEqual(n, 3)
    }
    func testRognage() {
        let c = model.cropped(to: Bounds(min: V3(-1, -1, -1), max: V3(2, 0.5, 2)))
        XCTAssertLessThan(c.triangles.count, model.triangles.count); XCTAssertGreaterThan(c.triangles.count, 0)
        XCTAssertTrue(c.triangles.allSatisfy { Int(max($0.x, max($0.y, $0.z))) < c.positions.count })
    }
    func testPlan() {
        let s = PlanBuilder.section(model, y: 0.4, excluding: [])
        XCTAssertEqual(s.count, 1)
        XCTAssertEqual(s[0].first, s[0].last)
        XCTAssertEqual(zip(s[0], s[0].dropFirst()).reduce(Float(0)) { $0 + length($1.1 - $1.0) }, 4, accuracy: 0.05)
        var p = FloorPlan(); p.section = s; p.title = "a < b & c"
        XCTAssertTrue(PlanBuilder.svg(p).contains("a &lt; b &amp; c"))
        XCTAssertTrue(PlanBuilder.dxf(p).hasSuffix("0\nEOF\n"))
    }
    func testSurfaceDUnePiece() {
        var r = RoomPlanData()
        let q = [V2(0, 0), V2(4, 0), V2(4, 3), V2(0, 3)]
        for i in [2, 0, 3, 1] { r.walls.append(.init(a: q[i], b: q[(i + 1) % 4], base: 0, height: 2.5)) }
        XCTAssertEqual(r.area!, 12, accuracy: 1e-3)
    }
    func testNomsDeFichiers() {
        XCTAssertEqual(Exporter.slug("Maison d'été — côté Jardin n°2"), "maison-d-ete-cote-jardin-n-2")
        XCTAssertEqual(Exporter.slug("///"), "scan")
    }
    func testAzimut() {
        let i = ScanInfo(name: "", date: Date(), preset: .jardin, device: "", northAzimuth: 90)
        XCTAssertEqual(i.azimuth(of: V3(0, 0, -1))!, 90, accuracy: 1e-3)      // -Z regarde l'est
        XCTAssertEqual(i.azimuth(of: V3(1, 0, 0))!, 180, accuracy: 1e-3)
        XCTAssertEqual(ScanInfo.cardinal(350), "nord"); XCTAssertEqual(ScanInfo.cardinal(181), "sud")
    }
}

final class PipelineTests: XCTestCase {
    /// Chaîne complète sur l'intérieur simulé, en petites images.
    func testMaisonSimulee() throws {
        let scene = DemoScene(garden: false)
        var o = CaptureOptions(); o.width = 320; o.height = 240; o.depthWidth = 160; o.depthHeight = 120; o.depthNoise = 0.003; o.exposureJitter = 0.15
        let cap = SimulatedCapture(scene: scene, poses: DemoPaths.interior(8), options: o)
        var p = ProcessingOptions(preset: .interieur, quality: .rapide)
        p.fusion.voxel = 0.04; p.targetTriangles = 40_000; p.texture.pageSize = 1024
        let (m, pages, r) = try Pipeline.run(cap, options: p)
        XCTAssertGreaterThan(r.texturedFraction, 0.8)
        XCTAssertEqual(m.triangles.count, r.triangles)
        var e = stride(from: 0, to: m.positions.count, by: 40).map { scene.bvh.distance(to: m.positions[$0], maxDistance: 1) }
        e.sort()
        XCTAssertLessThan(e[e.count / 2], 0.010, "écart médian")
        XCTAssertLessThan(e[e.count * 9 / 10], 0.045, "écart au 90e centile")
        let l = Semantics.levels(m)
        XCTAssertEqual(l.count, 1)
        XCTAssertEqual(l[0].y, 0, accuracy: 0.03)
        XCTAssertEqual(l[0].ceiling ?? 0, 2.7, accuracy: 0.06)
        XCTAssertEqual(l[0].area, 64, accuracy: 8)
        XCTAssertEqual(Semantics.mainAngle(m), 0, accuracy: 0.02)

        // Couleurs : le modèle vu depuis une photo doit ressembler à la photo.
        let f = cap.frames[4], im = cap.color(4, maxDimension: 320)!
        let view = SoftRenderer(width: 320, height: 240).render(m, pages: pages, camera: .perspective(pose: f.pose, k: f.intrinsics)).image
        var d = [Float]()
        for i in stride(from: 0, to: im.px.count, by: 4 * 37) { d.append(abs(Float(im.px[i + 1]) - Float(view.px[i + 1]))) }
        d.sort()
        XCTAssertLessThan(d[d.count / 2], 22, "écart de couleur médian")

        // Version légère et pack complet.
        XCTAssertLessThanOrEqual(m.lightweight(to: 8000).triangles.count, 8600)
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: dir) }
        let info = ScanInfo(name: "Essai", date: Date(timeIntervalSince1970: 0), preset: .interieur, device: "test", report: r)
        var opt = ClaudePackOptions(size: .compact, request: "Test"); opt.photos = 6; opt.maxBytes = nil
        try ClaudePack(info: info, model: m, pages: pages, source: cap, encoder: PNGOnly(), options: opt).write(to: dir)
        for f in ["CLAUDE.md", "scan.json", "modele/scan.glb", "modele/scan_leger.glb", "vues/dessus.jpg", "vues/niveau_0.jpg", "vues/vues.json", "plans/niveau_0.svg", "plans/niveau_0.dxf", "photos/cameras.json", "outils/moellon.py"] {
            XCTAssertTrue(FileManager.default.fileExists(atPath: dir.appendingPathComponent(f).path), f)
        }
        try JSONEncoder().encode(info).write(to: dir.appendingPathComponent("info.json"))
        XCTAssertEqual(try JSONDecoder().decode(ScanInfo.self, from: Data(contentsOf: dir.appendingPathComponent("info.json"))).name, "Essai")
    }
    func testErreurs() {
        final class Vide: FrameSource { let frames: [Keyframe] = []; func depth(_ i: Int) -> DepthMap? { nil }; func color(_ i: Int, maxDimension: Int) -> ImageRGBA? { nil } }
        XCTAssertThrowsError(try Pipeline.run(Vide(), options: ProcessingOptions())) { XCTAssertEqual($0 as? PipelineError, .noFrames) }
    }
    func testAnnulation() {
        let p = Progression(); p.cancel()
        XCTAssertThrowsError(try p.update(0.5)) { XCTAssertTrue($0 is Annulation) }
    }
    func testProfondeurSurDisque() {
        let d = DepthMap(width: 2, height: 2, z: [0, 1.234, 5, .infinity], confidence: [0, 1, 2, 2])
        let r = DepthMap(data: d.encoded(), width: 2, height: 2)!
        XCTAssertEqual(r.z[1], 1.234, accuracy: 6e-4); XCTAssertEqual(r.z[3], 0); XCTAssertEqual(r.confidence, d.confidence)
        XCTAssertNil(DepthMap(data: d.encoded(), width: 3, height: 2))
    }
}

struct PNGOnly: ImageEncoder {
    func jpeg(_ image: ImageRGBA, quality: Double) throws -> Data { PNGWriter.rgba(image) }
    func png(_ image: ImageRGBA) throws -> Data { PNGWriter.rgba(image) }
    func resizedJPEG(_ data: Data, maxDimension: Int, quality: Double) throws -> Data { data }
}
