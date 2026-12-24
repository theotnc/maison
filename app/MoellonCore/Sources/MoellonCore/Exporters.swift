import Foundation

public enum ExportFormat: String, CaseIterable, Sendable { case glb, fbx, obj, usdz, ply }

/// Écriture des formats 3D. Tous sont en Y vertical ; mètres, sauf FBX (centimètres, unité native du format).
public enum Exporter {
    /// Un objet par catégorie de surface, ses triangles rangés par page de texture.
    struct Part { var name: String; var category: Category?; var model: ScanModel }

    static func parts(_ m: ScanModel, split: Bool) -> [Part] {
        func sorted(_ x: ScanModel) -> ScanModel {
            guard !x.page.isEmpty, x.textures.count > 1 else { return x }
            var y = x
            let o = x.triangles.indices.sorted { x.page[$0] != x.page[$1] ? x.page[$0] < x.page[$1] : $0 < $1 }
            y.triangles = o.map { x.triangles[$0] }; y.page = o.map { x.page[$0] }
            if !x.category.isEmpty { y.category = o.map { x.category[$0] } }
            return y
        }
        guard split, !m.category.isEmpty else { return [Part(name: "scan", category: nil, model: sorted(m))] }
        return Category.allCases.compactMap { c in
            let s = m.filtered { m.category[$0] == c.rawValue }
            return s.triangles.isEmpty ? nil : Part(name: c.key, category: c, model: sorted(s))
        }
    }
    /// Plages de triangles consécutifs d'une même page.
    static func runs(_ m: ScanModel) -> [(page: Int, range: Range<Int>)] {
        guard !m.page.isEmpty else { return [(0, 0..<m.triangles.count)] }
        var out = [(page: Int, range: Range<Int>)](), s = 0
        for i in 1...max(1, m.page.count) where i == m.page.count || m.page[i] != m.page[s] { out.append((Int(m.page[s]), s..<i)); s = i }
        return out
    }
    public static func textureName(_ i: Int, _ t: EncodedTexture) -> String { "texture_\(i + 1).\(t.ext)" }
    /// Nom de fichier sûr : lettres sans accent, chiffres, tirets.
    public static func slug(_ s: String) -> String {
        var out = ""
        for c in s.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: Locale(identifier: "fr_FR")).unicodeScalars {
            if (97...122).contains(c.value) || (48...57).contains(c.value) { out.unicodeScalars.append(c) }
            else if !out.isEmpty && out.last != "-" { out.append("-") }
        }
        while out.last == "-" { out.removeLast() }
        return out.isEmpty ? "scan" : String(out.prefix(60))
    }

    // MARK: OBJ

    /// Fichiers d'un OBJ : géométrie soudée, matériaux et textures.
    public static func obj(_ m: ScanModel, name: String, split: Bool = true) -> [(String, Data)] {
        var b = ByteBuffer(capacity: m.positions.count * 90)
        b.text("# \(name)\n# Unites : metres, axe Y vertical\nmtllib \(name).mtl\n")
        var v0 = 1, t0 = 1, n0 = 1
        for p in parts(m, split: split) {
            let q = p.model, w = Semantics.weld(q.positions)
            var idx = [Int](repeating: 0, count: q.positions.count), n = 0
            b.text("o \(p.name)\n")
            for i in q.positions.indices where Int(w[i]) == i {
                idx[i] = n; n += 1
                let x = q.positions[i]
                b.text("v "); b.fixed(x.x); b.u8(32); b.fixed(x.y); b.u8(32); b.fixed(x.z); b.u8(10)
            }
            for i in q.positions.indices where Int(w[i]) == i {
                let x = q.normals[i]
                b.text("vn "); b.fixed(x.x, 3); b.u8(32); b.fixed(x.y, 3); b.u8(32); b.fixed(x.z, 3); b.u8(10)
            }
            for u in q.uvs { b.text("vt "); b.fixed(u.x, 6); b.u8(32); b.fixed(1 - u.y, 6); b.u8(10) }
            for r in runs(q) {
                if !m.textures.isEmpty { b.text("usemtl matiere_\(r.page + 1)\n") }
                for f in r.range {
                    let t = q.triangles[f]
                    b.u8(102)
                    for i in [Int(t.x), Int(t.y), Int(t.z)] {
                        let k = idx[Int(w[i])]
                        b.u8(32); b.int(v0 + k); b.u8(47)
                        if !q.uvs.isEmpty { b.int(t0 + i) }
                        b.u8(47); b.int(n0 + k)
                    }
                    b.u8(10)
                }
            }
            v0 += n; n0 += n; t0 += q.uvs.count
        }
        var mtl = "# \(name)\n"
        var files: [(String, Data)] = []
        for (i, t) in m.textures.enumerated() {
            let f = "textures/" + textureName(i, t)
            mtl += "newmtl matiere_\(i + 1)\nKa 1 1 1\nKd 1 1 1\nKs 0 0 0\nNs 1\nillum 1\nmap_Kd \(f)\n\n"
            files.append((f, t.data))
        }
        return [("\(name).obj", b.data), ("\(name).mtl", Data(mtl.utf8))] + files
    }

    // MARK: GLB

    public static func glb(_ m: ScanModel, name: String, split: Bool = true, extras: [String: Any] = [:]) throws -> Data {
        var bin = ByteBuffer(capacity: m.positions.count * 40 + m.triangles.count * 12)
        var views = [[String: Any]](), acc = [[String: Any]](), meshes = [[String: Any]](), nodes = [[String: Any]]()
        func view(_ target: Int?, _ f: (inout ByteBuffer) -> Void) -> Int {
            bin.pad(to: 4)
            let s = bin.bytes.count
            f(&bin)
            var v: [String: Any] = ["buffer": 0, "byteOffset": s, "byteLength": bin.bytes.count - s]
            if let t = target { v["target"] = t }
            views.append(v)
            return views.count - 1
        }
        func floats(_ a: V3) -> [Double] { [Double(a.x), Double(a.y), Double(a.z)] }
        for p in parts(m, split: split) {
            let q = p.model, n = q.positions.count, b = q.bounds
            let vp = view(34962) { o in for v in q.positions { o.value(v.x); o.value(v.y); o.value(v.z) } }
            acc.append(["bufferView": vp, "componentType": 5126, "count": n, "type": "VEC3", "min": floats(b.min), "max": floats(b.max)])
            var attr: [String: Any] = ["POSITION": acc.count - 1]
            let vn = view(34962) { o in for v in q.normals { let u = normalize(v); o.value(u.x); o.value(u.y); o.value(u.z) } }
            acc.append(["bufferView": vn, "componentType": 5126, "count": n, "type": "VEC3"]); attr["NORMAL"] = acc.count - 1
            if !q.uvs.isEmpty, !m.textures.isEmpty {
                let vt = view(34962) { o in for v in q.uvs { o.value(v.x); o.value(v.y) } }
                acc.append(["bufferView": vt, "componentType": 5126, "count": n, "type": "VEC2"]); attr["TEXCOORD_0"] = acc.count - 1
            } else if !q.colors.isEmpty {
                let vc = view(34962) { o in for v in q.colors { o.u8(v.x); o.u8(v.y); o.u8(v.z); o.u8(255) } }
                acc.append(["bufferView": vc, "componentType": 5121, "normalized": true, "count": n, "type": "VEC4"]); attr["COLOR_0"] = acc.count - 1
            }
            var prims = [[String: Any]]()
            for r in runs(q) {
                let vi = view(34963) { o in for f in r.range { let t = q.triangles[f]; o.value(t.x); o.value(t.y); o.value(t.z) } }
                acc.append(["bufferView": vi, "componentType": 5125, "count": r.range.count * 3, "type": "SCALAR"])
                prims.append(["attributes": attr, "indices": acc.count - 1, "material": m.textures.isEmpty ? 0 : r.page])
            }
            meshes.append(["name": p.name, "primitives": prims])
            var node: [String: Any] = ["name": p.name, "mesh": meshes.count - 1]
            if let c = p.category { node["extras"] = ["categorie": c.key] }
            nodes.append(node)
        }
        var images = [[String: Any]](), tex = [[String: Any]](), mats = [[String: Any]]()
        for (i, t) in m.textures.enumerated() {
            let v = view(nil) { $0.raw(t.data) }
            images.append(["bufferView": v, "mimeType": t.mime, "name": "texture_\(i + 1)"])
            tex.append(["source": i, "sampler": 0])
            mats.append(["name": "matiere_\(i + 1)", "pbrMetallicRoughness": ["baseColorTexture": ["index": i], "metallicFactor": 0, "roughnessFactor": 1]])
        }
        if mats.isEmpty { mats.append(["name": "matiere", "pbrMetallicRoughness": ["metallicFactor": 0, "roughnessFactor": 1]]) }
        bin.pad(to: 4)
        let children = Array(0..<nodes.count)
        var root: [String: Any] = ["name": name, "children": children]
        if !extras.isEmpty { root["extras"] = extras }
        nodes.append(root)
        var doc: [String: Any] = [
            "asset": ["version": "2.0", "generator": "Moellon"],
            "scene": 0, "scenes": [["nodes": [nodes.count - 1], "name": name]],
            "nodes": nodes, "meshes": meshes, "accessors": acc, "bufferViews": views,
            "buffers": [["byteLength": bin.bytes.count]], "materials": mats,
        ]
        if !images.isEmpty {
            doc["images"] = images; doc["textures"] = tex
            doc["samplers"] = [["magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071]]
        }
        var js = [UInt8](try JSONSerialization.data(withJSONObject: doc, options: [.sortedKeys, .withoutEscapingSlashes]))
        while js.count % 4 != 0 { js.append(32) }
        var out = ByteBuffer(capacity: js.count + bin.bytes.count + 28)
        out.text("glTF"); out.value(UInt32(2)); out.value(UInt32(28 + js.count + bin.bytes.count))
        out.value(UInt32(js.count)); out.text("JSON"); out.array(js)
        out.value(UInt32(bin.bytes.count)); out.text("BIN\0"); out.array(bin.bytes)
        return out.data
    }

    // MARK: PLY

    public static func ply(_ m: ScanModel, name: String) -> Data {
        let w = Semantics.weld(m.positions)
        var idx = [Int32](repeating: 0, count: m.positions.count), n: Int32 = 0
        for i in m.positions.indices where Int(w[i]) == i { idx[i] = n; n += 1 }
        var b = ByteBuffer(capacity: Int(n) * 27 + m.triangles.count * 14 + 500)
        b.text("ply\nformat binary_little_endian 1.0\ncomment \(name) - metres, Y vertical\nelement vertex \(n)\nproperty float x\nproperty float y\nproperty float z\nproperty float nx\nproperty float ny\nproperty float nz\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nelement face \(m.triangles.count)\nproperty list uchar int vertex_indices\nproperty uchar categorie\nend_header\n")
        for i in m.positions.indices where Int(w[i]) == i {
            let p = m.positions[i], q = m.normals[i], c = m.colors.isEmpty ? SIMD3<UInt8>(200, 200, 200) : m.colors[i]
            b.value(p.x); b.value(p.y); b.value(p.z); b.value(q.x); b.value(q.y); b.value(q.z); b.u8(c.x); b.u8(c.y); b.u8(c.z)
        }
        for (i, t) in m.triangles.enumerated() {
            b.u8(3); b.value(idx[Int(w[Int(t.x)])]); b.value(idx[Int(w[Int(t.y)])]); b.value(idx[Int(w[Int(t.z)])])
            b.u8(m.category.isEmpty ? 0 : m.category[i])
        }
        return b.data
    }

    // MARK: USDZ

    /// Paquet USDZ (Quick Look, Réalité augmentée, Blender, Reality Composer).
    public static func usdz(_ m: ScanModel, name: String, to url: URL, split: Bool = true) throws {
        var b = ByteBuffer(capacity: m.positions.count * 120)
        b.text("#usda 1.0\n(\n    defaultPrim = \"Scan\"\n    metersPerUnit = 1\n    upAxis = \"Y\"\n)\n\ndef Xform \"Scan\" (\n    kind = \"component\"\n)\n{\n    def Scope \"Matieres\"\n    {\n")
        for (i, t) in m.textures.enumerated() {
            let p = "/Scan/Matieres/Matiere_\(i + 1)"
            b.text("""
                    def Material "Matiere_\(i + 1)"
                    {
                        token outputs:surface.connect = <\(p)/Surface.outputs:surface>
                        def Shader "Surface"
                        {
                            uniform token info:id = "UsdPreviewSurface"
                            color3f inputs:diffuseColor.connect = <\(p)/Image.outputs:rgb>
                            float inputs:metallic = 0
                            float inputs:roughness = 1
                            token outputs:surface
                        }
                        def Shader "Coordonnees"
                        {
                            uniform token info:id = "UsdPrimvarReader_float2"
                            string inputs:varname = "st"
                            float2 outputs:result
                        }
                        def Shader "Image"
                        {
                            uniform token info:id = "UsdUVTexture"
                            asset inputs:file = @textures/\(textureName(i, t))@
                            float2 inputs:st.connect = <\(p)/Coordonnees.outputs:result>
                            token inputs:wrapS = "clamp"
                            token inputs:wrapT = "clamp"
                            token inputs:sourceColorSpace = "sRGB"
                            float3 outputs:rgb
                        }
                    }

            """)
        }
        b.text("    }\n")
        for p in parts(m, split: split) { for r in runs(p.model) {
            let q = p.model.filtered { r.range.contains($0) }, bb = q.bounds
            b.text("    def Mesh \"\(p.name)_\(r.page + 1)\" (\n        prepend apiSchemas = [\"MaterialBindingAPI\"]\n    )\n    {\n        uniform bool doubleSided = 1\n        uniform token subdivisionScheme = \"none\"\n")
            b.text("        float3[] extent = [("); b.fixed(bb.min.x); b.text(", "); b.fixed(bb.min.y); b.text(", "); b.fixed(bb.min.z); b.text("), (")
            b.fixed(bb.max.x); b.text(", "); b.fixed(bb.max.y); b.text(", "); b.fixed(bb.max.z); b.text(")]\n")
            b.text("        int[] faceVertexCounts = [")
            for i in q.triangles.indices { if i > 0 { b.u8(44) }; b.u8(51) }
            b.text("]\n        int[] faceVertexIndices = [")
            for (i, t) in q.triangles.enumerated() { if i > 0 { b.u8(44) }; b.int(Int(t.x)); b.u8(44); b.int(Int(t.y)); b.u8(44); b.int(Int(t.z)) }
            func list(_ a: [V3], _ d: Int) { for (i, v) in a.enumerated() { if i > 0 { b.u8(44) }; b.u8(40); b.fixed(v.x, d); b.u8(44); b.fixed(v.y, d); b.u8(44); b.fixed(v.z, d); b.u8(41) } }
            b.text("]\n        point3f[] points = ["); list(q.positions, 4)
            b.text("]\n        normal3f[] normals = ["); list(q.normals, 3); b.text("] (\n            interpolation = \"vertex\"\n        )\n")
            if !q.uvs.isEmpty {
                b.text("        texCoord2f[] primvars:st = [")
                for (i, v) in q.uvs.enumerated() { if i > 0 { b.u8(44) }; b.u8(40); b.fixed(v.x, 6); b.u8(44); b.fixed(1 - v.y, 6); b.u8(41) }
                b.text("] (\n            interpolation = \"vertex\"\n        )\n")
            }
            if !m.textures.isEmpty { b.text("        rel material:binding = </Scan/Matieres/Matiere_\(r.page + 1)>\n") }
            b.text("    }\n")
        } }
        b.text("}\n")
        let z = try ZipWriter(url: url, alignment: 64)
        try z.add("scan.usda", b.data)
        for (i, t) in m.textures.enumerated() { try z.add("textures/" + textureName(i, t), t.data) }
        try z.finish()
    }
}
