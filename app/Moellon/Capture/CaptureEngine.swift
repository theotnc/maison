@preconcurrency import ARKit
import CoreImage
import CoreMotion
import Observation
import UIKit
import MoellonCore

enum CaptureSupport {
    static var available: Bool {
        ARWorldTrackingConfiguration.supportsSceneReconstruction(.mesh) && ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth)
    }
}

/// Conseil affiché pendant le scan, du plus au moins urgent.
enum Guidance: Equatable {
    case cameraRefusee, interrompu, memoirePleine, relocalisation, suiviPerdu, peuDeReperes, tropVite, tropProche, sombre, chaud
    var texte: LocalizedStringResource {
        switch self {
        case .cameraRefusee: "L'accès à la caméra est désactivé pour Moellon."
        case .interrompu: "Scan en pause : remettez Moellon en plein écran."
        case .memoirePleine: "Espace presque plein : terminez le scan."
        case .relocalisation: "Visez un endroit déjà scanné pour reprendre."
        case .suiviPerdu: "Revenez lentement vers une zone déjà scannée."
        case .peuDeReperes: "Surface trop unie : cadrez aussi un angle ou un objet."
        case .tropVite: "Ralentissez, l'image est floue."
        case .tropProche: "Reculez un peu : 1 à 4 m, c'est idéal."
        case .sombre: "Il fait sombre : allumez ou ouvrez les volets."
        case .chaud: "L'iPad chauffe : faites une courte pause."
        }
    }
    var icone: String {
        switch self {
        case .cameraRefusee: "camera.fill"; case .interrompu: "pause.circle.fill"; case .memoirePleine: "internaldrive.fill"
        case .relocalisation, .suiviPerdu: "arrow.uturn.backward"; case .peuDeReperes: "square.dashed"
        case .tropVite: "tortoise.fill"; case .tropProche: "arrow.down.backward.and.arrow.up.forward"; case .sombre: "lightbulb.fill"; case .chaud: "thermometer.high"
        }
    }
}

/// Un morceau de surface reconstruite par ARKit, avec l'état de couverture de chacun de ses sommets.
final class MeshChunk {
    var transform: simd_float4x4
    var vertices: MTLBuffer, vertexOffset: Int
    var indices: MTLBuffer, indexCount: Int
    var coverage: MTLBuffer?
    var vertexCount: Int
    var retained: AnyObject?
    init(transform: simd_float4x4, vertices: MTLBuffer, vertexOffset: Int, vertexCount: Int, indices: MTLBuffer, indexCount: Int, retained: AnyObject?) {
        self.transform = transform; self.vertices = vertices; self.vertexOffset = vertexOffset; self.vertexCount = vertexCount
        self.indices = indices; self.indexCount = indexCount; self.retained = retained
    }
    func position(_ i: Int) -> V3 {
        let p = vertices.contents().advanced(by: vertexOffset + i * 12).assumingMemoryBound(to: Float.self)
        let q = transform * SIMD4(p[0], p[1], p[2], 1)
        return V3(q.x, q.y, q.z)
    }
    var center: V3 { let c = transform.columns.3; return V3(c.x, c.y, c.z) }
}

/// Pilote la session ARKit : choisit les images clés, les enregistre avec leur profondeur et suit la couverture.
@Observable
final class CaptureEngine: NSObject, ARSessionDelegate, @unchecked Sendable {
    enum Phase: Equatable { case attente, preparation, scan, pause, enregistrement, termine }

    // État affiché, modifié sur le fil principal.
    private(set) var phase = Phase.attente
    private(set) var photos = 0
    private(set) var area: Float = 0
    private(set) var guidance: Guidance?
    private(set) var started: Date?
    private(set) var elapsed: TimeInterval = 0
    private(set) var map: [SIMD2<Int32>] = []
    private(set) var position = V3(0, 0, 0)
    private(set) var heading: Float = 0
    /// Premier numéro d'image de cette séance.
    private(set) var firstID = 0
    /// Éclair discret à chaque photo prise.
    private(set) var flash = 0

