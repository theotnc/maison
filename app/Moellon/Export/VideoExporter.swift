import AVFoundation
import CoreVideo
import Metal
import MoellonCore

struct VideoSettings: Equatable {
    enum Format: String, CaseIterable, Identifiable { case paysage, portrait, carre; var id: String { rawValue }
        var ratio: CGSize { switch self { case .paysage: CGSize(width: 16, height: 9); case .portrait: CGSize(width: 9, height: 16); case .carre: CGSize(width: 1, height: 1) } } }
    enum Definition: String, CaseIterable, Identifiable { case hd, ultra; var id: String { rawValue }; var court: Int { self == .hd ? 1080 : 2160 } }
    var style = CameraPath.Style.orbite
    var format = Format.paysage
    var definition = Definition.hd
    var ips = 30
    var duree = 15.0
    var mode = RenderOptions.Mode.photo
    var fondClair = false

    var size: (width: Int, height: Int) {
        let c = Double(definition.court), r = format.ratio
        let w = r.width >= r.height ? c * r.width / r.height : c, h = r.width >= r.height ? c : c * r.height / r.width
        return (Int(w / 2) * 2, Int(h / 2) * 2)
    }
    var background: SIMD3<Float> { fondClair ? SIMD3(0.93, 0.92, 0.89) : SIMD3(0.075, 0.098, 0.114) }
}

/// Vidéo calculée image par image, sans perte de fluidité, avec le même rendu que la visionneuse.
enum VideoExporter {
    enum Erreur: Error { case ecriture, parcours }

    static func path(_ s: VideoSettings, scene: ModelScene, crop: Bounds?, frames: [Keyframe]) -> (CameraPath, Float)? {
        let z = s.size, aspect = Float(z.width) / Float(z.height)
        var b = scene.bounds
        if let c = crop { b = Bounds(min: simd_max(b.min, c.min), max: simd_min(b.max, c.max)) }
        switch s.style {
        case .orbite: let f: Float = aspect < 1 ? 1.0 : 0.72; return (.orbite(b, fovY: f, aspect: aspect), f)
        case .survol: let f: Float = aspect < 1 ? 1.0 : 0.80; return (.survol(b, fovY: f, aspect: aspect), f)
        case .visite: return CameraPath.visite(frames).map { ($0, aspect < 1 ? 1.35 : 1.05) }
        }
    }

    static func write(_ s: VideoSettings, scene: ModelScene, crop: Bounds?, frames: [Keyframe], to url: URL, progress: Progression) async throws {
        guard let (path, fov) = path(s, scene: scene, crop: crop, frames: frames) else { throw Erreur.parcours }
        let (w, h) = s.size
        let r = try ModelRenderer()
        try? FileManager.default.removeItem(at: url)
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        let writer = try AVAssetWriter(outputURL: url, fileType: .mp4)
        let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
            AVVideoCodecKey: s.definition == .ultra ? AVVideoCodecType.hevc : .h264, AVVideoWidthKey: w, AVVideoHeightKey: h,
            AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: Int(Double(w * h * s.ips) * (s.definition == .ultra ? 0.09 : 0.16))]
        ])
        input.expectsMediaDataInRealTime = false
        let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: w, kCVPixelBufferHeightKey as String: h,
            kCVPixelBufferMetalCompatibilityKey as String: true, kCVPixelBufferIOSurfacePropertiesKey as String: [String: Any]()])
        guard writer.canAdd(input) else { throw Erreur.ecriture }
        writer.add(input)
        guard writer.startWriting() else { throw writer.error ?? Erreur.ecriture }
        writer.startSession(atSourceTime: .zero)
        let target = try ModelRenderer.Target(device: r.device, width: w, height: h, samples: r.samples)
        var o = RenderOptions(); o.mode = s.mode; o.clip = crop; o.grid = s.style != .visite && !s.fondClair; o.background = s.background
        let n = Int(s.duree * Double(s.ips))
        do {
            for i in 0..<n {
                while !input.isReadyForMoreMediaData {
                    if writer.status == .failed { throw writer.error ?? Erreur.ecriture }
                    try await Task.sleep(for: .milliseconds(4))
                }
                try autoreleasepool {
                    var pb: CVPixelBuffer?
                    guard let pool = adaptor.pixelBufferPool, CVPixelBufferPoolCreatePixelBuffer(nil, pool, &pb) == kCVReturnSuccess, let buf = pb else { throw Erreur.ecriture }
                    let t = Float(i) / Float(max(1, path.closed ? n : n - 1))
                    let pose = path.pose(at: path.closed ? t : ease(t))
                    let vp = M4.perspective(fovY: fov, aspect: Float(w) / Float(h), near: 0.05, far: 500).simd * pose.rigidInverse.simd
                    guard let cb = r.queue.makeCommandBuffer(), let e = cb.makeRenderCommandEncoder(descriptor: target.descriptor(background: o.background)) else { throw Erreur.ecriture }
                    r.encode(scene, o, vp: vp, eye: pose.t, into: e)
                    e.endEncoding(); cb.commit(); cb.waitUntilCompleted()
                    CVPixelBufferLockBaseAddress(buf, []); defer { CVPixelBufferUnlockBaseAddress(buf, []) }
                    target.resolve.getBytes(CVPixelBufferGetBaseAddress(buf)!, bytesPerRow: CVPixelBufferGetBytesPerRow(buf), from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
                    guard adaptor.append(buf, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: CMTimeScale(s.ips))) else { throw writer.error ?? Erreur.ecriture }
                }
                try progress.update(Double(i + 1) / Double(n))
            }
        } catch { writer.cancelWriting(); try? FileManager.default.removeItem(at: url); throw error }
        input.markAsFinished()
        await writer.finishWriting()
        if writer.status != .completed { throw writer.error ?? Erreur.ecriture }
    }
    /// Départ et arrivée en douceur, vitesse constante au milieu.
    private static func ease(_ t: Float) -> Float {
        let a: Float = 0.08, k = 1 / (1 - a)
        if t < a { return k * t * t / (2 * a) }
        if t > 1 - a { let u = 1 - t; return 1 - k * u * u / (2 * a) }
        return k * (t - a / 2)
    }
}
