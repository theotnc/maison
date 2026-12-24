import Foundation

/// Pièce relevée avec RoomPlan : murs, ouvertures et mobilier, en mètres dans le repère du scan.
public struct RoomPlanData: Codable, Sendable, Equatable {
    public struct Wall: Codable, Sendable, Equatable {
        public var a: V2, b: V2           // extrémités (x, z)
        public var base: Float, height: Float
        public init(a: V2, b: V2, base: Float, height: Float) { self.a = a; self.b = b; self.base = base; self.height = height }
    }
    public struct Opening: Codable, Sendable, Equatable {
        public enum Kind: String, Codable, Sendable { case porte, fenetre, ouverture }
        public var kind: Kind
        public var a: V2, b: V2
        public var sill: Float, height: Float    // allège (au-dessus du sol) et hauteur
        public init(kind: Kind, a: V2, b: V2, sill: Float, height: Float) { self.kind = kind; self.a = a; self.b = b; self.sill = sill; self.height = height }
    }
    public struct Item: Codable, Sendable, Equatable {
        public var name: String
        public var center: V3, size: V3
        public var yaw: Float
        public init(name: String, center: V3, size: V3, yaw: Float) { self.name = name; self.center = center; self.size = size; self.yaw = yaw }
    }
    public var walls: [Wall] = [], openings: [Opening] = [], items: [Item] = []
    public var floorY: Float = 0
    public init() {}

    /// Surface du polygone fermé par les murs, si l'on parvient à les enchaîner.
    public var area: Float? {
        guard walls.count >= 3 else { return nil }
        var left = walls, poly = [left[0].a, left[0].b]; left.removeFirst()
        while !left.isEmpty {
            let e = poly.last!
            var best = (-1, false, Float(0.6))
            for (i, w) in left.enumerated() {
                let da = length(w.a - e), db = length(w.b - e)
                if da < best.2 { best = (i, false, da) }
                if db < best.2 { best = (i, true, db) }
            }
            if best.0 < 0 { break }
            let w = left.remove(at: best.0)
            poly.append(best.1 ? w.a : w.b)
        }
        guard length(poly.first! - poly.last!) < 0.6 else { return nil }
        var s: Float = 0
        for i in poly.indices { let p = poly[i], q = poly[(i + 1) % poly.count]; s += p.x * q.y - q.x * p.y }
        return abs(s) / 2
    }
}

public struct FloorPlan: Sendable {
    /// Lignes de coupe du maillage (x, z).
    public var section: [[V2]] = []
    public var rooms: [RoomPlanData] = []
    public var title = ""
    public init() {}
    public var bounds: (V2, V2) {
        var lo = V2(repeating: .greatestFiniteMagnitude), hi = -lo
        func add(_ p: V2) { lo = pointwiseMin(lo, p); hi = pointwiseMax(hi, p) }
        for l in section { l.forEach(add) }
        for r in rooms { for w in r.walls { add(w.a); add(w.b) } }
        return lo.x > hi.x ? (V2(0, 0), V2(1, 1)) : (lo, hi)
    }
    public var isEmpty: Bool { section.isEmpty && rooms.allSatisfy { $0.walls.isEmpty } }
}