    @ObservationIgnored let project: Project
    @ObservationIgnored let session = ARSession()
    @ObservationIgnored let coverage = CoverageMap()
    @ObservationIgnored private let work = DispatchQueue(label: "moellon.capture", qos: .userInitiated)
    @ObservationIgnored private let disk = DispatchQueue(label: "moellon.disque", qos: .userInitiated)
    @ObservationIgnored private let lock = NSLock()

    // Propriété de la file `work`.
    @ObservationIgnored private var selector: KeyframeSelector
    @ObservationIgnored private var frames: [Keyframe] = []
    @ObservationIgnored private var nextID = 0
    @ObservationIgnored private var collecting = false
    @ObservationIgnored private var relocating = false
    @ObservationIgnored private var anchorTransforms: [UUID: simd_float4x4] = [:]
    @ObservationIgnored private var meshAnchors: [UUID: ARMeshAnchor] = [:]
    @ObservationIgnored private var currentAnchor: (id: UUID, pose: M4, count: Int)?
    @ObservationIgnored private var north = NorthEstimator()
    @ObservationIgnored private var lastUI: TimeInterval = 0
    @ObservationIgnored private var lastMap: TimeInterval = 0
    @ObservationIgnored private var shownGuidance: (Guidance?, TimeInterval) = (nil, 0)
    @ObservationIgnored private var frameFile: FileHandle?
    // Protégés par `lock`.
    @ObservationIgnored private var chunkStore: [UUID: MeshChunk] = [:]
    @ObservationIgnored private var pendingWrites = 0

    @ObservationIgnored private let motion = CMMotionManager()
    @ObservationIgnored private let image = CIContext(options: [.cacheIntermediates: false, .priorityRequestLow: true])
    @ObservationIgnored private let maxDepth: Float = 5
    @ObservationIgnored private var warmth = false
    @ObservationIgnored private var stopped = false
    @ObservationIgnored private var observers: [NSObjectProtocol] = []

    init(project: Project) {
        self.project = project
        selector = KeyframeSelector(rules: .init(preset: project.record.info.preset))
        super.init()
        session.delegate = self
        session.delegateQueue = work
    }
    deinit { observers.forEach(NotificationCenter.default.removeObserver) }

    var chunks: [MeshChunk] { lock.lock(); defer { lock.unlock() }; return Array(chunkStore.values) }

    // MARK: Déroulement

    private func configuration() -> ARWorldTrackingConfiguration {
        let c = ARWorldTrackingConfiguration()
        c.worldAlignment = .gravity
        c.sceneReconstruction = ARWorldTrackingConfiguration.supportsSceneReconstruction(.meshWithClassification) ? .meshWithClassification : .mesh
        c.frameSemantics = .sceneDepth
        c.planeDetection = [.horizontal, .vertical]
        c.environmentTexturing = .none
        return c
    }

    @MainActor
    func prepare(continuing: Bool) {
        guard phase == .attente else { return }
        phase = .preparation
        UIApplication.shared.isIdleTimerDisabled = true
        let c = configuration()
        if continuing, let d = try? Data(contentsOf: project.folder.worldMap), let m = try? NSKeyedUnarchiver.unarchivedObject(ofClass: ARWorldMap.self, from: d) {
            c.initialWorldMap = m
            work.async { self.relocating = true }
        }
        let old = continuing ? project.rawSource() : nil
        work.async { [self] in
            if let old {
                frames = old.frames
                nextID = (frames.map(\.id).max() ?? -1) + 1
                // Les surfaces déjà photographiées apparaissent comme telles dès qu'on les revoit.
                for i in stride(from: 0, to: frames.count, by: 1) where frames[i].usable {
                    if let d = old.depth(i) { coverage.add(d, pose: frames[i].pose, intrinsics: frames[i].intrinsics, maxDepth: maxDepth) }
                }
                let n = frames.count, a = coverage.area, m = coverage.footprint(), first = nextID
                DispatchQueue.main.async { self.firstID = first; self.photos = n; self.area = a; self.map = m }
            }
        }
        observers.append(NotificationCenter.default.addObserver(forName: ProcessInfo.thermalStateDidChangeNotification, object: nil, queue: nil) { [weak self] _ in
            let h = ProcessInfo.processInfo.thermalState.rawValue >= ProcessInfo.ThermalState.serious.rawValue
            self?.work.async { self?.warmth = h }
        })
        if motion.isDeviceMotionAvailable {
            motion.deviceMotionUpdateInterval = 0.1
            if CMMotionManager.availableAttitudeReferenceFrames().contains(.xMagneticNorthZVertical) { motion.startDeviceMotionUpdates(using: .xMagneticNorthZVertical) }
        }
        // Après le chargement : ARKit s'arrête si la file reste occupée pendant qu'il livre ses images.
        work.async { [self] in
            DispatchQueue.main.async { [self] in
                guard !stopped else { return }
                session.run(c, options: continuing ? [.resetTracking, .removeExistingAnchors] : [.resetTracking, .removeExistingAnchors, .resetSceneReconstruction])
            }
        }
    }

