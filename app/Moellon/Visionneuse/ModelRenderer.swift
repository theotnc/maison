import Metal
import MetalKit
import simd
import MoellonCore

// Les fonctions du moteur et celles de simd portent le même nom : celles-ci lèvent l'ambiguïté dans l'app.
@inline(__always) func length(_ v: V3) -> Float { simd_length(v) }
@inline(__always) func length(_ v: V2) -> Float { simd_length(v) }
@inline(__always) func normalize(_ v: V3) -> V3 { simd_normalize(v) }
@inline(__always) func dot(_ a: V3, _ b: V3) -> Float { simd_dot(a, b) }
@inline(__always) func cross(_ a: V3, _ b: V3) -> V3 { simd_cross(a, b) }

/// `Category` existe aussi dans l'exécution Objective-C.
typealias Nature = MoellonCore.Category

extension M4 {
    var simd: simd_float4x4 { simd_float4x4(c0, c1, c2, c3) }
    init(_ m: simd_float4x4) { self.init(m.columns.0, m.columns.1, m.columns.2, m.columns.3) }
}

enum GPU {
    static let device: MTLDevice? = MTLCreateSystemDefaultDevice()
    static let library: MTLLibrary? = device?.makeDefaultLibrary()
}

struct ViewUniforms {
    var vp: simd_float4x4 = matrix_identity_float4x4
    var eye = SIMD4<Float>(0, 0, 0, 1)
    var clipMin = SIMD4<Float>(0, 0, 0, 0), clipMax = SIMD4<Float>(0, 0, 0, 0)
    var params = SIMD4<Float>(0, 0, 0, 1)
}

/// Modèle chargé en mémoire graphique, prêt à dessiner et à interroger.
final class ModelScene: @unchecked Sendable {
    enum Erreur: Error { case materiel, fichier, memoire }
    let model: ScanModel
    let bounds: Bounds
    let bvh: BVH
    let vertices: MTLBuffer, indices: MTLBuffer, categories: MTLBuffer
    let runs: [(texture: Int, first: Int, count: Int)]
    let textures: [MTLTexture]

    init(_ model: ScanModel, device: MTLDevice) throws {
        self.model = model
        bounds = model.bounds
        guard !model.triangles.isEmpty else { throw Erreur.fichier }
        struct S { var x, y, z, u, v: Float; var n, c: UInt32 }
        func snorm(_ f: Float) -> UInt32 { UInt32(UInt8(bitPattern: Int8(max(-1, min(1, f)) * 127))) }
        let hasUV = !model.uvs.isEmpty, hasN = !model.normals.isEmpty, hasC = !model.colors.isEmpty
        var v = [S](); v.reserveCapacity(model.positions.count)
        for i in model.positions.indices {
            let p = model.positions[i], n = hasN ? model.normals[i] : V3(0, 1, 0), t = hasUV ? model.uvs[i] : V2(0, 0)
            let c = hasC ? model.colors[i] : SIMD3<UInt8>(200, 195, 185)
            v.append(S(x: p.x, y: p.y, z: p.z, u: t.x, v: t.y, n: snorm(n.x) | snorm(n.y) << 8 | snorm(n.z) << 16, c: UInt32(c.x) | UInt32(c.y) << 8 | UInt32(c.z) << 16 | 0xFF000000))
        }
        // Triangles regroupés par texture.
        let pages = max(1, model.textures.count)
        var buckets = [[Int]](repeating: [], count: pages)
        for i in model.triangles.indices { buckets[min(pages - 1, model.page.isEmpty ? 0 : Int(model.page[i]))].append(i) }
        var idx = [UInt32](), cat = [UInt8](), r = [(Int, Int, Int)]()
        idx.reserveCapacity(model.triangles.count * 3); cat.reserveCapacity(model.triangles.count)
        for (p, b) in buckets.enumerated() where !b.isEmpty {
            r.append((p, idx.count, b.count * 3))
            for i in b { let t = model.triangles[i]; idx.append(t.x); idx.append(t.y); idx.append(t.z); cat.append(model.category.isEmpty ? 0 : model.category[i]) }
        }
        runs = r.map { (texture: $0.0, first: $0.1, count: $0.2) }
        guard let bv = device.makeBuffer(bytes: v, length: v.count * MemoryLayout<S>.stride), let bi = device.makeBuffer(bytes: idx, length: idx.count * 4),
              let bc = device.makeBuffer(bytes: cat, length: cat.count) else { throw Erreur.memoire }
        vertices = bv; indices = bi; categories = bc
        let loader = MTKTextureLoader(device: device)
        textures = try model.textures.map {
            try loader.newTexture(data: $0.data, options: [.SRGB: false, .generateMipmaps: true, .textureUsage: MTLTextureUsage.shaderRead.rawValue, .textureStorageMode: MTLStorageMode.private.rawValue])
        }
        bvh = BVH(positions: model.positions, triangles: model.triangles)
    }
    static func load(_ url: URL) throws -> ModelScene {
        guard let d = GPU.device else { throw Erreur.materiel }
        guard let m = ScanModel(encoded: try Data(contentsOf: url, options: .mappedIfSafe)) else { throw Erreur.fichier }
        return try ModelScene(m, device: d)
    }
}