public enum PlanBuilder {
    /// Un plan par niveau, ou une coupe à 1,10 m du sol si le scan n'a pas d'intérieur.
    public static func plans(_ m: ScanModel, rooms: [RoomPlanData], title: String, levels: [Level]) -> [(name: String, plan: FloorPlan, level: Level?)] {
        var out = [(name: String, plan: FloorPlan, level: Level?)]()
        for (i, l) in levels.enumerated() {
            var p = FloorPlan()
            p.title = "\(title) — niveau \(i)"
            p.section = section(m, y: l.y + 1.1, around: l)
            p.rooms = rooms.filter { abs($0.floorY - l.y) < 1.2 }
            if !p.isEmpty { out.append(("niveau_\(i)", p, l)) }
        }
        if out.isEmpty {
            var p = FloorPlan()
            p.title = title; p.rooms = rooms
            p.section = section(m, y: groundLevel(m) + 1.1)
            if !p.isEmpty { out.append(("coupe_exterieure", p, nil)) }
        }
        return out
    }
    /// Hauteur médiane du sol.
    static func groundLevel(_ m: ScanModel) -> Float {
        var y = [(Float, Float)]()
        for i in m.triangles.indices where m.category[i] == Category.terrain.rawValue || m.category[i] == Category.sol.rawValue { y.append((m.mesh1c(i).y, m.mesh1(i).1)) }
        y.sort { $0.0 < $1.0 }
        let half = y.reduce(Float(0)) { $0 + $1.1 } / 2
        var s: Float = 0
        for (v, a) in y { s += a; if s >= half { return v } }
        return m.bounds.min.y
    }
    /// Coupe horizontale du modèle à la hauteur `y`.
    public static func section(_ m: ScanModel, y: Float, excluding: Set<Category> = [.vegetation, .terrain], minLength: Float = 0.12, tolerance: Float = 0.012) -> [[V2]] {
        var seg = [(V2, V2)]()
        let ex = Set(excluding.map { $0.rawValue })
        for (i, t) in m.triangles.enumerated() {
            if !m.category.isEmpty && ex.contains(m.category[i]) { continue }
            let p = [m.positions[Int(t.x)], m.positions[Int(t.y)], m.positions[Int(t.z)]]
            var pts = [V2]()
            for k in 0..<3 {
                var a = p[k], b = p[(k + 1) % 3]
                if (a.y < y) == (b.y < y) { continue }
                // Ordre canonique : deux triangles voisins calculent exactement le même point.
                if (a.x, a.y, a.z) > (b.x, b.y, b.z) { swap(&a, &b) }
                let q = a + (b - a) * ((y - a.y) / (b.y - a.y))
                pts.append(V2(q.x, q.z))
            }
            if pts.count == 2 && pts[0] != pts[1] { seg.append((pts[0], pts[1])) }
        }
        return chain(seg).filter { l in zip(l, l.dropFirst()).reduce(Float(0)) { $0 + length($1.1 - $1.0) } >= minLength }.map { simplify($0, tolerance) }
    }
    /// Coupe limitée aux abords de l'intérieur d'un niveau (sans haies ni clôtures lointaines).
    public static func section(_ m: ScanModel, y: Float, around l: Level) -> [[V2]] {
        var lo = V2(repeating: .greatestFiniteMagnitude), hi = -lo
        for i in m.triangles.indices where m.category[i] == Category.sol.rawValue {
            let c = m.mesh1c(i)
            if abs(c.y - l.y) < 0.3 { lo = pointwiseMin(lo, V2(c.x, c.z)); hi = pointwiseMax(hi, V2(c.x, c.z)) }
        }
        let all = section(m, y: y)
        guard lo.x < hi.x else { return all }
        lo -= V2(1.2, 1.2); hi += V2(1.2, 1.2)
        return all.filter { p in p.contains { $0.x > lo.x && $0.y > lo.y && $0.x < hi.x && $0.y < hi.y } }
    }
    static func chain(_ seg: [(V2, V2)]) -> [[V2]] {
        struct K: Hashable { let x: UInt32, y: UInt32; init(_ v: V2) { x = v.x.bitPattern; y = v.y.bitPattern } }
        var at = [K: [Int]]()
        for (i, s) in seg.enumerated() { at[K(s.0), default: []].append(i); at[K(s.1), default: []].append(i) }
        var used = [Bool](repeating: false, count: seg.count), out = [[V2]]()
        func grow(_ l: inout [V2]) {
            while let j = at[K(l.last!)]?.first(where: { !used[$0] }) {
                used[j] = true
                l.append(K(seg[j].0) == K(l.last!) ? seg[j].1 : seg[j].0)
            }
        }
        for i in seg.indices where !used[i] {
            used[i] = true
            var l = [seg[i].0, seg[i].1]
            grow(&l); l.reverse(); grow(&l)
            out.append(l)
        }
        return out
    }
    static func simplify(_ p: [V2], _ tol: Float) -> [V2] {
        guard p.count > 2 else { return p }
        // Contour fermé : on coupe au point le plus éloigné pour garder la forme.
        if p.first! == p.last! {
            let k = p.indices.max { length(p[$0] - p[0]) < length(p[$1] - p[0]) }!
            if k > 0 && k < p.count - 1 { return simplify(Array(p[0...k]), tol).dropLast() + simplify(Array(p[k...]), tol) }
        }
        var keep = [Bool](repeating: false, count: p.count)
        keep[0] = true; keep[p.count - 1] = true
        var st = [(0, p.count - 1)]
        while let (a, b) = st.popLast() {
            guard b - a > 1 else { continue }
            let d = p[b] - p[a], l = max(length(d), 1e-9)
            var best = (-1, tol)
            for i in (a + 1)..<b {
                let q = p[i] - p[a], e = l > 1e-6 ? abs(q.x * d.y - q.y * d.x) / l : length(q)
                if e > best.1 { best = (i, e) }
            }
            if best.0 >= 0 { keep[best.0] = true; st.append((a, best.0)); st.append((best.0, b)) }
        }
        return p.indices.filter { keep[$0] }.map { p[$0] }
    }

    // MARK: SVG (unité : millimètre réel, X à droite, Z vers le bas)

