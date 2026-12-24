import Foundation

public struct ClaudePackOptions: Sendable {
    public enum Size: String, Codable, CaseIterable, Sendable { case compact, complet }
    public var size: Size
    /// Demande de l'utilisateur, placée en tête du dossier.
    public var request: String
    public var photos: Int
    public var photoDimension: Int
    public var textureDimension: Int
    /// Plafond de l'archive compacte : l'envoi de fichiers sur github.com est limité à 25 Mo.
    public var maxBytes: Int?
    public init(size: Size, request: String = "") {
        self.size = size; self.request = request
        switch size {
        case .compact: photos = 24; photoDimension = 1280; textureDimension = 2048; maxBytes = 24_000_000
        case .complet: photos = 90; photoDimension = 1920; textureDimension = 4096; maxBytes = nil
        }
    }
}

/// Dossier autoportant pour travailler avec Claude : modèle, vues cotées, plans, photos situées, mode d'emploi.
public final class ClaudePack {
    let info: ScanInfo, model: ScanModel, pages: [ImageRGBA], source: FrameSource?, rawPhoto: (Int) -> Data?
    let enc: ImageEncoder, progress: Progression
    private var options: ClaudePackOptions
    private var maxTriangles = 150_000
    private var files: [(String, String)] = []       // chemin, description
    private var root = URL(fileURLWithPath: "/")

    /// - Parameters:
    ///   - pages: textures décodées du modèle.
    ///   - rawPhoto: photo d'origine encodée, pour éviter une double compression.
    public init(info: ScanInfo, model: ScanModel, pages: [ImageRGBA], source: FrameSource?, rawPhoto: @escaping (Int) -> Data? = { _ in nil },
                encoder: ImageEncoder, options: ClaudePackOptions, progress: Progression = Progression()) {
        self.info = info; self.model = model; self.pages = pages; self.source = source; self.rawPhoto = rawPhoto
        self.enc = encoder; self.options = options; self.progress = progress
    }

    private func write(_ path: String, _ d: Data, _ desc: String? = nil) throws {
        let u = root.appendingPathComponent(path)
        try FileManager.default.createDirectory(at: u.deletingLastPathComponent(), withIntermediateDirectories: true)
        try d.write(to: u)
        if let t = desc { files.append((path, t)) }
    }
    private func json(_ path: String, _ o: Any, _ desc: String? = nil) throws {
        try write(path, try JSONSerialization.data(withJSONObject: o, options: [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]), desc)
    }
    static func r(_ v: Float, _ d: Double = 1000) -> Double { (Double(v) * d).rounded() / d }
    static func r(_ v: V3) -> [Double] { [r(v.x), r(v.y), r(v.z)] }

