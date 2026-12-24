import MetalKit
import Observation
import SwiftUI
import MoellonCore

/// Caméra de la visionneuse : tour d'objet, plan vu de dessus, ou visite à hauteur d'yeux.
struct ViewerCamera: Equatable {
    var target = V3(0, 1, 0)
    var distance: Float = 12
    var yaw: Float = 0.7            // autour de la verticale
    var pitch: Float = 0.45         // au-dessus de l'horizon
    var walking = false
    var flat = false                // projection orthographique
    var fovY: Float = 0.95

    private var back: V3 { V3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) }
    var pose: M4 {
        let eye = walking ? target : target + back * distance
        let up = abs(pitch) > 1.5 ? V3(-sin(yaw), 0, -cos(yaw)) : V3(0, 1, 0)
        return .lookAt(eye: eye, target: eye - back, up: up)
    }
    func viewProjection(_ size: CGSize) -> simd_float4x4 {
        let aspect = Float(max(1, size.width) / max(1, size.height))
        if flat {
            let h = 2 * distance * tan(fovY / 2)
            return (M4.orthographic(width: h * aspect, height: h, near: -200, far: distance + 200)).simd * pose.rigidInverse.simd
        }
        // En portrait, l'angle s'entend sur la largeur : le modèle reste entier à l'écran.
        let f = aspect < 1 ? 2 * atan(tan(fovY / 2) / aspect) : fovY
        return M4.perspective(fovY: min(f, 2.2), aspect: aspect, near: max(0.03, walking ? 0.05 : distance * 0.01), far: max(120, distance * 12)).simd * pose.rigidInverse.simd
    }
    static func mix(_ a: ViewerCamera, _ b: ViewerCamera, _ t: Float) -> ViewerCamera {
        var o = b
        var dy = (b.yaw - a.yaw).truncatingRemainder(dividingBy: 2 * .pi)
        if dy > .pi { dy -= 2 * .pi } else if dy < -.pi { dy += 2 * .pi }
        o.target = a.target + (b.target - a.target) * t
        o.distance = a.distance * pow(b.distance / a.distance, t)
        o.yaw = a.yaw + dy * t; o.pitch = a.pitch + (b.pitch - a.pitch) * t
        o.flat = t >= 1 ? b.flat : (a.flat && b.flat)
        return o
    }
}

enum ViewerTool: String, Equatable { case aucun, mesure, note, rognage, nord }

/// État et interactions de la visionneuse 3D.
@Observable
final class ViewerController: NSObject, MTKViewDelegate, UIGestureRecognizerDelegate {
    private(set) var scene: ModelScene?
    var options = RenderOptions() { didSet { if options != oldValue { redraw() } } }
    var tool = ViewerTool.aucun { didSet { pending = nil } }
    /// Premier point d'une mesure en cours.
    var pending: V3?
    /// Change à chaque image dessinée : les étiquettes SwiftUI se replacent.
    private(set) var tick = 0
    private(set) var camera = ViewerCamera()
    private(set) var viewSize = CGSize(width: 1, height: 1)

    @ObservationIgnored var onPoint: ((ViewerTool, V3) -> Void)?
    @ObservationIgnored private var renderer: ModelRenderer?
    @ObservationIgnored private weak var view: MTKView?
    @ObservationIgnored private var animation: (from: ViewerCamera, to: ViewerCamera, start: CFTimeInterval, duration: CFTimeInterval)?
    @ObservationIgnored private var pinchStart: Float = 1
    @ObservationIgnored private var spin = false

    func show(_ s: ModelScene) {
        scene = s
        camera = home
        if renderer == nil { renderer = try? ModelRenderer() }
        redraw()
    }

    // MARK: Points de vue

