import Foundation

/// Écriture FBX binaire 7.4, lisible par Blender, Unreal, Unity, 3ds Max, Maya, Cinema 4D, SketchUp.
/// Coordonnées en centimètres (UnitScaleFactor = 1), Y vertical, textures incorporées.
private struct Node {
    enum Prop { case i32(Int32), i64(Int64), f64(Double), bool(Bool), str(String), raw(Data), i32s([Int32]), f64s([Double]) }
    var name: String
    var props: [Prop]
    var kids: [Node]
    init(_ n: String, _ p: [Prop] = [], _ k: [Node] = []) { name = n; props = p; kids = k }

    func write(_ b: inout ByteBuffer, last: Bool) {
        let head = b.bytes.count
        b.value(UInt32(0)); b.value(UInt32(props.count)); b.value(UInt32(0)); b.u8(UInt8(name.utf8.count)); b.text(name)
        let p0 = b.bytes.count
        for p in props {
            switch p {
            case .i32(let v): b.text("I"); b.value(v)
            case .i64(let v): b.text("L"); b.value(v)
            case .f64(let v): b.text("D"); b.value(v)
            case .bool(let v): b.text("C"); b.u8(v ? 1 : 0)
            case .str(let v): b.text("S"); b.value(UInt32(v.utf8.count)); b.text(v)
            case .raw(let v): b.text("R"); b.value(UInt32(v.count)); b.raw(v)
            case .i32s(let v): b.text("i"); b.value(UInt32(v.count)); b.value(UInt32(0)); b.value(UInt32(v.count * 4)); b.array(v)
            case .f64s(let v): b.text("d"); b.value(UInt32(v.count)); b.value(UInt32(0)); b.value(UInt32(v.count * 8)); b.array(v)
            }
        }
        let plen = b.bytes.count - p0
        if !kids.isEmpty {
            for (i, k) in kids.enumerated() { k.write(&b, last: i == kids.count - 1) }
            b.array([UInt8](repeating: 0, count: 13))
        } else if props.isEmpty && !last {
            b.array([UInt8](repeating: 0, count: 13))
        }
        func patch(_ at: Int, _ v: Int) { withUnsafeBytes(of: UInt32(v)) { for i in 0..<4 { b.bytes[at + i] = $0[i] } } }
        patch(head, b.bytes.count); patch(head + 8, plen)
    }
}