    /// Remplit `dir` (créé, vidé s'il existe). La version compacte est allégée jusqu'à tenir dans la taille prévue.
    public func write(to dir: URL) throws {
        for _ in 0..<4 {
            try build(dir)
            guard let cap = options.maxBytes, ClaudePack.size(of: dir) > cap else { return }
            options.textureDimension = max(512, options.textureDimension * 2 / 3)
            options.photos = max(10, options.photos * 3 / 4)
            options.photoDimension = max(900, options.photoDimension * 9 / 10)
            maxTriangles = maxTriangles * 2 / 3
        }
    }
    static func size(of dir: URL) -> Int {
        guard let e = FileManager.default.enumerator(atPath: dir.path) else { return 0 }
        return e.compactMap { $0 as? String }.reduce(0) { n, f in
            n + (((try? FileManager.default.attributesOfItem(atPath: dir.path + "/" + f))?[.size] as? NSNumber)?.intValue ?? 0)
        }
    }
    private func build(_ dir: URL) throws {
        try? FileManager.default.removeItem(at: dir)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        root = dir; files = []
        let slug = Exporter.slug(info.name)

        try progress.step("modele", from: 0, to: 0.35)
        // Modèle texturé, un objet par nature de surface.
        var full = model
        full.textures = try pages.map { p in
            let im = p.reduced(maxDimension: options.textureDimension)
            return EncodedTexture(width: im.width, height: im.height, data: try enc.jpeg(im, quality: 0.82), ext: "jpg")
        }
        let extras: [String: Any] = ["unite": "metre", "axe_vertical": "Y", "source": "Moellon"]
        if options.size == .compact && full.triangles.count > maxTriangles {
            // Version compacte : le détail fin reste dans les photos et les textures.
            full = full.simplifiedKeepingTexture(to: maxTriangles)
        }
        try write("modele/scan.glb", try Exporter.glb(full, name: slug, extras: extras),
                  "Modèle texturé, \(full.triangles.count) triangles, un objet par nature de surface (mur, sol, plafond, toiture, terrain, vegetation, porte, fenetre, table, siege, autre)")
        try progress.update(0.6)
        let light = model.lightweight(to: 40_000)
        try write("modele/scan_leger.glb", try Exporter.glb(light, name: slug + "_leger", extras: extras),
                  "Même modèle, \(light.triangles.count) triangles, couleur par sommet, sans texture : pour calculer vite")

        try progress.step("vues", from: 0.35, to: 0.60)
        let levels = info.levels.isEmpty ? Semantics.levels(model) : info.levels
        let views = try writeViews(levels)
        try json("vues/vues.json", ["description": "Passage pixel → monde : P = origine + droite*(px - largeur/2)/pixels_par_metre + haut*(hauteur/2 - py)/pixels_par_metre", "vues": views],
                 "Calage exact de chaque vue : conversion pixel ↔ coordonnées en mètres")
        try writePlans(levels)

        try progress.step("photos", from: 0.60, to: 0.92)
        try writePhotos()

        try progress.step("notice", from: 0.92, to: 1)
        try json("scan.json", manifest(levels), "Fiche complète lisible par programme : dimensions, niveaux, surfaces, pièces, mesures et notes")
        try write("outils/moellon.py", Data(ClaudePack.python.utf8), "Fonctions prêtes à l'emploi (numpy seul) : charger le GLB, couper, mesurer, retrouver un point dans les photos")
        try write("CLAUDE.md", Data(readme(levels).utf8))
        try progress.update(1)
    }

    // MARK: Vues orthographiques