    var focus: Bounds { options.clip.map { Bounds(min: simd_max($0.min, scene?.bounds.min ?? $0.min), max: simd_min($0.max, scene?.bounds.max ?? $0.max)) } ?? scene?.bounds ?? Bounds(min: V3(-3, 0, -3), max: V3(3, 3, 3)) }
    var home: ViewerCamera {
        var c = ViewerCamera(); let b = focus, s = b.size
        c.target = V3(b.center.x, b.min.y + s.y * 0.35, b.center.z)
        c.distance = max(1.2, length(s) * 0.5 / sin(c.fovY / 2) * 0.72)
        c.yaw = -0.72; c.pitch = 0.42
        return c
    }
    enum Preset: CaseIterable { case ensemble, dessus, avant, arriere, gauche, droite }
    func go(_ p: Preset) {
        var c = home
        switch p {
        case .ensemble: break
        case .dessus: c.pitch = .pi / 2; c.yaw = 0; c.flat = true; c.distance = max(focus.size.z, focus.size.x) * 0.62 / tan(c.fovY / 2)
        case .avant: c.yaw = 0; c.pitch = 0.08
        case .arriere: c.yaw = .pi; c.pitch = 0.08
        case .gauche: c.yaw = -.pi / 2; c.pitch = 0.08
        case .droite: c.yaw = .pi / 2; c.pitch = 0.08
        }
        fly(to: c)
    }
    func fly(to c: ViewerCamera, duration: CFTimeInterval = 0.7) {
        if UIAccessibility.isReduceMotionEnabled { camera = c; animation = nil; redraw(); return }
        animation = (camera, c, CACurrentMediaTime(), duration)
        view?.isPaused = false
    }
    /// Entre dans le modèle, debout au point touché ou au milieu du plus grand sol.
    func walk(at p: V3? = nil) {
        guard let s = scene else { return }
        var c = camera
        c.walking = true; c.flat = false; c.fovY = 1.15; c.pitch = camera.walking ? camera.pitch : 0; c.distance = 1
        let floor = p ?? bestFloor(s)
        c.target = floor + V3(0, 1.6, 0)
        if p == nil { (c.target, c.yaw) = bestView(s, c.target); c.pitch = 0.12 }
        fly(to: c, duration: 0.9)
    }
    /// Regarde vers le plus grand dégagement, en reculant près du mur opposé.
    private func bestView(_ s: ModelScene, _ eye: V3) -> (V3, Float) {
        func libre(_ d: V3) -> Float { s.bvh.raycast(origin: eye, direction: d, maxDistance: 12)?.distance ?? 6 }
        func dir(_ yaw: Float) -> V3 { V3(-sin(yaw), 0, -cos(yaw)) }
        let n = 32, l = (0..<n).map { libre(dir(Float($0) / Float(n) * 2 * .pi)) }
        // Le champ entier compte, pas seulement l'axe ; reculer agrandit la vue.
        func note(_ k: Int) -> Float { (-3...3).reduce(Float(0)) { $0 + min(l[(k + $1 + n) % n], 8) } / 7 + 0.8 * min(l[(k + n / 2) % n], 4) }
        let k = (0..<n).max { note($0) < note($1) } ?? 0, yaw = Float(k) / Float(n) * 2 * .pi
        let recul = max(0, min(4, l[(k + n / 2) % n] - 0.7))
        return (eye - dir(yaw) * recul, yaw)
    }
    func leaveWalk() { fly(to: home) }
    private func bestFloor(_ s: ModelScene) -> V3 {
        let m = s.model
        var best = V3(s.bounds.center.x, s.bounds.min.y, s.bounds.center.z), score: Float = -1
        for i in stride(from: 0, to: m.triangles.count, by: 7) where !m.category.isEmpty && (m.category[i] == Nature.sol.rawValue || m.category[i] == Nature.terrain.rawValue) {
            let t = m.triangles[i], p = (m.positions[Int(t.x)] + m.positions[Int(t.y)] + m.positions[Int(t.z)]) / 3
            // Il faut 2 m libres au-dessus et de l'espace autour.
            guard s.bvh.raycast(origin: p + V3(0, 0.05, 0), direction: V3(0, 1, 0), maxDistance: 1.9) == nil else { continue }
            var free: Float = m.category[i] == Nature.sol.rawValue ? 2 : 0
            for k in 0..<6 { let a = Float(k) * .pi / 3; free += min(3, s.bvh.raycast(origin: p + V3(0, 1.5, 0), direction: V3(cos(a), 0, sin(a)), maxDistance: 3)?.distance ?? 3) }
            if free > score { score = free; best = p }
            if score >= 20 { break }
        }
        return best
    }
    func startSpin() { spin = true; view?.isPaused = false }
    func stopSpin() { spin = false }

    // MARK: Interrogation