extension Exporter {
    public static func fbx(_ m: ScanModel, name: String, split: Bool = true) -> Data {
        typealias P = Node.Prop
        func cls(_ n: String, _ c: String) -> P { .str(n + "\u{0}\u{1}" + c) }
        func pr(_ n: String, _ t: String, _ l: String, _ f: String, _ v: [P]) -> Node { Node("P", [.str(n), .str(t), .str(l), .str(f)] + v) }
        func v3(_ n: String, _ t: String, _ x: Double, _ y: Double, _ z: Double) -> Node { pr(n, t, "", "A", [.f64(x), .f64(y), .f64(z)]) }
        var nextID: Int64 = 1_000_000
        func id() -> Int64 { nextID += 1; return nextID }
        var objects = [Node](), links = [Node]()
        func oo(_ a: Int64, _ b: Int64) { links.append(Node("C", [.str("OO"), .i64(a), .i64(b)])) }

        let rootAttr = id(), root = id()
        objects.append(Node("NodeAttribute", [.i64(rootAttr), cls(name, "NodeAttribute"), .str("Null")], [Node("TypeFlags", [.str("Null")])]))
        func modelNode(_ i: Int64, _ n: String, _ t: String) -> Node {
            Node("Model", [.i64(i), cls(n, "Model"), .str(t)], [
                Node("Version", [.i32(232)]),
                Node("Properties70", [], [
                    pr("RotationActive", "bool", "", "", [.i32(1)]), pr("InheritType", "enum", "", "", [.i32(1)]),
                    pr("DefaultAttributeIndex", "int", "Integer", "", [.i32(0)]),
                    v3("Lcl Translation", "Lcl Translation", 0, 0, 0), v3("Lcl Rotation", "Lcl Rotation", 0, 0, 0), v3("Lcl Scaling", "Lcl Scaling", 1, 1, 1),
                ]),
                Node("Shading", [.bool(true)]), Node("Culling", [.str("CullingOff")]),
            ])
        }
        objects.append(modelNode(root, name, "Null"))
        oo(root, 0); oo(rootAttr, root)

        var matIDs = [Int64]()
        for i in 0..<max(1, m.textures.count) {
            let mid = id(); matIDs.append(mid)
            objects.append(Node("Material", [.i64(mid), cls("matiere_\(i + 1)", "Material"), .str("")], [
                Node("Version", [.i32(102)]), Node("ShadingModel", [.str("Phong")]), Node("MultiLayer", [.i32(0)]),
                Node("Properties70", [], [
                    pr("DiffuseColor", "Color", "", "A", [.f64(1), .f64(1), .f64(1)]), pr("DiffuseFactor", "Number", "", "A", [.f64(1)]),
                    pr("SpecularColor", "Color", "", "A", [.f64(0), .f64(0), .f64(0)]), pr("SpecularFactor", "Number", "", "A", [.f64(0)]),
                    pr("Shininess", "Number", "", "A", [.f64(0)]), pr("ShininessExponent", "Number", "", "A", [.f64(0)]),
                    pr("ReflectionFactor", "Number", "", "A", [.f64(0)]),
                ]),
            ]))
            guard i < m.textures.count else { continue }
            let t = m.textures[i], f = textureName(i, t), tid = id(), vid = id()
            objects.append(Node("Texture", [.i64(tid), cls("texture_\(i + 1)", "Texture"), .str("")], [
                Node("Type", [.str("TextureVideoClip")]), Node("Version", [.i32(202)]),
                Node("TextureName", [cls("texture_\(i + 1)", "Texture")]),
                Node("Properties70", [], [pr("UVSet", "KString", "", "", [.str("UVMap")]), pr("UseMaterial", "bool", "", "", [.i32(1)]),
                                          pr("WrapModeU", "enum", "", "", [.i32(1)]), pr("WrapModeV", "enum", "", "", [.i32(1)])]),
                Node("Media", [cls("texture_\(i + 1)", "Video")]), Node("FileName", [.str(f)]), Node("RelativeFilename", [.str(f)]),
                Node("ModelUVTranslation", [.f64(0), .f64(0)]), Node("ModelUVScaling", [.f64(1), .f64(1)]),
                Node("Texture_Alpha_Source", [.str("None")]), Node("Cropping", [.i32(0), .i32(0), .i32(0), .i32(0)]),
            ]))
            objects.append(Node("Video", [.i64(vid), cls("texture_\(i + 1)", "Video"), .str("Clip")], [
                Node("Type", [.str("Clip")]),
                Node("Properties70", [], [pr("Path", "KString", "XRefUrl", "", [.str(f)])]),
                Node("UseMipMap", [.i32(0)]), Node("Filename", [.str(f)]), Node("RelativeFilename", [.str(f)]), Node("Content", [.raw(t.data)]),
            ]))
            links.append(Node("C", [.str("OP"), .i64(tid), .i64(mid), .str("DiffuseColor")]))
            oo(vid, tid)
        }

        var nGeo: Int32 = 0
        for p in parts(m, split: split) {
            let q = p.model, w = Semantics.weld(q.positions), gid = id(), oid = id()
            nGeo += 1
            var idx = [Int32](repeating: 0, count: q.positions.count), verts = [Double](), nors = [Double](), n: Int32 = 0
            for i in q.positions.indices where Int(w[i]) == i {
                idx[i] = n; n += 1
                let v = q.positions[i] * 100, u = q.normals[i]
                verts += [Double(v.x), Double(v.y), Double(v.z)]; nors += [Double(u.x), Double(u.y), Double(u.z)]
            }
            var poly = [Int32](), uvi = [Int32](), pn = [Double]()
            poly.reserveCapacity(q.triangles.count * 3); uvi.reserveCapacity(q.triangles.count * 3); pn.reserveCapacity(q.triangles.count * 9)
            for t in q.triangles {
                for (k, v) in [t.x, t.y, t.z].enumerated() {
                    let j = idx[Int(w[Int(v)])]
                    poly.append(k == 2 ? ~j : j); uvi.append(Int32(v))
                    pn.append(nors[Int(j) * 3]); pn.append(nors[Int(j) * 3 + 1]); pn.append(nors[Int(j) * 3 + 2])
                }
            }
            // Matériaux locaux à l'objet : seules les pages utilisées sont reliées.
            let used = runs(q).map { $0.page }
            var local = [Int: Int32](); for u in used where local[u] == nil { local[u] = Int32(local.count) }
            var layers = [Node("LayerElement", [], [Node("Type", [.str("LayerElementNormal")]), Node("TypedIndex", [.i32(0)])]),
                          Node("LayerElement", [], [Node("Type", [.str("LayerElementMaterial")]), Node("TypedIndex", [.i32(0)])])]
            var geo = [Node("GeometryVersion", [.i32(124)]), Node("Vertices", [.f64s(verts)]), Node("PolygonVertexIndex", [.i32s(poly)]),
                       Node("LayerElementNormal", [.i32(0)], [Node("Version", [.i32(101)]), Node("Name", [.str("")]),
                            Node("MappingInformationType", [.str("ByPolygonVertex")]), Node("ReferenceInformationType", [.str("Direct")]), Node("Normals", [.f64s(pn)])])]
            if !q.uvs.isEmpty {
                geo.append(Node("LayerElementUV", [.i32(0)], [Node("Version", [.i32(101)]), Node("Name", [.str("UVMap")]),
                    Node("MappingInformationType", [.str("ByPolygonVertex")]), Node("ReferenceInformationType", [.str("IndexToDirect")]),
                    Node("UV", [.f64s(q.uvs.flatMap { [Double($0.x), Double(1 - $0.y)] })]), Node("UVIndex", [.i32s(uvi)])]))
                layers.append(Node("LayerElement", [], [Node("Type", [.str("LayerElementUV")]), Node("TypedIndex", [.i32(0)])]))
            }
            let single = local.count <= 1
            let mats: [Int32] = single ? [0] : q.page.map { local[Int($0)]! }
            geo.append(Node("LayerElementMaterial", [.i32(0)], [Node("Version", [.i32(101)]), Node("Name", [.str("")]),
                Node("MappingInformationType", [.str(single ? "AllSame" : "ByPolygon")]), Node("ReferenceInformationType", [.str("IndexToDirect")]), Node("Materials", [.i32s(mats)])]))
            geo.append(Node("Layer", [.i32(0)], [Node("Version", [.i32(100)])] + layers))
            objects.append(Node("Geometry", [.i64(gid), cls(p.name, "Geometry"), .str("Mesh")], geo))
            objects.append(modelNode(oid, p.name, "Mesh"))
            oo(oid, root); oo(gid, oid)
            for (u, _) in local.sorted(by: { $0.value < $1.value }) { oo(matIDs[min(u, matIDs.count - 1)], oid) }
        }
        let nT = Int32(m.textures.count)
        func def(_ t: String, _ c: Int32) -> Node { Node("ObjectType", [.str(t)], [Node("Count", [.i32(c)])]) }
        var defs = [def("GlobalSettings", 1), def("NodeAttribute", 1), def("Model", nGeo + 1), def("Geometry", nGeo), def("Material", Int32(matIDs.count))]
        if nT > 0 { defs += [def("Texture", nT), def("Video", nT)] }
        let total = 1 + 1 + nGeo + 1 + nGeo + Int32(matIDs.count) + 2 * nT
        let stamp = Node("CreationTimeStamp", [], [Node("Version", [.i32(1000)]), Node("Year", [.i32(2026)]), Node("Month", [.i32(1)]), Node("Day", [.i32(1)]),
                                                   Node("Hour", [.i32(0)]), Node("Minute", [.i32(0)]), Node("Second", [.i32(0)]), Node("Millisecond", [.i32(0)])])
        let fileID: [UInt8] = [0x28, 0xb3, 0x2a, 0xeb, 0xb6, 0x24, 0xcc, 0xc2, 0xbf, 0xc8, 0xb0, 0x2a, 0xa9, 0x2b, 0xfc, 0xf1]
        func axis(_ n: String, _ v: Int32) -> Node { pr(n, "int", "Integer", "", [.i32(v)]) }
        let tops = [
            Node("FBXHeaderExtension", [], [Node("FBXHeaderVersion", [.i32(1003)]), Node("FBXVersion", [.i32(7400)]), Node("EncryptionType", [.i32(0)]), stamp,
                                            Node("Creator", [.str("Moellon")])]),
            Node("FileId", [.raw(Data(fileID))]), Node("CreationTime", [.str("1970-01-01 10:00:00:000")]), Node("Creator", [.str("Moellon")]),
            Node("GlobalSettings", [], [Node("Version", [.i32(1000)]), Node("Properties70", [], [
                axis("UpAxis", 1), axis("UpAxisSign", 1), axis("FrontAxis", 2), axis("FrontAxisSign", 1), axis("CoordAxis", 0), axis("CoordAxisSign", 1),
                axis("OriginalUpAxis", 1), axis("OriginalUpAxisSign", 1),
                pr("UnitScaleFactor", "double", "Number", "", [.f64(1)]), pr("OriginalUnitScaleFactor", "double", "Number", "", [.f64(1)]),
            ])]),
            Node("Documents", [], [Node("Count", [.i32(1)]), Node("Document", [.i64(999), .str("Scene"), .str("Scene")], [Node("RootNode", [.i64(0)])])]),
            Node("References"),
            Node("Definitions", [], [Node("Version", [.i32(100)]), Node("Count", [.i32(total)])] + defs),
            Node("Objects", [], objects), Node("Connections", [], links),
            Node("Takes", [], [Node("Current", [.str("")])]),
        ]
        var b = ByteBuffer(capacity: m.triangles.count * 110 + m.textures.reduce(0) { $0 + $1.data.count })
        b.text("Kaydara FBX Binary  \0"); b.u8(0x1A); b.u8(0); b.value(UInt32(7400))
        for t in tops { t.write(&b, last: false) }
        b.array([UInt8](repeating: 0, count: 13))
        b.array([0xfa, 0xbc, 0xab, 0x09, 0xd0, 0xc8, 0xd4, 0x66, 0xb1, 0x76, 0xfb, 0x83, 0x1c, 0xf7, 0x26, 0x7e] as [UInt8])
        b.array([UInt8](repeating: 0, count: 4))
        b.array([UInt8](repeating: 0, count: 16 - b.bytes.count % 16))
        b.value(UInt32(7400)); b.array([UInt8](repeating: 0, count: 120))
        b.array([0xf8, 0x5a, 0x8c, 0x6a, 0xde, 0xf5, 0xd9, 0x7e, 0xec, 0xe9, 0x0c, 0xe3, 0x75, 0x8f, 0x29, 0x0b] as [UInt8])
        return b.data
    }
}