    private func writeViews(_ levels: [Level]) throws -> [[String: Any]] {
        var out = [[String: Any]]()
        let b = model.bounds, maxPx = options.size == .compact ? 1500 : 2300
        func shot(_ file: String, _ title: String, right: V3, up: V3, clip: Bounds?, mode: SoftRenderer.Mode = .texture, desc: String, poche: Bool = false, elevation: Bool = false, heights: String? = nil) throws {
            let c = clip.map { Bounds(min: pointwiseMax($0.min, b.min), max: pointwiseMin($0.max, b.max)) } ?? b
            let f = cross(up, right), w = abs(dot(c.size, right)) + 1.0, h = abs(dot(c.size, up)) + 1.0
            var ppm = Float(maxPx - 80) / max(w, h)
            ppm = min(ppm, 200)
            let W = Int(w * ppm) + 80, H = Int(h * ppm) + 60      // marge pour les repères
            var r = SoftRenderer(width: W, height: H)
            // En élévation, l'envers des murs d'enceinte est transparent pour laisser voir la façade.
            if elevation { r.backface = nil } else if !poche { r.backface = (150, 146, 140) }
            let o = c.center - f * (length(c.size) + 1)
            // Le centre de l'image est sur un multiple exact du centre du volume.
            let (im, z) = r.render(model, pages: pages, camera: .ortho(origin: o, right: right, up: up, pixelsPerMeter: ppm), mode: mode, clip: clip)
            var d = Drawing(im)
            grid(&d, origin: o, right: right, up: up, ppm: ppm, title: title)
            try write("vues/\(file).jpg", try enc.jpeg(d.image, quality: 0.85), desc)
            func ax(_ v: V3) -> [Double] { ClaudePack.r(v) }
            var e: [String: Any] = ["fichier": "\(file).jpg", "titre": title, "largeur": W, "hauteur": H, "pixels_par_metre": ClaudePack.r(ppm, 10000),
                                    "origine": ax(o), "droite": ax(right), "haut": ax(up), "regard": ax(f)]
            if let c = clip { e["zone_min"] = ClaudePack.r(pointwiseMax(c.min, b.min)); e["zone_max"] = ClaudePack.r(pointwiseMin(c.max, b.max)) }
            if let hn = heights {
                // Altitudes : 0 = vide, sinon y = y_min + valeur / 1000.
                let y0 = b.min.y - 0.01
                let v = z.map { $0 == .greatestFiniteMagnitude ? UInt16(0) : UInt16(clamp(((o.y - $0) - y0) * 1000, 1, 65535)) }
                try write("vues/\(hn).png", enc.gray16(v, width: W, height: H), "Altitudes vues de dessus (PNG 16 bits, mm) : même calage que \(file).jpg ; relief du terrain, hauteurs")
                e["altitudes"] = ["fichier": "\(hn).png", "vide": 0, "y_min": Double(y0), "pas": 0.001]
            }
            out.append(e)
        }
        let X = V3(1, 0, 0), Y = V3(0, 1, 0), Z = V3(0, 0, 1)
        try shot("dessus", "VUE DE DESSUS", right: X, up: -Z, clip: nil, desc: "Vue de dessus de tout le scan, grille de 1 m, axes x et z cotés", heights: "dessus_altitudes")
        try progress.update(0.2)
        try shot("dessus_categories", "NATURE DES SURFACES", right: X, up: -Z, clip: nil, mode: .category, desc: "Même vue, couleur selon la nature des surfaces (légende dans scan.json)")
        for (i, l) in levels.enumerated() {
            let top = min(l.y + 1.4, l.y + (l.ceiling ?? 2.4) - 0.1)
            try shot("niveau_\(i)", "NIVEAU \(i) COUPE A \(String(format: "%.1f", Double(top - l.y))) M", right: X, up: -Z,
                     clip: Bounds(min: V3(-1e4, l.y - 0.6, -1e4), max: V3(1e4, top, 1e4)), desc: "Intérieur du niveau \(i) (sol à y = \(ClaudePack.r(l.y)) m), coupé au-dessus des meubles", poche: true)
        }
        try progress.update(0.55)
        func name(_ d: V3) -> String { info.azimuth(of: d).map { " (\(ScanInfo.cardinal($0)))" } ?? "" }
        for (file, right, look) in [("elevation_zplus", X, -Z), ("elevation_xplus", -Z, -X), ("elevation_zmoins", -X, Z), ("elevation_xmoins", Z, X)] {
            let side = file.hasSuffix("zplus") ? "+Z" : file.hasSuffix("xplus") ? "+X" : file.hasSuffix("zmoins") ? "-Z" : "-X"
            try shot(file, "VUE DEPUIS \(side)", right: right, up: Y, clip: nil, desc: "Élévation vue depuis le côté \(side)\(name(look * -1)), hauteurs cotées", elevation: true)
        }
        return out
    }

    /// Grille métrique : traits tous les mètres, cotes tous les 1, 2 ou 5 m.
    private func grid(_ d: inout Drawing, origin o: V3, right r: V3, up u: V3, ppm: Float, title: String) {
        let W = d.image.width, H = d.image.height
        func axis(_ v: V3) -> (Int, String, Float) {
            let i = abs(v.x) > 0.5 ? 0 : abs(v.y) > 0.5 ? 1 : 2
            return (i, ["X", "Y", "Z"][i], v[i] > 0 ? 1 : -1)
        }
        let every = ppm > 46 ? 1 : ppm > 22 ? 2 : 5
        let ink = SIMD3<UInt8>(181, 86, 43)
        let (ia, na, sa) = axis(r), (ib, nb, sb) = axis(u)
        let ca = o[ia], cb = o[ib]
        let spanA = Float(W) / ppm / 2, spanB = Float(H) / ppm / 2
        for m in Int((ca - spanA).rounded(.down))...Int((ca + spanA).rounded(.up)) {
            let x = Int(Float(W) / 2 + (Float(m) - ca) * sa * ppm)
            guard x >= 0, x < W else { continue }
            for y in 0..<H { d.blend(x, y, ink, m == 0 ? 0.75 : m % 5 == 0 ? 0.42 : 0.2) }
            if m % every == 0, x > 60, x < W - 40 { d.text("\(na)\(m)", x + 4, H - 20) }
        }
        for m in Int((cb - spanB).rounded(.down))...Int((cb + spanB).rounded(.up)) {
            let y = Int(Float(H) / 2 - (Float(m) - cb) * sb * ppm)
            guard y >= 0, y < H else { continue }
            for x in 0..<W { d.blend(x, y, ink, m == 0 ? 0.75 : m % 5 == 0 ? 0.42 : 0.2) }
            if m % every == 0, y > 40, y < H - 30 { d.text("\(nb)\(m)", 4, y + 4) }
        }
        d.text(title + "  GRILLE 1 M", 6, 6)
    }