    @MainActor
    func start() {
        guard phase == .preparation || phase == .pause else { return }
        phase = .scan
        started = Date()
        work.async { [self] in
            if frameFile == nil {
                let u = project.folder.frames
                if !FileManager.default.fileExists(atPath: u.path) { FileManager.default.createFile(atPath: u.path, contents: nil) }
                frameFile = try? FileHandle(forWritingTo: u)
                _ = try? frameFile?.seekToEnd()
            }
            collecting = true
        }
    }
    @MainActor
    func pause() {
        guard phase == .scan else { return }
        phase = .pause
        if let s = started { elapsed += Date().timeIntervalSince(s) }
        started = nil
        work.async { self.collecting = false }
    }
    /// Abandonne sans enregistrer la fin (les photos déjà prises restent sur le disque).
    @MainActor
    func stop() {
        stopped = true
        session.pause(); motion.stopDeviceMotionUpdates()
        UIApplication.shared.isIdleTimerDisabled = false
        work.async { self.collecting = false; try? self.frameFile?.close(); self.frameFile = nil }
    }
    /// Annule une reprise : les photos ajoutées sont retirées, le scan d'origine reste tel quel.
    @MainActor
    func discardAdditions(from first: Int) {
        stop()
        let f = project.folder
        work.async { [self] in
            disk.sync {}
            for k in frames where k.id >= first { try? FileManager.default.removeItem(at: f.photo(k.id)); try? FileManager.default.removeItem(at: f.depth(k.id)) }
            try? f.write(frames: frames.filter { $0.id < first })
        }
    }
    /// Reprend la main sur la session après le relevé de plan.
    @MainActor
    func resumeAfterRoom() {
        session.delegate = self
        session.run(configuration(), options: [])
    }

    /// Termine le scan : corrige les positions, enregistre les étiquettes, la carte du lieu et la fiche.
    @MainActor
    func finish() async -> Bool {
        if phase == .scan { pause() }
        phase = .enregistrement
        let anchors = session.currentFrame?.anchors ?? []
        let mapData: Data? = await withCheckedContinuation { k in
            session.getCurrentWorldMap { m, _ in k.resume(returning: m.flatMap { try? NSKeyedArchiver.archivedData(withRootObject: $0, requiringSecureCoding: true) }) }
        }
        session.pause(); motion.stopDeviceMotionUpdates()
        UIApplication.shared.isIdleTimerDisabled = false
        let folder = project.folder
        let result = await withCheckedContinuation { (k: CheckedContinuation<(Int, Float, Float?), Never>) in
            work.async { [self] in
                collecting = false
                disk.sync {}
                for a in anchors { anchorTransforms[a.identifier] = a.transform }
                // ARKit a pu déplacer ses ancres en refermant des boucles : les images suivent.
                for i in frames.indices {
                    guard let s = frames[i].anchor, let id = UUID(uuidString: s), let t = anchorTransforms[id], let r = frames[i].anchorRelative else { continue }
                    frames[i].pose = M4(t) * r
                }
                try? frameFile?.close(); frameFile = nil
                frames = frames.filter { FileManager.default.fileExists(atPath: folder.photo($0.id).path) }
                try? folder.write(frames: frames)
                var l = (try? Data(contentsOf: folder.labels)).flatMap { SurfaceLabels(encoded: $0) } ?? SurfaceLabels()
                for m in meshAnchors.values { CaptureEngine.labels(m, into: &l) }
                try? l.encoded().write(to: folder.labels, options: .atomic)
                if let d = mapData { try? d.write(to: folder.worldMap, options: .atomic) }
                if let f = frames.filter({ $0.usable }).max(by: { $0.sharpness < $1.sharpness }), let d = try? Data(contentsOf: folder.photo(f.id)),
                   let t = try? AppleEncoder().resizedJPEG(d, maxDimension: 1200, quality: 0.8), !FileManager.default.fileExists(atPath: folder.thumbnail.path) { try? t.write(to: folder.thumbnail) }
                k.resume(returning: (frames.count, coverage.area, north.azimuth))
            }
        }
        project.record.frameCount = result.0
        project.record.state = .capture
        project.record.coveredArea = result.1
        project.record.info.date = Date()
        if let a = result.2 { project.record.info.northAzimuth = Semantics.azimuth(a, after: project.record.frame) }
        project.save()
        phase = .termine
        return result.0 >= 3
    }

