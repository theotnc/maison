import Foundation

/// Similitude (échelle, rotation, translation) : recale un modèle photogrammétrique, sans échelle
/// propre, sur les positions métriques d'ARKit.
public struct Similarity: Sendable {
    public var scale: Float
    public var rotation: M4
    public var translation: V3
    public func apply(_ p: V3) -> V3 { rotation.direction(p) * scale + translation }

    /// Moindres carrés (méthode de Horn), en écartant progressivement les points aberrants.
    public static func fit(from a: [V3], to b: [V3]) -> Similarity? {
        guard a.count == b.count, a.count >= 3 else { return nil }
        // Départ robuste : meilleur accord parmi des triplets tirés au hasard.
        var rng: UInt64 = 0x2545F4914F6CDD1D
        func rnd(_ n: Int) -> Int { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return Int(rng % UInt64(n)) }
        let spread = length(Bounds(b).size)
        guard spread > 1e-3 else { return nil }
        let tol = max(0.05, spread * 0.02)
        var best: (Int, Similarity)?
        for _ in 0..<300 {
            let i = rnd(a.count), j = rnd(a.count), k = rnd(a.count)
            guard i != j, j != k, i != k, length(cross(a[j] - a[i], a[k] - a[i])) > 1e-6,
                  let s = solve([a[i], a[j], a[k]], [b[i], b[j], b[k]]) else { continue }
            let n = a.indices.filter { length(s.apply(a[$0]) - b[$0]) < tol }.count
            if n > (best?.0 ?? 0) { best = (n, s) }
        }
        guard var s = best?.1 else { return solve(a, b) }
        for _ in 0..<6 {
            let e = a.indices.map { length(s.apply(a[$0]) - b[$0]) }
            let lim = max(tol, 2.5 * e.sorted()[e.count / 2])
            let keep = e.indices.filter { e[$0] <= lim }
            guard keep.count >= 3, let n = solve(keep.map { a[$0] }, keep.map { b[$0] }) else { break }
            s = n
        }
        return s
    }

    private static func solve(_ a: [V3], _ b: [V3]) -> Similarity? {
        let n = Float(a.count)
        let ca = a.reduce(V3(0, 0, 0), +) / n, cb = b.reduce(V3(0, 0, 0), +) / n
        var S = [[Double]](repeating: [0, 0, 0], count: 3), va = 0.0, vb = 0.0
        for (p, q) in zip(a, b) {
            let x = p - ca, y = q - cb
            for i in 0..<3 { for j in 0..<3 { S[i][j] += Double(x[i]) * Double(y[j]) } }
            va += Double(dot(x, x)); vb += Double(dot(y, y))
        }
        guard va > 1e-12, vb > 1e-12 else { return nil }
        var N = [[S[0][0] + S[1][1] + S[2][2], S[1][2] - S[2][1], S[2][0] - S[0][2], S[0][1] - S[1][0]],
                 [S[1][2] - S[2][1], S[0][0] - S[1][1] - S[2][2], S[0][1] + S[1][0], S[2][0] + S[0][2]],
                 [S[2][0] - S[0][2], S[0][1] + S[1][0], S[1][1] - S[0][0] - S[2][2], S[1][2] + S[2][1]],
                 [S[0][1] - S[1][0], S[2][0] + S[0][2], S[1][2] + S[2][1], S[2][2] - S[0][0] - S[1][1]]]
        // Valeurs propres par rotations de Jacobi.
        var V = (0..<4).map { i in (0..<4).map { $0 == i ? 1.0 : 0.0 } }
        for _ in 0..<60 {
            var p = 0, q = 1, m = 0.0
            for i in 0..<4 { for j in (i + 1)..<4 where abs(N[i][j]) > m { m = abs(N[i][j]); p = i; q = j } }
            if m < 1e-14 * (va + vb) { break }
            let th = (N[q][q] - N[p][p]) / (2 * N[p][q])
            let t = (th >= 0 ? 1.0 : -1.0) / (abs(th) + (th * th + 1).squareRoot()), c = 1 / (t * t + 1).squareRoot(), s = t * c
            for k in 0..<4 { let x = N[k][p], y = N[k][q]; N[k][p] = c * x - s * y; N[k][q] = s * x + c * y }
            for k in 0..<4 { let x = N[p][k], y = N[q][k]; N[p][k] = c * x - s * y; N[q][k] = s * x + c * y }
            for k in 0..<4 { let x = V[k][p], y = V[k][q]; V[k][p] = c * x - s * y; V[k][q] = s * x + c * y }
        }
        let e = (0..<4).max { N[$0][$0] < N[$1][$1] }!
        let r = Quat(V4(Float(V[1][e]), Float(V[2][e]), Float(V[3][e]), Float(V[0][e]))).matrix()
        let s = Float((vb / va).squareRoot())
        return Similarity(scale: s, rotation: r, translation: cb - r.direction(ca) * s)
    }
}