    // MARK: Plans

    private func writePlans(_ levels: [Level]) throws {
        var n = 0
        func plan(_ file: String, _ p: FloorPlan, _ desc: String, _ ann: [Annotation]) throws {
            guard !p.isEmpty else { return }
            n += 1
            try write("plans/\(file).svg", Data(PlanBuilder.svg(p, annotations: ann).utf8), desc + " (vectoriel, millimètres réels)")
            try write("plans/\(file).dxf", Data(PlanBuilder.dxf(p).utf8), desc + " (DXF, mètres, X = x et Y = -z)")
        }
        for (i, l) in levels.enumerated() {
            var p = FloorPlan()
            p.title = "\(info.name) — niveau \(i)"
            p.section = PlanBuilder.section(model, y: l.y + 1.1, around: l)
            p.rooms = info.rooms.filter { abs($0.floorY - l.y) < 1.2 }
            try plan("niveau_\(i)", p, "Plan du niveau \(i), coupe à 1,10 m du sol" + (p.rooms.isEmpty ? "" : ", murs et ouvertures relevés"), info.annotations.filter { a in a.points.contains { $0.y > l.y - 0.3 && $0.y < l.y + 2.5 } })
        }
        if n == 0 {
            var p = FloorPlan()
            p.title = info.name; p.rooms = info.rooms
            p.section = PlanBuilder.section(model, y: groundY() + 1.1)
            try plan("coupe_exterieure", p, "Coupe horizontale à 1,10 m du sol", info.annotations)
        }
    }
    private func groundY() -> Float {
        var y = [(Float, Float)]()
        for i in model.triangles.indices where model.category[i] == Category.terrain.rawValue || model.category[i] == Category.sol.rawValue { y.append((model.mesh1c(i).y, model.mesh1(i).1)) }
        y.sort { $0.0 < $1.0 }
        let half = y.reduce(Float(0)) { $0 + $1.1 } / 2
        var s: Float = 0
        for (v, a) in y { s += a; if s >= half { return v } }
        return model.bounds.min.y
    }

    // MARK: Photos

    /// Choisit les vues qui montrent le plus de choses utiles et encore jamais vues : le bâti compte
    /// plus que la pelouse, et une vue proche plus qu'une vue lointaine.
    static func select(_ frames: [Keyframe], model: ScanModel, bvh: BVH, count: Int) -> [Int] {
        let ok = frames.indices.filter { frames[$0].usable }
        guard ok.count > count else { return ok }
        let weight: [Float] = Category.allCases.map { c in
            switch c { case .terrain: return 0.25; case .vegetation: return 0.35; case .sol, .plafond: return 0.5; case .porte, .fenetre: return 1.6; default: return 1 }
        }
        var seen = [[(SIMD4<Int32>, Float)]](repeating: [], count: ok.count)
        seen.withUnsafeMutableBufferPointer { b in
            let o = SharedPtr(b.baseAddress!)
            parallelRanges(ok.count, grain: 4) { s, e in
                for n in s..<e {
                    let f = frames[ok[n]], k = f.intrinsics
                    var l = [(SIMD4<Int32>, Float)]()
                    for j in 0..<9 { for i in 0..<12 {
                        let u = (Float(i) + 0.5) / 12 * Float(k.width), v = (Float(j) + 0.5) / 9 * Float(k.height)
                        let d = normalize(f.pose.direction(V3((u - k.cx) / k.fx, -(v - k.cy) / k.fy, -1)))
                        guard let h = bvh.raycast(origin: f.pose.t, direction: d, maxDistance: 25) else { continue }
                        let q = (h.point / 0.8).rounded(.down)
                        let side = abs(d.y) > 0.7 ? 4 : Int32(((atan2(d.z, d.x) / (.pi / 2)).rounded(.down)) + 2) % 4
                        let c = model.category.isEmpty ? 0 : Int(model.category[h.triangle])
                        l.append((SIMD4(Int32(q.x), Int32(q.y), Int32(q.z), Int32(side)), weight[min(c, weight.count - 1)] * min(1, 9 / max(1, h.distance)) * (0.5 + 0.5 * f.sharpness)))
                    } }
                    o[n] = l
                }
            }
        }
        var best = [SIMD4<Int32>: Float](), sel = [Int](), left = Set(seen.indices)
        while sel.count < count, !left.isEmpty {
            var top = (-1, Float(-1))
            for n in left.sorted() {
                var g: Float = 0
                for (c, w) in seen[n] { g += max(0, w - (best[c] ?? 0)) }
                if g > top.1 { top = (n, g) }
            }
            if top.1 <= 0 { break }
            for (c, w) in seen[top.0] { best[c] = max(best[c] ?? 0, w) }
            left.remove(top.0); sel.append(ok[top.0])
        }
        return sel.sorted()
    }

