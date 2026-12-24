import Foundation

extension ScanModel {
    /// Déplacement rigide de tout le modèle.
    public func transformed(by m: M4) -> ScanModel {
        var o = self
        for i in o.positions.indices { o.positions[i] = m.point(o.positions[i]) }
        for i in o.normals.indices { o.normals[i] = m.direction(o.normals[i]) }
        return o
    }
}
extension RoomPlanData {
    public func transformed(by m: M4) -> RoomPlanData {
        func q(_ p: V2, _ y: Float) -> V2 { let r = m.point(V3(p.x, y, p.y)); return V2(r.x, r.z) }
        var o = self
        o.walls = walls.map { Wall(a: q($0.a, $0.base), b: q($0.b, $0.base), base: $0.base + m.t.y, height: $0.height) }
        o.openings = openings.map { Opening(kind: $0.kind, a: q($0.a, 0), b: q($0.b, 0), sill: $0.sill, height: $0.height) }
        let turn = atan2(-m.x.z, m.x.x)
        o.items = items.map { Item(name: $0.name, center: m.point($0.center), size: $0.size, yaw: $0.yaw + turn) }
        o.floorY = floorY + m.t.y
        return o
    }
}
extension Annotation {
    public func transformed(by m: M4) -> Annotation { var o = self; o.points = points.map { m.point($0) }; return o }
}
extension Semantics {
    /// Repère de travail : sol à 0, murs parallèles aux axes, origine au centre du bâti.
    /// Le nord est conservé à part, voir `ScanInfo.northAzimuth`.
    public static func workingFrame(_ m: ScanModel) -> M4 {
        let built: Set<UInt8> = [Category.mur.rawValue, Category.sol.rawValue, Category.toiture.rawValue]
        let hasWalls = m.areaByCategory()[.mur, default: 0] > 3
        let turn = M4.rotationY(hasWalls ? mainAngle(m) : 0)
        var b = Bounds.empty, ground = [(Float, Float)]()
        for i in m.triangles.indices {
            let c = m.mesh1c(i)
            if !hasWalls || built.contains(m.category[i]) { b = Bounds([b.min, b.max, turn.point(c)].filter { abs($0.x) < 1e30 }) }
            if m.category[i] == Category.sol.rawValue || m.category[i] == Category.terrain.rawValue { ground.append((c.y, m.mesh1(i).1)) }
        }
        var y = levels(m).first?.y
        if y == nil, !ground.isEmpty {
            ground.sort { $0.0 < $1.0 }
            let half = ground.reduce(Float(0)) { $0 + $1.1 } / 2; var s: Float = 0
            for (h, a) in ground { s += a; if s >= half { y = h; break } }
        }
        let c = b.center
        return M4.translation(V3(-c.x, -(y ?? m.bounds.min.y), -c.z)) * turn
    }
    /// Nouvel azimut de l'axe -Z après un changement de repère.
    public static func azimuth(_ a: Float?, after m: M4) -> Float? {
        guard let a = a else { return nil }
        // L'ancienne direction devenue -Z.
        let d = m.rigidInverse.direction(V3(0, 0, -1))
        let v = a + atan2(d.x, -d.z) * 180 / .pi
        return (v.truncatingRemainder(dividingBy: 360) + 360).truncatingRemainder(dividingBy: 360)
    }
}