    private static func labels(_ m: ARMeshAnchor, into l: inout SurfaceLabels) {
        let g = m.geometry
        guard let c = g.classification else { return }
        let v = g.vertices.buffer.contents().advanced(by: g.vertices.offset), f = g.faces.buffer.contents(), k = c.buffer.contents().advanced(by: c.offset)
        for i in 0..<min(g.faces.count, c.count) {
            let cl = k.advanced(by: i * c.stride).load(as: UInt8.self)
            guard cl > 0, cl < 8 else { continue }
            var p = V3(0, 0, 0)
            for j in 0..<3 {
                let q = Int(f.advanced(by: (i * 3 + j) * g.faces.bytesPerIndex).load(as: UInt32.self))
                let a = v.advanced(by: q * g.vertices.stride).assumingMemoryBound(to: Float.self)
                p += V3(a[0], a[1], a[2])
            }
            l.points.append(M4(m.transform).point(p / 3)); l.classes.append(cl)
        }
    }

    // MARK: Images

    func session(_ s: ARSession, didUpdate frame: ARFrame) {
        let pose = M4(frame.camera.transform), t = frame.timestamp
        var g: Guidance?
        var normal = false
        switch frame.camera.trackingState {
        case .normal: normal = true; relocating = false
        case .notAvailable: g = .suiviPerdu
        case .limited(let r):
            switch r {
            case .relocalizing: g = relocating ? .relocalisation : .suiviPerdu
            case .excessiveMotion: g = .tropVite
            case .insufficientFeatures: g = .peuDeReperes
            case .initializing: g = nil
            @unknown default: g = .suiviPerdu
            }
        }
        if let m = motion.deviceMotion, normal {
            let r = m.attitude.rotationMatrix
            let f: [Double] = [r.m11, r.m12, r.m13, r.m21, r.m22, r.m23, r.m31, r.m32, r.m33]
            north.add(rotation: f.map { Float($0) }, gravity: V3(Float(m.gravity.x), Float(m.gravity.y), Float(m.gravity.z)), cameraForward: -pose.z)
        }
        if normal {
            let v = selector.consider(pose: pose, time: t)
            if v == .tropVite, collecting { g = .tropVite }
            if v == .candidate, collecting { capture(frame, pose) }
            if g == nil, let e = frame.lightEstimate, e.ambientIntensity < 120 { g = .sombre }
        }
        if g == nil, warmth { g = .chaud }
        // Un conseil reste affiché au moins une seconde, pour ne pas clignoter.
        if g != shownGuidance.0, t - shownGuidance.1 > (g == nil ? 1.0 : 0.25) {
            shownGuidance = (g, t)
            DispatchQueue.main.async { if self.guidance != .interrompu && self.guidance != .cameraRefusee { self.guidance = g } }
        }
        if t - lastUI > 0.12 {
            lastUI = t
            let f = -pose.z
            DispatchQueue.main.async { self.position = pose.t; self.heading = atan2(f.x, -f.z) }
        }
        if t - lastMap > 1 {
            lastMap = t
            let m = coverage.footprint(), a = coverage.area
            DispatchQueue.main.async { self.map = m; self.area = a }
        }
    }