    private func writePhotos() throws {
        guard let src = source, !src.frames.isEmpty else { return }
        let bvh = BVH(positions: model.positions, triangles: model.triangles)
        let ids = ClaudePack.select(src.frames, model: model, bvh: bvh, count: options.photos)
        var cams = [[String: Any]]()
        let cols = 6, tw = 256
        let rows = (ids.count + cols - 1) / cols
        var sheet = Drawing(ImageRGBA(width: cols * tw, height: max(1, rows) * tw * 3 / 4, fill: (32, 30, 28, 255)))
        for (n, i) in ids.enumerated() {
            let f = src.frames[i], name = "photo_\(f.stem).jpg"
            var data: Data?
            if let r = rawPhoto(i) { data = try? enc.resizedJPEG(r, maxDimension: options.photoDimension, quality: 0.78) }
            if data == nil, let c = src.color(i, maxDimension: options.photoDimension) { data = try enc.jpeg(c, quality: 0.78) }
            guard let d = data else { continue }
            try write("photos/\(name)", d)
            if let t = src.color(i, maxDimension: tw) {
                let x = (n % cols) * tw, y = (n / cols) * tw * 3 / 4
                sheet.paste(t, x, y); sheet.text(f.stem, x + 6, y + 6)
            }
            let s = min(1, Float(options.photoDimension) / Float(max(f.intrinsics.width, f.intrinsics.height)))
            let k = f.intrinsics.scaled(toWidth: Int((Float(f.intrinsics.width) * s).rounded()), height: Int((Float(f.intrinsics.height) * s).rounded()))
            var c: [String: Any] = ["fichier": name, "largeur": k.width, "hauteur": k.height, "fx": ClaudePack.r(k.fx), "fy": ClaudePack.r(k.fy), "cx": ClaudePack.r(k.cx), "cy": ClaudePack.r(k.cy),
                                    "camera_vers_monde": f.pose.rows.map { $0.map { ClaudePack.r($0, 1e6) } }, "position": ClaudePack.r(f.pose.t), "regard": ClaudePack.r(-f.pose.z)]
            if let h = bvh.raycast(origin: f.pose.t, direction: -f.pose.z, maxDistance: 30) {
                c["point_au_centre"] = ClaudePack.r(h.point)
                if !model.category.isEmpty { c["surface_au_centre"] = (Category(rawValue: model.category[h.triangle]) ?? .autre).key }
            }
            if let a = info.azimuth(of: -f.pose.z) { c["azimut_deg"] = ClaudePack.r(a, 10) }
            cams.append(c)
            try progress.update(Double(n + 1) / Double(ids.count))
        }
        try write("photos/planche.jpg", try enc.jpeg(sheet.image, quality: 0.8), "Planche-contact numérotée : à ouvrir en premier pour choisir une photo")
        try json("photos/cameras.json", ["convention": "Pose caméra vers monde. Caméra : x à droite, y en haut, regard vers -z (OpenGL, Blender, ARKit). Pixels : origine en haut à gauche. u = fx*x/(-z)+cx, v = cy-fy*y/(-z)", "photos": cams],
                 "Position, orientation et optique de chaque photo ; point du modèle visé au centre")
    }

    // MARK: Fiche et mode d'emploi