    public static func svg(_ plan: FloorPlan, annotations: [Annotation] = []) -> String {
        let (lo0, hi0) = plan.bounds, m: Float = 1.0
        let lo = V2((lo0.x - m).rounded(.down), (lo0.y - m).rounded(.down)), hi = V2((hi0.x + m).rounded(.up), (hi0.y + m).rounded(.up))
        func n(_ v: Float) -> String { String(Int((v * 1000).rounded())) }
        func f2(_ v: Float) -> String { String(format: "%.2f", Double(v)).replacingOccurrences(of: ".", with: ",") }
        var s = "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"\(n(lo.x)) \(n(lo.y)) \(n(hi.x - lo.x)) \(n(hi.y - lo.y))\" font-family=\"Helvetica,Arial,sans-serif\">\n"
        s += "<title>\(esc(plan.title))</title>\n<desc>Unités : millimètres réels. X vers la droite, Z vers le bas (repère du scan).</desc>\n"
        s += "<rect x=\"\(n(lo.x))\" y=\"\(n(lo.y))\" width=\"\(n(hi.x - lo.x))\" height=\"\(n(hi.y - lo.y))\" fill=\"#fff\"/>\n<g id=\"grille_1m\" stroke=\"#e6e1d8\" stroke-width=\"6\">\n"
        for x in Int(lo.x)...Int(hi.x) { s += "<path d=\"M\(x * 1000) \(n(lo.y))V\(n(hi.y))\"/>" }
        for y in Int(lo.y)...Int(hi.y) { s += "<path d=\"M\(n(lo.x)) \(y * 1000)H\(n(hi.x))\"/>" }
        s += "\n</g>\n<g id=\"reperes\" font-size=\"150\" fill=\"#8a8275\">\n"
        for x in Int(lo.x)...Int(hi.x) { s += "<text x=\"\(x * 1000 + 30)\" y=\"\(Int(lo.y * 1000) + 160)\">x \(x)</text>" }
        for y in Int(lo.y)...Int(hi.y) { s += "<text x=\"\(Int(lo.x * 1000) + 30)\" y=\"\(y * 1000 - 30)\">z \(y)</text>" }
        s += "\n</g>\n<g id=\"coupe\" fill=\"none\" stroke=\"#3a3632\" stroke-width=\"22\" stroke-linejoin=\"round\">\n"
        for l in plan.section { s += "<polyline points=\"" + l.map { "\(n($0.x)),\(n($0.y))" }.joined(separator: " ") + "\"/>\n" }
        s += "</g>\n"
        for (i, r) in plan.rooms.enumerated() {
            s += "<g id=\"piece_\(i + 1)\">\n"
            for it in r.items {
                let c = cos(it.yaw), k = sin(it.yaw), h = V2(it.size.x, it.size.z) * 0.5
                let q = [V2(-h.x, -h.y), V2(h.x, -h.y), V2(h.x, h.y), V2(-h.x, h.y)].map { V2(it.center.x + $0.x * c + $0.y * k, it.center.z - $0.x * k + $0.y * c) }
                s += "<polygon points=\"" + q.map { "\(n($0.x)),\(n($0.y))" }.joined(separator: " ") + "\" fill=\"#f1ece3\" stroke=\"#b8ab98\" stroke-width=\"12\"/><text x=\"\(n(it.center.x))\" y=\"\(n(it.center.z))\" font-size=\"110\" text-anchor=\"middle\" fill=\"#8a8275\">\(esc(it.name))</text>\n"
            }
            for w in r.walls { s += "<path d=\"M\(n(w.a.x)) \(n(w.a.y))L\(n(w.b.x)) \(n(w.b.y))\" stroke=\"#23211e\" stroke-width=\"90\" stroke-linecap=\"square\"/>\n" }
            for o in r.openings {
                let col = o.kind == .fenetre ? "#4f9bc8" : o.kind == .porte ? "#b5562b" : "#fff"
                s += "<path d=\"M\(n(o.a.x)) \(n(o.a.y))L\(n(o.b.x)) \(n(o.b.y))\" stroke=\"#fff\" stroke-width=\"96\"/><path d=\"M\(n(o.a.x)) \(n(o.a.y))L\(n(o.b.x)) \(n(o.b.y))\" stroke=\"\(col)\" stroke-width=\"\(o.kind == .ouverture ? 10 : 40)\"/>\n"
            }
            for w in r.walls {
                let c = (w.a + w.b) * 0.5, d = w.b - w.a, l = length(d)
                if l < 0.4 { continue }
                var a = atan2(d.y, d.x) * 180 / .pi
                if a > 90.01 { a -= 180 } else if a <= -90 { a += 180 }
                s += "<text transform=\"translate(\(n(c.x)) \(n(c.y))) rotate(\(String(format: "%.1f", Double(a))))\" y=\"-90\" font-size=\"140\" text-anchor=\"middle\" fill=\"#b5562b\">\(f2(l)) m</text>\n"
            }
            if let a = r.area {
                let c = r.walls.reduce(V2(0, 0)) { $0 + ($1.a + $1.b) * 0.5 } / Float(r.walls.count)
                s += "<text x=\"\(n(c.x))\" y=\"\(n(c.y))\" font-size=\"220\" text-anchor=\"middle\" fill=\"#23211e\">\(f2(a)) m²</text>\n"
            }
            s += "</g>\n"
        }
        if !annotations.isEmpty {
            s += "<g id=\"annotations\" stroke=\"#b5562b\" stroke-width=\"16\">\n"
            for a in annotations {
                if a.points.count == 2 { s += "<path d=\"M\(n(a.points[0].x)) \(n(a.points[0].z))L\(n(a.points[1].x)) \(n(a.points[1].z))\"/>" }
                if let p = a.points.first { s += "<circle cx=\"\(n(p.x))\" cy=\"\(n(p.z))\" r=\"40\" fill=\"#b5562b\"/><text x=\"\(n(p.x + 0.07))\" y=\"\(n(p.z - 0.07))\" font-size=\"130\" stroke=\"none\" fill=\"#b5562b\">\(esc(a.text))</text>\n" }
            }
            s += "</g>\n"
        }
        return s + "</svg>\n"
    }
    static func esc(_ s: String) -> String {
        s.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;").replacingOccurrences(of: ">", with: "&gt;").replacingOccurrences(of: "\"", with: "&quot;")
    }

    // MARK: DXF R12 (mètres ; X = x, Y = -z pour que le nord du plan soit en haut)

    public static func dxf(_ plan: FloorPlan) -> String {
        func f(_ v: Float) -> String { String(format: "%.4f", Double(v)) }
        var s = "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$INSUNITS\n70\n6\n0\nENDSEC\n0\nSECTION\n2\nTABLES\n0\nTABLE\n2\nLAYER\n70\n7\n"
        for (n, c) in [("COUPE", 8), ("MURS", 7), ("PORTES", 30), ("FENETRES", 5), ("OUVERTURES", 9), ("MOBILIER", 33), ("COTES", 1)] { s += "0\nLAYER\n2\n\(n)\n70\n0\n62\n\(c)\n6\nCONTINUOUS\n" }
        s += "0\nENDTAB\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n"
        func poly(_ p: [V2], _ l: String, closed: Bool = false) {
            s += "0\nPOLYLINE\n8\n\(l)\n66\n1\n10\n0.0\n20\n0.0\n30\n0.0\n70\n\(closed ? 1 : 0)\n"
            for v in p { s += "0\nVERTEX\n8\n\(l)\n10\n\(f(v.x))\n20\n\(f(-v.y))\n30\n0.0\n" }
            s += "0\nSEQEND\n8\n\(l)\n"
        }
        for l in plan.section { let c = l.count > 3 && l.first! == l.last!; poly(c ? Array(l.dropLast()) : l, "COUPE", closed: c) }
        for r in plan.rooms {
            for w in r.walls {
                poly([w.a, w.b], "MURS")
                let c = (w.a + w.b) * 0.5
                s += "0\nTEXT\n8\nCOTES\n10\n\(f(c.x))\n20\n\(f(-c.y))\n30\n0.0\n40\n0.12\n1\n\(String(format: "%.2f", Double(length(w.b - w.a))))\n"
            }
            for o in r.openings { poly([o.a, o.b], o.kind == .porte ? "PORTES" : o.kind == .fenetre ? "FENETRES" : "OUVERTURES") }
            for it in r.items {
                let c = cos(it.yaw), k = sin(it.yaw), h = V2(it.size.x, it.size.z) * 0.5
                poly([V2(-h.x, -h.y), V2(h.x, -h.y), V2(h.x, h.y), V2(-h.x, h.y)].map { V2(it.center.x + $0.x * c + $0.y * k, it.center.z - $0.x * k + $0.y * c) }, "MOBILIER", closed: true)
            }
        }
        return s + "0\nENDSEC\n0\nEOF\n"
    }
}

/// Mesure ou note posée par l'utilisateur sur le modèle.
public struct Annotation: Codable, Sendable, Identifiable, Equatable {
    public enum Kind: String, Codable, Sendable { case mesure, note }
    public var id: UUID
    public var kind: Kind
    public var points: [V3]
    public var text: String
    public init(id: UUID = UUID(), kind: Kind, points: [V3], text: String) { self.id = id; self.kind = kind; self.points = points; self.text = text }
    public var distance: Float? { kind == .mesure && points.count == 2 ? length(points[1] - points[0]) : nil }
}
