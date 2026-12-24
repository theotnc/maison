import Foundation

/// Jeu de données brut pour la photogrammétrie sur ordinateur et le gaussian splatting :
/// images, profondeurs, poses au format Nerfstudio (transforms.json) et COLMAP (texte).
public enum DatasetExport {
    public static func write(to dir: URL, source: FrameSource, model: ScanModel?, rawPhoto: (Int) -> Data?, encoder: ImageEncoder,
                             progress: Progression = Progression()) throws {
        let fm = FileManager.default
        try? fm.removeItem(at: dir)
        for d in ["images", "depth", "colmap"] { try fm.createDirectory(at: dir.appendingPathComponent(d), withIntermediateDirectories: true) }
        var frames = [[String: Any]](), cams = "# CAMERA_ID MODEL WIDTH HEIGHT PARAMS\n", imgs = "# IMAGE_ID QW QX QY QZ TX TY TZ CAMERA_ID NAME (puis une ligne vide)\n"
        let ids = source.frames.indices.filter { source.frames[$0].usable }
        try progress.step("jeu de données", from: 0, to: 0.95)
        for (n, i) in ids.enumerated() {
            let f = source.frames[i], name = "\(f.stem).jpg", k = f.intrinsics
            guard let d = try rawPhoto(i) ?? source.color(i, maxDimension: 1 << 14).map({ try encoder.jpeg($0, quality: 0.92) }) else { continue }
            try d.write(to: dir.appendingPathComponent("images/\(name)"))
            var o: [String: Any] = ["file_path": "images/\(name)", "transform_matrix": f.pose.rows.map { $0.map { ClaudePack.r($0, 1e7) } },
                                    "fl_x": Double(k.fx), "fl_y": Double(k.fy), "cx": Double(k.cx), "cy": Double(k.cy), "w": k.width, "h": k.height]
            if let z = source.depth(i) {
                try encoder.gray16(z.millimetres, width: z.width, height: z.height).write(to: dir.appendingPathComponent("depth/\(f.stem).png"))
                o["depth_file_path"] = "depth/\(f.stem).png"
            }
            frames.append(o)
            // COLMAP : monde → caméra, x à droite, y en bas, z vers l'avant.
            let w = f.pose.rigidInverse
            let flip = M4(x: V3(1, 0, 0), y: V3(0, -1, 0), z: V3(0, 0, -1), t: V3(0, 0, 0))
            let c = flip * w, q = Quat(c).v
            func s(_ v: Float) -> String { String(format: "%.7f", Double(v)) }
            cams += "\(n + 1) PINHOLE \(k.width) \(k.height) \(s(k.fx)) \(s(k.fy)) \(s(k.cx)) \(s(k.cy))\n"
            imgs += "\(n + 1) \(s(q.w)) \(s(q.x)) \(s(q.y)) \(s(q.z)) \(s(c.t.x)) \(s(c.t.y)) \(s(c.t.z)) \(n + 1) \(name)\n\n"
            try progress.update(Double(n + 1) / Double(ids.count))
        }
        var pts = "# POINT3D_ID X Y Z R G B ERROR TRACK\n"
        if let m = model {
            let step = max(1, m.positions.count / 80_000)
            for (n, i) in stride(from: 0, to: m.positions.count, by: step).enumerated() {
                let p = m.positions[i], c = m.colors.isEmpty ? SIMD3<UInt8>(180, 180, 180) : m.colors[i]
                pts += "\(n + 1) \(String(format: "%.4f %.4f %.4f", Double(p.x), Double(p.y), Double(p.z))) \(c.x) \(c.y) \(c.z) 0.01\n"
            }
            try Exporter.ply(m, name: "scan").write(to: dir.appendingPathComponent("points.ply"))
        }
        try Data(cams.utf8).write(to: dir.appendingPathComponent("colmap/cameras.txt"))
        try Data(imgs.utf8).write(to: dir.appendingPathComponent("colmap/images.txt"))
        try Data(pts.utf8).write(to: dir.appendingPathComponent("colmap/points3D.txt"))
        var t: [String: Any] = ["camera_model": "PINHOLE", "orientation_override": "none", "depth_unit_scale_factor": 0.001, "frames": frames]
        if model != nil { t["ply_file_path"] = "points.ply" }
        try JSONSerialization.data(withJSONObject: t, options: [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]).write(to: dir.appendingPathComponent("transforms.json"))
        try Data("""
        Jeu de données Moellon. Mètres, Y vertical.
        - images/ : photos d'origine
        - depth/ : profondeur LiDAR, PNG 16 bits en millimètres (0 = inconnu)
        - transforms.json : poses au format Nerfstudio (caméra vers monde, OpenGL)
        - colmap/ : mêmes poses au format texte COLMAP (RealityScan, gaussian splatting)
        - moellon/ : relevé brut, pour relancer le traitement avec `moellon-cli traiter <ce dossier> <destination> maximale`
        """.utf8).write(to: dir.appendingPathComponent("LISEZMOI.txt"))
        try progress.update(1)
    }
}