    func ray(_ p: CGPoint) -> (V3, V3) {
        let vp = camera.viewProjection(viewSize).inverse
        let x = Float(p.x / viewSize.width) * 2 - 1, y = 1 - Float(p.y / viewSize.height) * 2
        func un(_ z: Float) -> V3 { let q = vp * SIMD4(x, y, z, 1); return V3(q.x, q.y, q.z) / q.w }
        let a = un(0), b = un(1)
        return (a, normalize(b - a))
    }
    func pick(_ p: CGPoint) -> V3? {
        guard let s = scene else { return nil }
        let (o, d) = ray(p)
        var origin = o
        // Saute les surfaces masquées par le rognage ou la coupe.
        for _ in 0..<64 {
            guard let h = s.bvh.raycast(origin: origin, direction: d) else { return nil }
            if options.clip?.contains(h.point) ?? true { return h.point }
            origin = h.point + d * 0.002
        }
        return nil
    }
    /// Position à l'écran d'un point du modèle ; `nil` s'il est derrière la caméra.
    func screen(_ p: V3, _ size: CGSize) -> CGPoint? {
        let q = camera.viewProjection(size) * SIMD4(p, 1)
        guard q.w > 0.01 else { return nil }
        return CGPoint(x: CGFloat(q.x / q.w * 0.5 + 0.5) * size.width, y: CGFloat(0.5 - q.y / q.w * 0.5) * size.height)
    }
    func hidden(_ p: V3) -> Bool {
        guard let s = scene, !camera.flat else { return false }
        let e = camera.pose.t, d = p - e, l = length(d)
        guard l > 0.05, options.clip == nil else { return false }
        return s.bvh.raycast(origin: e, direction: d / l, maxDistance: l - 0.06, any: true) != nil
    }

    // MARK: Dessin

