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
    /// Le plafond est rarement filmé : le sol d'une pièce ne doit pas passer pour du terrain, ni un jardin clos pour une pièce.
    func testPieceSansPlafond() {
        func lieu(murs h: Float) -> ScanModel {
            var m = Mesh()
            func quad(_ o: V3, _ u: V3, _ v: V3) {
                let n = 60   // mailles de 4 à 8 cm, comme un vrai scan
                let base = UInt32(m.positions.count)
                for j in 0...n { for i in 0...n { m.positions.append(o + u * (Float(i) / Float(n)) + v * (Float(j) / Float(n))) } }
                for j in 0..<n { for i in 0..<n {
                    let a = base + UInt32(j * (n + 1) + i), b = a + 1, c = a + UInt32(n + 1), d = c + 1
                    m.triangles.append(Tri(a, b, d)); m.triangles.append(Tri(a, d, c))
                } }
            }
            quad(V3(0, 0, 4), V3(5, 0, 0), V3(0, 0, -4))                       // sol, vers le haut
            quad(V3(0, 0, 0), V3(5, 0, 0), V3(0, h, 0)); quad(V3(5, 0, 4), V3(-5, 0, 0), V3(0, h, 0))
            quad(V3(0, 0, 4), V3(0, 0, -4), V3(0, h, 0)); quad(V3(5, 0, 0), V3(0, 0, 4), V3(0, h, 0))
            var s = ScanModel(); s.positions = m.positions; s.triangles = m.triangles
            s.category = Semantics.classify(m, colors: [], labels: SurfaceLabels())
            return s
        }
        let piece = Semantics.levels(lieu(murs: 2.6))
        XCTAssertEqual(piece.count, 1)
        // Le rang de mailles collé aux murs compte comme mur : la surface est un peu sous-estimée.
        XCTAssertEqual(piece.first?.area ?? 0, 20, accuracy: 1.5)
        XCTAssertNil(piece.first?.ceiling ?? nil)
        XCTAssertTrue(Semantics.levels(lieu(murs: 1.5)).isEmpty)
    }
    /// Une surface photographiée ne doit garder aucune hachure, même loin ou vue en biais.
    func testCouvertureSansTrou() {
        for (w, h) in [(128, 96), (256, 192)] { for angle in [Float(0), 1.15] {
            let k = Intrinsics(fx: Float(w) * 0.78, fy: Float(w) * 0.78, cx: Float(w) / 2, cy: Float(h) / 2, width: w, height: h)
            // Mur vertical passant à 3 m devant la caméra, tourné de `angle`.
            let n = V3(sin(angle), 0, cos(angle)), o = V3(0, 0, -3)
            var z = [Float](repeating: 0, count: w * h)
            for y in 0..<h { for x in 0..<w {
                let d = V3((Float(x) + 0.5 - k.cx) / k.fx, -(Float(y) + 0.5 - k.cy) / k.fy, -1), t = dot(o, n) / dot(d, n)
                z[y * w + x] = t > 0 && t < 5 ? t : 0
            } }
            let c = CoverageMap()
            c.add(DepthMap(width: w, height: h, z: z, confidence: [UInt8](repeating: 2, count: w * h)), pose: .identity, intrinsics: k, maxDepth: 5)
            var vus = 0, total = 0
            let u = V3(cos(angle), 0, -sin(angle))
            for i in -300...300 { for j in -100...100 {
                let p = o + u * (Float(i) * 0.02) + V3(0, Float(j) * 0.02, 0)
                guard p.z < -0.3, p.z > -4.8, abs(p.x / p.z) < 0.55, abs(p.y / p.z) < 0.40 else { continue }
                total += 1; if c.value(at: p) > 0 { vus += 1 }
            } }
            XCTAssertGreaterThan(total, 1000)
            XCTAssertEqual(vus, total, "\(w) px, angle \(angle)")
        } }
        // L'autre face d'un mur de 20 cm reste à scanner.
        let c = CoverageMap(), k = Intrinsics(fx: 200, fy: 200, cx: 128, cy: 96, width: 256, height: 192)
        c.add(DepthMap(width: 256, height: 192, z: [Float](repeating: 2, count: 256 * 192), confidence: [UInt8](repeating: 2, count: 256 * 192)), pose: .identity, intrinsics: k, maxDepth: 5)
        XCTAssertEqual(c.value(at: V3(0.03, 0.03, -2.22)), 0)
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

final class CaptureTests: XCTestCase {
    func testDeclenchementDesPhotos() {
        var s = KeyframeSelector(rules: .init(preset: .interieur)); var n = 0
        // 4 m en 8 s à 60 images/s : une photo tous les 20 cm environ.
        for i in 0..<480 {
            let t = Double(i) / 60, p = M4.translation(V3(Float(t) * 0.5, 1.5, 0))
            if s.consider(pose: p, time: t) == .candidate, s.accept(sharpness: 1, pose: p, time: t) { n += 1 }
        }
        XCTAssertEqual(n, 20, accuracy: 2)
        // Rotation trop rapide : aucune photo, alerte.
        var f = KeyframeSelector(rules: .init(preset: .interieur)); var alert = 0, taken = 0
        for i in 0..<120 {
            let t = Double(i) / 60
            switch f.consider(pose: .rotationY(Float(t) * 2.5), time: t) { case .tropVite: alert += 1; case .candidate: if i > 20 { taken += 1 }; case .attendre: break }
        }
        XCTAssertGreaterThan(alert, 90); XCTAssertEqual(taken, 0)
    }
    func testImageFloueRefusee() {
        var s = KeyframeSelector(rules: .init(distance: 0.2, angle: 0.2))
        for i in 0..<10 { XCTAssertTrue(s.accept(sharpness: 1, pose: .translation(V3(Float(i) * 0.21, 0, 0)), time: Double(i))) }
        XCTAssertFalse(s.accept(sharpness: 0.3, pose: .translation(V3(9 * 0.21 + 0.22, 0, 0)), time: 10))
        XCTAssertTrue(s.accept(sharpness: 0.3, pose: .translation(V3(9 * 0.21 + 0.45, 0, 0)), time: 11))
    }
    func testNettete() {
        var a = [UInt8](repeating: 0, count: 200 * 200), b = a
        for y in 0..<200 { for x in 0..<200 { a[y * 200 + x] = (x / 5 + y / 5) % 2 == 0 ? 40 : 200; b[y * 200 + x] = UInt8(120 + 40 * sin(Float(x) / 14)) } }
        XCTAssertGreaterThan(sharpness(luma: a, width: 200, height: 200, bytesPerRow: 200), 5 * sharpness(luma: b, width: 200, height: 200, bytesPerRow: 200))
    }
    func testCouverture() {
        let c = CoverageMap(), k = Intrinsics(fx: 80, fy: 80, cx: 50, cy: 50, width: 100, height: 100)
        let d = DepthMap(width: 100, height: 100, z: [Float](repeating: 2, count: 10000), confidence: [UInt8](repeating: 2, count: 10000))
        c.add(d, pose: .identity, intrinsics: k, maxDepth: 5)
        XCTAssertGreaterThan(c.value(at: V3(0.3, 0.2, -2)), 0)
        XCTAssertEqual(c.value(at: V3(0.3, 0.2, -1)), 0); XCTAssertEqual(c.value(at: V3(2, 0.2, -2)), 0)
        XCTAssertEqual(c.area, 6.25, accuracy: 3)
    }
    func testNord() {
        // Appareil tenu en paysage, caméra vers l'est magnétique ; -Z d'ARKit pointe vers 30°.
        var a = NorthEstimator(), b = NorthEstimator()
        // Colonnes = axes de l'appareil dans le repère (X nord, Y ouest, Z haut) : z appareil = ouest.
        let x = V3(0, 0, -1), z = V3(0, 1, 0), y = cross(z, x)
        let col = [x.x, y.x, z.x, x.y, y.y, z.y, x.z, y.z, z.z], row = [x.x, x.y, x.z, y.x, y.y, y.z, z.x, z.y, z.z]
        let g = V3(dot(V3(0, 0, -1), x), dot(V3(0, 0, -1), y), dot(V3(0, 0, -1), z))
        let t: Float = 60 * .pi / 180, f = V3(sin(t), 0, -cos(t))        // est = 30° + 60°
        for _ in 0..<40 { a.add(rotation: col, gravity: g, cameraForward: f); b.add(rotation: row, gravity: g, cameraForward: f) }
        XCTAssertEqual(a.azimuth ?? -1, 30, accuracy: 0.1); XCTAssertEqual(b.azimuth ?? -1, 30, accuracy: 0.1)
        XCTAssertNil(NorthEstimator().azimuth)
    }
    func testRepereDeTravail() {
        // Une boîte tournée de 20° et surélevée revient à plat, sol à zéro, axes alignés ; le nord suit.
        var m = GeometryTests.model()
        let t = M4.translation(V3(3, 0.7, -2)) * M4.rotationY(20 * .pi / 180)
        for i in m.positions.indices { m.positions[i] = t.point(m.positions[i] * 4) }
        for i in m.normals.indices { m.normals[i] = t.direction(m.normals[i]) }
        for i in m.triangles.indices { let n = m.mesh1(i).0; m.category[i] = n.y > 0.9 ? 8 : (abs(n.y) < 0.1 ? 1 : 0) }
        let w = Semantics.workingFrame(m), r = m.transformed(by: w)
        XCTAssertEqual(r.bounds.size.x, 4, accuracy: 1e-3); XCTAssertEqual(r.bounds.size.z, 4, accuracy: 1e-3)
        XCTAssertEqual(r.bounds.center.x, 0, accuracy: 1e-3); XCTAssertEqual(r.bounds.max.y, 0, accuracy: 1e-3)
        XCTAssertEqual(Semantics.mainAngle(r), 0, accuracy: 1e-3)
        let i = ScanInfo(name: "", date: Date(), preset: .jardin, device: "", northAzimuth: 50), d = V3(0.6, 0, 0.8)
        var j = i; j.northAzimuth = Semantics.azimuth(50, after: w)
        XCTAssertEqual(i.azimuth(of: d)!, j.azimuth(of: w.direction(d))!, accuracy: 0.01)
        var room = RoomPlanData(); room.walls = [.init(a: V2(0, 0), b: V2(3, 0), base: 0, height: 2.5)]; room.items = [.init(name: "", center: V3(1, 0, 1), size: V3(1, 1, 1), yaw: 0.2)]
        let q = room.transformed(by: w)
        XCTAssertEqual(length(q.walls[0].b - q.walls[0].a), 3, accuracy: 1e-4)
        let dir = M4.rotationY(q.items[0].yaw).x, exp = w.direction(M4.rotationY(0.2).x)
        XCTAssertLessThan(length(dir - exp), 1e-4)
    }
    func testTrajectoiresVideo() {
        let b = Bounds(min: V3(-5, 0, -4), max: V3(5, 5, 4))
        for (path, n) in [(CameraPath.orbite(b, fovY: 0.9, aspect: 1.78), 8), (.survol(b, fovY: 0.9, aspect: 0.56), 8)] {
            var last: V3?
            for i in 0...240 {
                let p = path.pose(at: Float(i) / 240)
                if let l = last { XCTAssertLessThan(length(p.t - l), 1.5) }
                last = p.t
                XCTAssertEqual(length(p.x), 1, accuracy: 1e-3); XCTAssertGreaterThan(p.t.y, 0.5)
                XCTAssertEqual(p.x.y, 0, accuracy: 0.02)     // horizon droit
            }
            XCTAssertGreaterThan(path.poses.count, n)
        }
        // Tout le bâti est dans le cadre de l'orbite.
        let k = Intrinsics(fx: 1000, fy: 1000, cx: 960, cy: 540, width: 1920, height: 1080), fov = 2 * atan(Float(0.54))
        let o = CameraPath.orbite(b, fovY: fov, aspect: 16 / 9)
        for i in 0..<20 { for x: Float in [-5, 5] { for y: Float in [0, 5] { for z: Float in [-4, 4] {
            let u = Keyframe(id: 0, time: 0, pose: o.pose(at: Float(i) / 20), intrinsics: k, depthWidth: 1, depthHeight: 1).project(V3(x, y, z))!
            XCTAssertTrue(u.x > 0 && u.x < 1920 && u.y > 0 && u.y < 1080, "\(u)")
        } } } }
        let f = DemoPaths.interior(8).enumerated().map { Keyframe(id: $0.offset, time: 0, pose: $0.element, intrinsics: k, depthWidth: 1, depthHeight: 1) }
        let v = CameraPath.visite(f)!
        for i in 1...300 { XCTAssertLessThan(length(v.pose(at: Float(i) / 300).t - v.pose(at: Float(i - 1) / 300).t), 0.4) }
        XCTAssertNil(CameraPath.visite([]))
    }
    func testProjetSurDisque() throws {
        let u = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString); defer { try? FileManager.default.removeItem(at: u) }
        let f = ProjectFolder(u); try FileManager.default.createDirectory(at: f.images, withIntermediateDirectories: true)
        let k = Intrinsics(fx: 1, fy: 1, cx: 1, cy: 1, width: 4, height: 4)
        var a = Keyframe(id: 0, time: 0, pose: .identity, intrinsics: k, depthWidth: 2, depthHeight: 2); let b = Keyframe(id: 1, time: 1, pose: .identity, intrinsics: k, depthWidth: 2, depthHeight: 2)
        try f.write(frames: [a, b])
        // Pose corrigée ajoutée à la suite, puis coupure en pleine écriture.
        a.pose = .translation(V3(1, 0, 0))
        let h = try FileHandle(forWritingTo: f.frames); h.seekToEndOfFile(); h.write(try ProjectFolder.line(a)); h.write(Data("{\"id\":2,\"ti".utf8)); try h.close()
        try DepthMap(width: 2, height: 2, z: [1, 2, 3, 4], confidence: [2, 2, 2, 2]).encoded().write(to: f.depth(1))
        let s = DiskSource(folder: f, transform: .translation(V3(0, 1, 0))) { _, _ in nil }
        XCTAssertEqual(s.frames.map { $0.id }, [0, 1]); XCTAssertEqual(s.frames[0].pose.t, V3(1, 1, 0))
        XCTAssertNil(s.depth(0)); XCTAssertEqual(s.depth(1)!.z[2], 3, accuracy: 1e-3)
        // Changement de repère : la mesure suit et garde sa longueur, le nord aussi.
        var r = ProjectRecord(info: ScanInfo(name: "x", date: Date(), preset: .jardin, device: "", northAzimuth: 10, annotations: [Annotation(kind: .mesure, points: [V3(0, 0, 0), V3(2, 0, 0)], text: "")]))
        r.move(to: .translation(V3(1, 2, 3)) * .rotationY(0.5)); try f.write(r); r = try f.readRecord()
        XCTAssertEqual(r.info.annotations[0].distance!, 2, accuracy: 1e-5)
        r.move(to: .identity)
        XCTAssertLessThan(length(r.info.annotations[0].points[1] - V3(2, 0, 0)), 1e-5); XCTAssertEqual(r.info.northAzimuth!, 10, accuracy: 1e-3)
    }
    func testComplementHorsDePortee() {
        // Un plan proche, plus une surface photogrammétrique plus grande : seule la partie nouvelle est ajoutée.
        func plan(_ n: Int) -> Mesh {
            var m = Mesh()
            for j in 0...n { for i in 0...n { m.positions.append(V3(Float(i) * 0.1, 0, Float(j) * 0.1)) } }
            let w = UInt32(n + 1)
            for j in 0..<UInt32(n) { for i in 0..<UInt32(n) { let a = j * w + i; m.triangles += [Tri(a, a + w, a + 1), Tri(a + 1, a + w, a + w + 1)] } }
            return m
        }
        var a = plan(20)
        XCTAssertLessThan(a.gap(to: plan(50))!, 1e-4)
        var bad = plan(50); for i in bad.positions.indices { bad.positions[i].y += 0.4 }
        XCTAssertEqual(a.gap(to: bad)!, 0.4, accuracy: 1e-3)
        a.complete(with: plan(50))
        XCTAssertEqual(a.area, 25, accuracy: 1.5)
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