struct RenderOptions: Equatable {
    enum Mode: Int, CaseIterable, Identifiable { case photo, relief, nature; var id: Int { rawValue } }
    var mode: Mode = .photo
    var wire = false
    var grid = true
    var clip: Bounds?
    var background = SIMD3<Float>(0.075, 0.098, 0.114)
}

/// Dessine un `ModelScene`, à l'écran comme dans une vidéo.
final class ModelRenderer {
    let device: MTLDevice
    let queue: MTLCommandQueue
    private let model: MTLRenderPipelineState, grid: MTLRenderPipelineState
    private let depth: MTLDepthStencilState, depthRead: MTLDepthStencilState
    private let white: MTLTexture
    private let palette: [SIMD4<Float>]
    let samples: Int
    static let colorFormat = MTLPixelFormat.bgra8Unorm, depthFormat = MTLPixelFormat.depth32Float

    init(samples: Int = 4) throws {
        guard let d = GPU.device, let q = d.makeCommandQueue(), let lib = GPU.library else { throw ModelScene.Erreur.materiel }
        device = d; queue = q; self.samples = samples
        func pipe(_ v: String, _ f: String, blend: Bool) throws -> MTLRenderPipelineState {
            let p = MTLRenderPipelineDescriptor()
            p.vertexFunction = lib.makeFunction(name: v); p.fragmentFunction = lib.makeFunction(name: f)
            p.rasterSampleCount = samples
            p.colorAttachments[0].pixelFormat = ModelRenderer.colorFormat
            p.depthAttachmentPixelFormat = ModelRenderer.depthFormat
            if blend {
                p.colorAttachments[0].isBlendingEnabled = true
                p.colorAttachments[0].sourceRGBBlendFactor = .one; p.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                p.colorAttachments[0].sourceAlphaBlendFactor = .one; p.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
            }
            return try d.makeRenderPipelineState(descriptor: p)
        }
        model = try pipe("modele_v", "modele_f", blend: false)
        grid = try pipe("grille_v", "grille_f", blend: true)
        let ds = MTLDepthStencilDescriptor(); ds.depthCompareFunction = .less; ds.isDepthWriteEnabled = true
        depth = d.makeDepthStencilState(descriptor: ds)!
        ds.isDepthWriteEnabled = false
        depthRead = d.makeDepthStencilState(descriptor: ds)!
        let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false)
        white = d.makeTexture(descriptor: td)!
        white.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt8](repeating: 200, count: 4), bytesPerRow: 4)
        palette = (0..<16).map { i in
            guard let c = Nature(rawValue: UInt8(i))?.color else { return SIMD4(0.6, 0.6, 0.6, 1) }
            return SIMD4(Float(c.x) / 255, Float(c.y) / 255, Float(c.z) / 255, 1)
        }
    }

    func encode(_ s: ModelScene, _ o: RenderOptions, vp: simd_float4x4, eye: V3, into e: MTLRenderCommandEncoder) {
        var u = ViewUniforms()
        u.vp = vp; u.eye = SIMD4(eye, 1)
        if let c = o.clip { u.clipMin = SIMD4(c.min, 1); u.clipMax = SIMD4(c.max, 1) }
        u.params = SIMD4(Float(o.mode.rawValue), o.wire ? 1 : 0, 0, 1)
        e.setFrontFacing(.counterClockwise)
        e.setCullMode(.none)
        e.setDepthStencilState(depth)
        e.setRenderPipelineState(model)
        e.setVertexBuffer(s.vertices, offset: 0, index: 0)
        e.setVertexBytes(&u, length: MemoryLayout<ViewUniforms>.stride, index: 3)
        e.setFragmentBytes(&u, length: MemoryLayout<ViewUniforms>.stride, index: 3)
        e.setVertexBytes(palette, length: palette.count * 16, index: 4)
        for r in s.runs {
            e.setVertexBuffer(s.indices, offset: r.first * 4, index: 1)
            e.setVertexBuffer(s.categories, offset: r.first / 3, index: 2)
            e.setFragmentTexture(r.texture < s.textures.count ? s.textures[r.texture] : white, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: r.count)
        }
        if o.grid {
            struct G { var vp: simd_float4x4; var c: SIMD4<Float> }
            let b = s.bounds
            var g = G(vp: vp, c: SIMD4(b.center.x, min(0, b.min.y + 0.4) - 0.01, b.center.z, max(6, max(b.size.x, b.size.z) * 1.3)))
            e.setDepthStencilState(depthRead)
            e.setRenderPipelineState(grid)
            e.setVertexBytes(&g, length: MemoryLayout<G>.stride, index: 0)
            e.setFragmentBytes(&g, length: MemoryLayout<G>.stride, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        }
    }

    /// Cible de rendu hors écran, avec anticrénelage.
    final class Target {
        let color: MTLTexture, resolve: MTLTexture, depth: MTLTexture
        init(device: MTLDevice, width: Int, height: Int, samples: Int, resolve given: MTLTexture? = nil) throws {
            func make(_ f: MTLPixelFormat, multi: Bool, usage: MTLTextureUsage, storage: MTLStorageMode) throws -> MTLTexture {
                let d = MTLTextureDescriptor()
                d.pixelFormat = f; d.width = width; d.height = height; d.usage = usage; d.storageMode = storage
                if multi && samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
                guard let t = device.makeTexture(descriptor: d) else { throw ModelScene.Erreur.memoire }
                return t
            }
            color = try make(ModelRenderer.colorFormat, multi: true, usage: .renderTarget, storage: .private)
            depth = try make(ModelRenderer.depthFormat, multi: true, usage: .renderTarget, storage: .private)
            resolve = try given ?? make(ModelRenderer.colorFormat, multi: false, usage: [.renderTarget, .shaderRead], storage: .shared)
        }
        func descriptor(resolve r: MTLTexture? = nil, background b: SIMD3<Float>) -> MTLRenderPassDescriptor {
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = color
            p.colorAttachments[0].resolveTexture = r ?? resolve
            p.colorAttachments[0].loadAction = .clear; p.colorAttachments[0].storeAction = .multisampleResolve
            p.colorAttachments[0].clearColor = MTLClearColor(red: Double(b.x), green: Double(b.y), blue: Double(b.z), alpha: 1)
            p.depthAttachment.texture = depth; p.depthAttachment.loadAction = .clear; p.depthAttachment.storeAction = .dontCare; p.depthAttachment.clearDepth = 1
            return p
        }
    }

    /// Image fixe du modèle (vignettes, aperçus vidéo).
    func snapshot(_ s: ModelScene, _ o: RenderOptions, pose: M4, fovY: Float, width: Int, height: Int) throws -> CGImage {
        let t = try Target(device: device, width: width, height: height, samples: samples)
        guard let cb = queue.makeCommandBuffer(), let e = cb.makeRenderCommandEncoder(descriptor: t.descriptor(background: o.background)) else { throw ModelScene.Erreur.materiel }
        let vp = M4.perspective(fovY: fovY, aspect: Float(width) / Float(height), near: 0.05, far: 400).simd * pose.rigidInverse.simd
        encode(s, o, vp: vp, eye: pose.t, into: e)
        e.endEncoding(); cb.commit(); cb.waitUntilCompleted()
        var px = [UInt8](repeating: 0, count: width * height * 4)
        t.resolve.getBytes(&px, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
        for i in stride(from: 0, to: px.count, by: 4) { px.swapAt(i, i + 2) }
        guard let c = AppleEncoder.cgImage(ImageRGBA(width: width, height: height, px: px)) else { throw ModelScene.Erreur.memoire }
        return c
    }
}