    func attach(_ v: MTKView) {
        view = v
        v.device = GPU.device
        v.colorPixelFormat = ModelRenderer.colorFormat
        v.depthStencilPixelFormat = ModelRenderer.depthFormat
        v.sampleCount = 4
        v.preferredFramesPerSecond = 120
        v.isPaused = true
        v.enableSetNeedsDisplay = true
        v.delegate = self
        let one = UIPanGestureRecognizer(target: self, action: #selector(rotate)); one.maximumNumberOfTouches = 1
        let two = UIPanGestureRecognizer(target: self, action: #selector(pan)); two.minimumNumberOfTouches = 2; two.maximumNumberOfTouches = 2
        let scroll = UIPanGestureRecognizer(target: self, action: #selector(scrollZoom)); scroll.allowedScrollTypesMask = .all; scroll.allowedTouchTypes = []
        let pinch = UIPinchGestureRecognizer(target: self, action: #selector(zoom))
        let double = UITapGestureRecognizer(target: self, action: #selector(doubleTap)); double.numberOfTapsRequired = 2
        let tap = UITapGestureRecognizer(target: self, action: #selector(tapped)); tap.require(toFail: double)
        for g in [one, two, scroll, pinch, double, tap] { g.delegate = self; v.addGestureRecognizer(g) }
    }
    func redraw() { view?.setNeedsDisplay() }
    func mtkView(_ v: MTKView, drawableSizeWillChange s: CGSize) { redraw() }

    func draw(in v: MTKView) {
        if let a = animation {
            let t = Float(min(1, (CACurrentMediaTime() - a.start) / a.duration)), e = t * t * (3 - 2 * t)
            camera = .mix(a.from, a.to, e)
            if t >= 1 { camera = a.to; animation = nil }
        } else if spin { camera.yaw += 0.0025 }
        if animation == nil && !spin { v.isPaused = true }
        if viewSize != v.bounds.size, v.bounds.width > 0 {
            viewSize = v.bounds.size
            // Pendant la mise en page, SwiftUI ignore le changement : on le répète juste après.
            DispatchQueue.main.async { self.tick &+= 1 }
        }
        tick &+= 1
        guard let r = renderer, let p = v.currentRenderPassDescriptor, let d = v.currentDrawable, let cb = r.queue.makeCommandBuffer() else { return }
        let b = options.background
        p.colorAttachments[0].clearColor = MTLClearColor(red: Double(b.x), green: Double(b.y), blue: Double(b.z), alpha: 1)
        guard let e = cb.makeRenderCommandEncoder(descriptor: p) else { return }
        if let s = scene { r.encode(s, options, vp: camera.viewProjection(v.bounds.size), eye: camera.pose.t, into: e) }
        e.endEncoding(); cb.present(d); cb.commit()
    }

    // MARK: Gestes

    func gestureRecognizer(_ g: UIGestureRecognizer, shouldRecognizeSimultaneouslyWith o: UIGestureRecognizer) -> Bool {
        (g is UIPinchGestureRecognizer && (o as? UIPanGestureRecognizer)?.minimumNumberOfTouches == 2) || (o is UIPinchGestureRecognizer && (g as? UIPanGestureRecognizer)?.minimumNumberOfTouches == 2)
    }
    private func interrupt() { animation = nil; spin = false }
    @objc private func rotate(_ g: UIPanGestureRecognizer) {
        interrupt()
        let t = g.translation(in: g.view); g.setTranslation(.zero, in: g.view)
        let k: Float = camera.walking ? 0.0032 : -0.0062
        camera.yaw += Float(t.x) * k
        if camera.flat { if abs(t.y) > 2 { camera.flat = false; camera.pitch = 1.45 } }
        else { camera.pitch = max(camera.walking ? -1.3 : -0.35, min(camera.walking ? 1.3 : 1.55, camera.pitch - Float(t.y) * k)) }
        redraw()
    }
    @objc private func pan(_ g: UIPanGestureRecognizer) {
        interrupt()
        let t = g.translation(in: g.view); g.setTranslation(.zero, in: g.view)
        let p = camera.pose
        if camera.walking {
            // Deux doigts : avancer, reculer, pas de côté.
            let f = normalize(V3(-p.z.x, 0, -p.z.z))
            camera.target += (f * Float(t.y) - p.x * Float(t.x)) * 0.008
        } else {
            let s = 2 * camera.distance * tan(camera.fovY / 2) / Float(max(1, viewSize.height))
            camera.target += (p.y * Float(t.y) - p.x * Float(t.x)) * s
        }
        redraw()
    }
    @objc private func zoom(_ g: UIPinchGestureRecognizer) {
        interrupt()
        if camera.walking { camera.fovY = max(0.5, min(1.6, camera.fovY / Float(g.scale))) }
        else { camera.distance = max(0.25, min(400, camera.distance / Float(g.scale))) }
        g.scale = 1
        redraw()
    }
    @objc private func scrollZoom(_ g: UIPanGestureRecognizer) {
        interrupt()
        let t = g.translation(in: g.view); g.setTranslation(.zero, in: g.view)
        camera.distance = max(0.25, min(400, camera.distance * exp(Float(-t.y) * 0.004)))
        redraw()
    }
    @objc private func doubleTap(_ g: UITapGestureRecognizer) {
        guard let p = pick(g.location(in: g.view)) else { return }
        if camera.walking { walk(at: floorBelow(p)); return }
        var c = camera; c.target = p; c.distance = max(0.8, camera.distance * 0.5)
        fly(to: c, duration: 0.45)
    }
    /// Sol sous un point visé, pour s'y déplacer.
    private func floorBelow(_ p: V3) -> V3 {
        guard let s = scene else { return p }
        let back = normalize(camera.pose.t - p) * 0.35
        return s.bvh.raycast(origin: p + back + V3(0, 0.1, 0), direction: V3(0, -1, 0), maxDistance: 4)?.point ?? p
    }
    @objc private func tapped(_ g: UITapGestureRecognizer) {
        guard tool == .mesure || tool == .note, let p = pick(g.location(in: g.view)) else { return }
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
        place(p)
    }
    func place(_ p: V3) {
        onPoint?(tool, p)
        redraw()
    }
}

struct MetalView: UIViewRepresentable {
    let controller: ViewerController
    func makeUIView(context: Context) -> MTKView {
        let v = MTKView()
        v.isAccessibilityElement = true
        v.accessibilityLabel = String(localized: "Modèle 3D")
        v.accessibilityHint = String(localized: "Un doigt pour tourner, deux doigts pour déplacer, pincer pour zoomer.")
        v.accessibilityIdentifier = "modele3D"
        controller.attach(v)
        return v
    }
    func updateUIView(_ v: MTKView, context: Context) { v.setNeedsDisplay() }
}