    private func capture(_ frame: ARFrame, _ pose: M4) {
        lock.lock(); let busy = pendingWrites >= 3; lock.unlock()
        guard !busy, let depth = frame.sceneDepth else { return }
        let px = frame.capturedImage
        CVPixelBufferLockBaseAddress(px, .readOnly)
        let sh = CVPixelBufferGetBaseAddressOfPlane(px, 0).map {
            sharpness(luma: $0.assumingMemoryBound(to: UInt8.self), width: CVPixelBufferGetWidthOfPlane(px, 0), height: CVPixelBufferGetHeightOfPlane(px, 0), bytesPerRow: CVPixelBufferGetBytesPerRowOfPlane(px, 0))
        } ?? 0
        CVPixelBufferUnlockBaseAddress(px, .readOnly)
        let rel = selector.relative(sh)
        guard selector.accept(sharpness: sh, pose: pose, time: frame.timestamp), let d = CaptureEngine.depthMap(depth) else { return }

        // Une ancre toutes les huit images ou tous les deux mètres.
        if currentAnchor == nil || currentAnchor!.count >= 8 || length(currentAnchor!.pose.t - pose.t) > 2 {
            let a = ARAnchor(name: "image", transform: frame.camera.transform)
            session.add(anchor: a)
            anchorTransforms[a.identifier] = a.transform
            currentAnchor = (a.identifier, pose, 0)
        }
        currentAnchor!.count += 1
        let base = anchorTransforms[currentAnchor!.id].map { M4($0) } ?? currentAnchor!.pose
        let k = frame.camera.intrinsics, r = frame.camera.imageResolution
        let kf = Keyframe(id: nextID, time: frame.timestamp, pose: pose,
                          intrinsics: Intrinsics(fx: k[0][0], fy: k[1][1], cx: k[2][0], cy: k[2][1], width: Int(r.width), height: Int(r.height)),
                          depthWidth: d.width, depthHeight: d.height, sharpness: rel, exposure: Float(frame.camera.exposureDuration) * pow(2, frame.camera.exposureOffset),
                          anchor: currentAnchor!.id.uuidString, anchorRelative: base.rigidInverse * pose)
        nextID += 1
        frames.append(kf)
        coverage.add(d, pose: pose, intrinsics: kf.intrinsics, maxDepth: maxDepth)
        refreshCoverage(around: pose.t)

        lock.lock(); pendingWrites += 1; lock.unlock()
        let folder = project.folder, h = frameFile, ci = CIImage(cvPixelBuffer: px)
        disk.async { [self] in
            autoreleasepool {
                let q = CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String)
                if let j = image.jpegRepresentation(of: ci, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!, options: [q: 0.86]) {
                    try? j.write(to: folder.photo(kf.id))
                    try? d.encoded().write(to: folder.depth(kf.id))
                    if let l = try? ProjectFolder.line(kf) { try? h?.write(contentsOf: l) }
                }
            }
            lock.lock(); pendingWrites -= 1; lock.unlock()
        }
        let n = frames.count
        if n % 20 == 0, Device.freeSpace < 700_000_000 { DispatchQueue.main.async { self.guidance = .memoirePleine } }
        DispatchQueue.main.async { self.photos = n; self.flash += 1 }
    }

    static func depthMap(_ s: ARDepthData) -> DepthMap? {
        let m = s.depthMap, w = CVPixelBufferGetWidth(m), h = CVPixelBufferGetHeight(m)
        CVPixelBufferLockBaseAddress(m, .readOnly); defer { CVPixelBufferUnlockBaseAddress(m, .readOnly) }
        guard let b = CVPixelBufferGetBaseAddress(m) else { return nil }
        let row = CVPixelBufferGetBytesPerRow(m)
        var z = [Float](repeating: 0, count: w * h), c = [UInt8](repeating: 1, count: w * h)
        z.withUnsafeMutableBytes { o in for y in 0..<h { memcpy(o.baseAddress! + y * w * 4, b + y * row, w * 4) } }
        if let k = s.confidenceMap {
            CVPixelBufferLockBaseAddress(k, .readOnly); defer { CVPixelBufferUnlockBaseAddress(k, .readOnly) }
            if let cb = CVPixelBufferGetBaseAddress(k) {
                let cr = CVPixelBufferGetBytesPerRow(k)
                c.withUnsafeMutableBytes { o in for y in 0..<h { memcpy(o.baseAddress! + y * w, cb + y * cr, w) } }
            }
        }
        for i in z.indices where !z[i].isFinite { z[i] = 0 }
        return DepthMap(width: w, height: h, z: z, confidence: c)
    }

    // MARK: Surfaces

    func session(_ s: ARSession, didAdd a: [ARAnchor]) { update(a) }
    func session(_ s: ARSession, didUpdate a: [ARAnchor]) { update(a) }
    func session(_ s: ARSession, didRemove a: [ARAnchor]) {
        lock.lock(); for x in a { chunkStore[x.identifier] = nil }; lock.unlock()
        for x in a { meshAnchors[x.identifier] = nil }
    }
    private func update(_ a: [ARAnchor]) {
        for x in a {
            if let m = x as? ARMeshAnchor {
                let g = m.geometry
                guard g.vertices.stride == 12, g.faces.bytesPerIndex == 4, g.vertices.count > 0, g.faces.count > 0 else { continue }
                let c = MeshChunk(transform: m.transform, vertices: g.vertices.buffer, vertexOffset: g.vertices.offset, vertexCount: g.vertices.count,
                                  indices: g.faces.buffer, indexCount: g.faces.count * 3, retained: m)
                cover(c)
                meshAnchors[m.identifier] = m
                lock.lock(); chunkStore[m.identifier] = c; lock.unlock()
            } else if x.name == "image" { anchorTransforms[x.identifier] = x.transform }
        }
    }
    private func cover(_ c: MeshChunk) {
        guard let b = GPU.device?.makeBuffer(length: max(16, c.vertexCount), options: .storageModeShared) else { return }
        coverage.fill(b.contents().assumingMemoryBound(to: UInt8.self), count: c.vertexCount) { c.position($0) }
        lock.lock(); c.coverage = b; lock.unlock()
    }
    private func refreshCoverage(around p: V3) {
        for c in chunks where length(c.center - p) < maxDepth + 1.5 { cover(c) }
    }

    // MARK: Incidents

    func session(_ s: ARSession, didFailWithError e: Error) {
        let refused = (e as? ARError)?.code == .cameraUnauthorized
        DispatchQueue.main.async { self.guidance = refused ? .cameraRefusee : .suiviPerdu }
    }
    func sessionWasInterrupted(_ s: ARSession) { DispatchQueue.main.async { self.guidance = .interrompu } }
    func sessionInterruptionEnded(_ s: ARSession) { DispatchQueue.main.async { self.guidance = nil } }
    func sessionShouldAttemptRelocalization(_ s: ARSession) -> Bool { true }

    // MARK: Scan simulé

    /// Avance le scan d'exemple d'une image : même affichage, même couverture, sans caméra.
    @MainActor
    func simulate(_ k: Keyframe, depth: DepthMap, chunk: MeshChunk) {
        coverage.add(depth, pose: k.pose, intrinsics: k.intrinsics, maxDepth: 9)
        cover(chunk)
        lock.lock(); chunkStore[project.id] = chunk; lock.unlock()
        photos += 1; flash += 1; area = coverage.area; map = coverage.footprint()
    }
    @MainActor
    func simulate(pose: M4) { position = pose.t; heading = atan2(-pose.z.x, pose.z.z) }
    @MainActor
    func simulate(phase p: Phase) { phase = p; if p == .scan { started = Date() } else { started = nil } }
}