    private func manifest(_ levels: [Level]) -> [String: Any] {
        let b = model.bounds, R = { ClaudePack.r($0 as Float) }
        var areas = [String: Any](), legend = [String: Any]()
        for (c, a) in model.areaByCategory() { areas[c.key] = ClaudePack.r(a, 10); legend[c.key] = String(format: "#%02x%02x%02x", c.color.x, c.color.y, c.color.z) }
        var o: [String: Any] = [
            "format": "moellon-pack", "version": 1, "nom": info.name, "date": ISO8601DateFormatter().string(from: info.date),
            "type_de_lieu": info.preset.rawValue, "appareil": info.device, "moteur": info.engine,
            "repere": ["unite": "metre", "vertical": "+Y", "main": "droite", "sol_du_niveau_0": levels.first.map { R($0.y) } as Any? ?? NSNull(),
                       "angle_principal_des_murs_deg": ClaudePack.r(Semantics.mainAngle(model) * 180 / .pi, 100)] as [String: Any],
            "encombrement": ["min": ClaudePack.r(b.min), "max": ClaudePack.r(b.max), "taille": ClaudePack.r(b.size)],
            "triangles": model.triangles.count, "aires_m2": areas, "legende_couleurs": legend,
            "niveaux": levels.enumerated().map { i, l in ["numero": i, "sol_y": R(l.y), "surface_m2": ClaudePack.r(l.area, 10), "hauteur_sous_plafond": l.ceiling.map { R($0) } as Any? ?? NSNull()] as [String: Any] },
            "annotations": info.annotations.map { a -> [String: Any] in
                var d: [String: Any] = ["type": a.kind.rawValue, "texte": a.text, "points": a.points.map { ClaudePack.r($0) }]
                if let l = a.distance { d["distance_m"] = R(l) }
                return d
            },
            "pieces": info.rooms.map { r -> [String: Any] in
                ["surface_m2": r.area.map { ClaudePack.r($0, 100) } as Any? ?? NSNull(), "sol_y": R(r.floorY),
                 "murs": r.walls.map { ["a": [R($0.a.x), R($0.a.y)], "b": [R($0.b.x), R($0.b.y)], "longueur": R(length($0.b - $0.a)), "hauteur": R($0.height), "base_y": R($0.base)] as [String: Any] },
                 "ouvertures": r.openings.map { ["type": $0.kind.rawValue, "a": [R($0.a.x), R($0.a.y)], "b": [R($0.b.x), R($0.b.y)], "largeur": R(length($0.b - $0.a)), "hauteur": R($0.height), "allege": R($0.sill)] as [String: Any] },
                 "mobilier": r.items.map { ["nom": $0.name, "centre": ClaudePack.r($0.center), "taille": ClaudePack.r($0.size), "rotation_deg": ClaudePack.r($0.yaw * 180 / .pi, 10)] as [String: Any] }]
            },
        ]
        if let n = info.northAzimuth { o["nord"] = ["azimut_de_moins_z_deg": ClaudePack.r(n, 10), "fiabilite": "boussole de l'iPad, à ±15° près ; à confirmer"] }
        if let r = info.report { o["traitement"] = ["images": r.framesUsed, "voxel_m": R(r.voxel), "part_photographiee": (r.texturedFraction * 1000).rounded() / 1000] }
        if !info.notes.isEmpty { o["notes"] = info.notes }
        if !options.request.isEmpty { o["demande"] = options.request }
        return o
    }

