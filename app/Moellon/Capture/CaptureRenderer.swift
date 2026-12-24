import ARKit
import MetalKit
import SwiftUI
import MoellonCore

/// Affiche la caméra et, par-dessus, ce qui reste à scanner.
final class CaptureRenderer: NSObject, MTKViewDelegate {
    private struct Uniforms { var vp = matrix_identity_float4x4, model = matrix_identity_float4x4; var screen = SIMD4<Float>(0, 0, 0, 0), look = SIMD4<Float>(0, 0, 0, 0) }
    private let engine: CaptureEngine
    private let device: MTLDevice, queue: MTLCommandQueue
    private let background: MTLRenderPipelineState, mesh: MTLRenderPipelineState
    private let always: MTLDepthStencilState, less: MTLDepthStencilState
    private var cache: CVMetalTextureCache?
    /// 0 : caméra seule, 1 : zones à scanner hachurées.
    var hatch: Float = 1
    var wire: Float = 1
    var demo: DemoFeed?

    init?(engine: CaptureEngine) {
        guard let d = GPU.device, let q = d.makeCommandQueue(), let lib = GPU.library else { return nil }
        self.engine = engine; device = d; queue = q
        func pipe(_ v: String, _ f: String) -> MTLRenderPipelineState? {
            let p = MTLRenderPipelineDescriptor()
            p.vertexFunction = lib.makeFunction(name: v); p.fragmentFunction = lib.makeFunction(name: f)
            p.colorAttachments[0].pixelFormat = .bgra8Unorm; p.depthAttachmentPixelFormat = .depth32Float
            return try? d.makeRenderPipelineState(descriptor: p)
        }
        guard let b = pipe("fond_v", "fond_f"), let m = pipe("maillage_v", "maillage_f") else { return nil }
        background = b; mesh = m
        let ds = MTLDepthStencilDescriptor(); ds.depthCompareFunction = .always; ds.isDepthWriteEnabled = false
        always = d.makeDepthStencilState(descriptor: ds)!
        ds.depthCompareFunction = .less; ds.isDepthWriteEnabled = true
        less = d.makeDepthStencilState(descriptor: ds)!
        super.init()
        CVMetalTextureCacheCreate(nil, nil, d, nil, &cache)
    }

    func mtkView(_ v: MTKView, drawableSizeWillChange s: CGSize) {}

    func draw(in v: MTKView) {
        let size = v.bounds.size
        guard size.width > 0, let cb = queue.makeCommandBuffer() else { return }
        var u = Uniforms()
        u.screen = SIMD4(Float(v.drawableSize.width), Float(v.drawableSize.height), 0, 0)
        u.look = SIMD4(hatch, wire, 0, 0)
        var luma: MTLTexture?, chroma: MTLTexture?, keep: [CVMetalTexture] = []
        var toImage = CGAffineTransform.identity
        if let d = demo {
            // Scan d'exemple : l'image de la « caméra » est le modèle lui-même, vu depuis le parcours.
            guard let (t, vp) = d.render(into: cb, size: v.drawableSize) else { return }
            luma = t; chroma = t; u.vp = vp; u.screen.w = 1
        } else {
            guard let f = engine.session.currentFrame else { return }
            let o = v.window?.windowScene?.interfaceOrientation ?? .landscapeRight
            u.vp = f.camera.projectionMatrix(for: o, viewportSize: size, zNear: 0.05, zFar: 60) * f.camera.viewMatrix(for: o)
            toImage = f.displayTransform(for: o, viewportSize: size).inverted()
            func plane(_ i: Int, _ fmt: MTLPixelFormat) -> MTLTexture? {
                var t: CVMetalTexture?
                CVMetalTextureCacheCreateTextureFromImage(nil, cache!, f.capturedImage, nil, fmt, CVPixelBufferGetWidthOfPlane(f.capturedImage, i), CVPixelBufferGetHeightOfPlane(f.capturedImage, i), i, &t)
                if let t { keep.append(t) }
                return t.flatMap(CVMetalTextureGetTexture)
            }
            luma = plane(0, .r8Unorm); chroma = plane(1, .rg8Unorm)
        }
        guard let luma, let chroma, let p = v.currentRenderPassDescriptor, let drawable = v.currentDrawable, let e = cb.makeRenderCommandEncoder(descriptor: p) else { return }

        let corners = [CGPoint(x: 0, y: 1), CGPoint(x: 1, y: 1), CGPoint(x: 0, y: 0), CGPoint(x: 1, y: 0)].map { c -> SIMD4<Float> in
            let t = c.applying(toImage)
            return SIMD4(Float(c.x) * 2 - 1, 1 - Float(c.y) * 2, Float(t.x), Float(t.y))
        }
        e.setFragmentTexture(luma, index: 0); e.setFragmentTexture(chroma, index: 1)
        e.setRenderPipelineState(background); e.setDepthStencilState(always)
        e.setVertexBytes(corners, length: 64, index: 0)
        e.setFragmentBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)

        e.setRenderPipelineState(mesh); e.setDepthStencilState(less)
        var m = simd_float3x3(SIMD3(Float(toImage.a), Float(toImage.b), 0), SIMD3(Float(toImage.c), Float(toImage.d), 0), SIMD3(Float(toImage.tx), Float(toImage.ty), 1))
        e.setFragmentBytes(&m, length: MemoryLayout<simd_float3x3>.stride, index: 4)
        for c in engine.chunks {
            guard let cov = c.coverage else { continue }
            u.model = c.transform
            e.setVertexBuffer(c.vertices, offset: c.vertexOffset, index: 0)
            e.setVertexBuffer(c.indices, offset: 0, index: 1)
            e.setVertexBuffer(cov, offset: 0, index: 2)
            e.setVertexBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 3)
            e.setFragmentBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 3)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: c.indexCount)
        }
        e.endEncoding()
        // Les textures de la caméra restent en vie jusqu'à la fin du rendu.
        let chunks = engine.chunks
        cb.addCompletedHandler { _ in _ = keep; _ = chunks }
        cb.present(drawable); cb.commit()
    }
}

struct CameraView: UIViewRepresentable {
    let engine: CaptureEngine
    var hatch: Bool
    var demo: DemoFeed?
    func makeCoordinator() -> CaptureRenderer? { CaptureRenderer(engine: engine) }
    func makeUIView(context: Context) -> MTKView {
        let v = MTKView()
        v.device = GPU.device
        v.colorPixelFormat = .bgra8Unorm; v.depthStencilPixelFormat = .depth32Float
        v.preferredFramesPerSecond = 60
        v.clearColor = MTLClearColor(red: 0.075, green: 0.098, blue: 0.114, alpha: 1)
        v.delegate = context.coordinator
        v.isAccessibilityElement = true
        v.accessibilityLabel = String(localized: "Image de la caméra. Les zones hachurées restent à scanner.")
        return v
    }
    func updateUIView(_ v: MTKView, context: Context) {
        context.coordinator?.hatch = hatch ? 1 : 0
        context.coordinator?.wire = hatch ? 1 : 0
        context.coordinator?.demo = demo
    }
}

/// Rejoue le scan d'exemple : sert de démonstration sur les iPad sans LiDAR.
final class DemoFeed {
    let scene: ModelScene
    let source: DiskSource
    let path: CameraPath
    private let renderer: ModelRenderer
    private var target: ModelRenderer.Target?
    private var size = CGSize.zero
    private let positions: MTLBuffer
    /// Avancement dans le parcours, 0…1.
    var progress: Float = 0
    var pose: M4 { path.pose(at: progress) }

    init(project: Project) throws {
        scene = try ModelScene.load(project.folder.model)
        source = project.source()
        // On saute la traversée de la porte fermée.
        path = CameraPath(poses: source.frames.map(\.pose))
        renderer = try ModelRenderer()
        let p = scene.model.positions.flatMap { [$0.x, $0.y, $0.z] }
        guard let b = renderer.device.makeBuffer(bytes: p, length: p.count * 4) else { throw ModelScene.Erreur.memoire }
        positions = b
    }
    func chunk() -> MeshChunk {
        MeshChunk(transform: matrix_identity_float4x4, vertices: positions, vertexOffset: 0, vertexCount: scene.model.positions.count,
                  indices: scene.indices, indexCount: scene.model.triangles.count * 3, retained: scene)
    }
    func render(into cb: MTLCommandBuffer, size s: CGSize) -> (MTLTexture, simd_float4x4)? {
        let w = Int(s.width), h = Int(s.height)
        guard w > 0, h > 0 else { return nil }
        if target == nil || size != s { target = try? .init(device: renderer.device, width: w, height: h, samples: renderer.samples); size = s }
        guard let t = target, let e = cb.makeRenderCommandEncoder(descriptor: t.descriptor(background: SIMD3(0.62, 0.76, 0.90))) else { return nil }
        let p = pose, a = Float(s.width / s.height)
        let vp = M4.perspective(fovY: a > 1 ? 0.98 : 1.25, aspect: a, near: 0.05, far: 200).simd * p.rigidInverse.simd
        var o = RenderOptions(); o.grid = false
        renderer.encode(scene, o, vp: vp, eye: p.t, into: e)
        e.endEncoding()
        return (t.resolve, vp)
    }
}