    private func readme(_ levels: [Level]) -> String {
        let b = model.bounds, s = b.size
        func f(_ v: Float) -> String { String(format: "%.2f", Double(v)).replacingOccurrences(of: ".", with: ",") }
        let df = DateFormatter(); df.locale = Locale(identifier: "fr_FR"); df.dateFormat = "d MMMM yyyy"
        var t = "# \(info.name) — scan 3D du \(df.string(from: info.date))\n\n"
        t += "Dossier produit par l'app iPad Moellon. Il suffit à lui seul : modèle, vues cotées, plans, photos situées dans l'espace.\n\n"
        t += "## Demande\n\n" + (options.request.isEmpty ? "_Aucune consigne jointe : demander à l'utilisateur ce qu'il veut faire de ce scan._" : options.request) + "\n\n"
        if !info.notes.isEmpty { t += "Notes prises sur place : \(info.notes)\n\n" }
        t += "## L'essentiel\n\n- Encombrement : \(f(s.x)) m (x) × \(f(s.z)) m (z) × \(f(s.y)) m (hauteur)\n"
        for (i, l) in levels.enumerated() { t += "- Niveau \(i) : sol à y = \(f(l.y)) m, environ \(String(format: "%.0f", Double(l.area))) m² intérieurs" + (l.ceiling.map { ", hauteur sous plafond \(f($0)) m" } ?? "") + "\n" }
        if let n = info.northAzimuth { t += "- Orientation : l'axe -Z pointe à \(String(format: "%.0f", Double(n)))° du nord (boussole, ±15°)\n" }
        for (i, r) in info.rooms.enumerated() { t += "- Pièce \(i + 1) : \(r.walls.count) murs, \(r.openings.count) ouvertures" + (r.area.map { ", \(f($0)) m²" } ?? "") + "\n" }
        if !info.annotations.isEmpty {
            t += "\n## Mesures et notes posées par l'utilisateur\n\n"
            for a in info.annotations {
                let p = a.points.map { "(\(f($0.x)) ; \(f($0.y)) ; \(f($0.z)))" }.joined(separator: " → ")
                t += "- " + (a.kind == .mesure ? "Mesure" : "Note") + " : \(a.text.isEmpty ? "sans titre" : a.text)" + (a.distance.map { " = \(f($0)) m" } ?? "") + " en \(p)\n"
            }
        }
        t += """

        ## Repère (à respecter partout)

        - Mètres, Y vertical vers le haut, repère direct (main droite). Identique dans tous les fichiers GLB et JSON.
        - Origine : position de l'iPad au début du scan. Le sol n'est donc pas à y = 0 : voir les niveaux ci-dessus.
        - Blender : l'import glTF convertit seul en Z vertical (x, y, z) → (x, -z, y).
        - three.js : aucun changement, charger le GLB tel quel.
        - Plans SVG : millimètres, X à droite, Z vers le bas. Plans DXF : mètres, Y du dessin = -z.
        - Angle principal des murs : \(ClaudePack.r(Semantics.mainAngle(model) * 180 / .pi, 100))° autour de Y ; tourner d'autant pour aligner la maison sur les axes.

        ## Par où commencer

        1. `vues/dessus.jpg`, puis `vues/niveau_*.jpg` : la grille de 1 m cotée permet de lire les coordonnées directement sur l'image.
        2. `photos/planche.jpg` pour choisir les photos utiles, puis les ouvrir une à une. Ne pas tout charger.
        3. `scan.json` pour les valeurs exactes ; `outils/moellon.py` pour tout calcul sur la géométrie.

        ```python
        import sys; sys.path.insert(0, "outils")
        from moellon import Scan
        s = Scan(".")
        s.bornes("mur")                      # encombrement d'une catégorie
        s.coupe(y=1.2)                       # segments (x, z) d'une coupe horizontale
        s.vers_le_bas(1.0, 2.0)              # altitude de la surface au point x, z
        s.photos_de([1.0, 0.8, 2.0])         # photos où ce point est visible, avec le pixel
        s.point_3d("photo_00012.jpg", 640, 400)   # point du modèle sous un pixel
        ```

        ## Précision et pièges

        - LiDAR de l'iPad : ±1 à 2 cm sur une pièce, davantage sur un long parcours (dérive possible de quelques cm sur 20 m). Portée utile 5 m.
        - Pour une cote de fabrication (menuiserie, cuisine), demander une mesure au mètre ruban.
        - Vitres, miroirs, surfaces noires ou brillantes : géométrie absente ou fausse. Se fier aux photos.
        - Arêtes vives arrondies sur environ \(f((info.report?.voxel ?? 0.02) * 1.5)) m ; objets de moins de 3 cm absents du maillage.
        - Catégories de surface automatiques : bonnes pour murs, sols et plafonds, indicatives pour le reste.
        - Les textures contiennent l'éclairage du moment (ombres comprises).

        ## Fichiers


        """
        for (p, d) in files { t += "- `\(p)` : \(d)\n" }
        return t
    }
}

extension ScanModel {
    @inline(__always) func mesh1c(_ i: Int) -> V3 {
        let t = triangles[i]
        return (positions[Int(t.x)] + positions[Int(t.y)] + positions[Int(t.z)]) / 3
    }
    /// Simplification qui respecte les îlots de texture : les coutures sont des bords, tenus en place.
    public func simplifiedKeepingTexture(to n: Int) -> ScanModel {
        guard triangles.count > n else { return self }
        let mesh = Mesh(positions: positions, normals: [], triangles: triangles)
        let ids = mesh.simplifyTracked(targetTriangles: n)
        var out = ScanModel()
        out.textures = textures
        var remap = [Int32](repeating: -1, count: positions.count)
        func v(_ i: UInt32) -> UInt32 {
            let k = Int(i)
            if remap[k] < 0 {
                remap[k] = Int32(out.positions.count)
                out.positions.append(positions[k]); out.normals.append(normals[k]); out.uvs.append(uvs[k])
                if !colors.isEmpty { out.colors.append(colors[k]) }
            }
            return UInt32(remap[k])
        }
        for (t, f) in ids {
            out.triangles.append(Tri(v(t.x), v(t.y), v(t.z)))
            out.page.append(page[Int(f)]); out.category.append(category.isEmpty ? 0 : category[Int(f)])
        }
        return out
    }

    /// Version allégée sans texture : sommets soudés, couleur par sommet, catégories conservées.
    public func lightweight(to n: Int) -> ScanModel {
        let w = Semantics.weld(positions)
        var mesh = Mesh(positions: positions, normals: [], triangles: triangles.map { Tri(w[Int($0.x)], w[Int($0.y)], w[Int($0.z)]) })
        mesh.compact()
        mesh.makeManifold()
        mesh.simplify(targetTriangles: n)
        mesh.computeNormals()
        let g: Float = 0.2
        func key(_ p: V3) -> SIMD3<Int32> { let q = (p / g).rounded(.down); return SIMD3(Int32(q.x), Int32(q.y), Int32(q.z)) }
        var faces = [SIMD3<Int32>: [Int32]]()
        for i in triangles.indices { faces[key(mesh1c(i)), default: []].append(Int32(i)) }
        /// Triangle d'origine le plus proche, d'orientation comparable.
        func nearest(_ p: V3, _ nrm: V3) -> Int {
            let k = key(p)
            var best = 0, bd = Float.greatestFiniteMagnitude
            for r: Int32 in 0...4 {
                for x in -r...r { for y in -r...r { for z in -r...r where max(abs(x), max(abs(y), abs(z))) == r {
                    for i in faces[k &+ SIMD3(x, y, z)] ?? [] {
                        let d = length(mesh1c(Int(i)) - p) + (1 - dot(mesh1(Int(i)).0, nrm)) * 0.15
                        if d < bd { bd = d; best = Int(i) }
                    }
                } } }
                if bd < Float(r + 1) * g { break }
            }
            return best
        }
        var out = ScanModel()
        out.positions = mesh.positions; out.normals = mesh.normals; out.triangles = mesh.triangles
        var col = [SIMD3<UInt8>](repeating: SIMD3(180, 176, 168), count: mesh.positions.count)
        var cat = [UInt8](repeating: 0, count: mesh.triangles.count)
        col.withUnsafeMutableBufferPointer { cp in cat.withUnsafeMutableBufferPointer { kp in
            guard let cb = cp.baseAddress, let kb = kp.baseAddress else { return }
            let co = SharedPtr(cb), ko = SharedPtr(kb), hasCat = !category.isEmpty, hasCol = !colors.isEmpty
            let mp = mesh
            parallelRanges(mp.positions.count, grain: 2048) { a, b in
                for i in a..<b where hasCol {
                    let t = triangles[nearest(mp.positions[i], mp.normals[i])]
                    var bi = t.x, bd = Float.greatestFiniteMagnitude
                    for v in [t.x, t.y, t.z] { let d = length(positions[Int(v)] - mp.positions[i]); if d < bd { bd = d; bi = v } }
                    co[i] = colors[Int(bi)]
                }
            }
            parallelRanges(mp.triangles.count, grain: 2048) { a, b in
                for i in a..<b where hasCat { ko[i] = category[nearest(mp.centroid(i), mp.faceNormalArea(i).0)] }
            }
        } }
        out.colors = col; out.category = cat
        return out
    }
}
