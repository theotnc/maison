import SwiftUI
import ARKit
import MoellonCore
#if canImport(RoomPlan) && !targetEnvironment(simulator)
import RoomPlan

enum RoomSupport { static var available: Bool { RoomCaptureSession.isSupported } }

/// Relevé du plan d'une pièce par RoomPlan, dans la même session ARKit que le scan : même repère, donc plan et modèle superposés.
struct RoomScanView: UIViewControllerRepresentable {
    let session: ARSession
    @Binding var stop: Bool
    let done: (RoomPlanData?) -> Void
    func makeUIViewController(context: Context) -> RoomScanController { RoomScanController(session: session, done: done) }
    func updateUIViewController(_ c: RoomScanController, context: Context) { if stop { c.finish() } }
}

final class RoomScanController: UIViewController, RoomCaptureViewDelegate, RoomCaptureSessionDelegate {
    private var room: RoomCaptureView!
    private let arSession: ARSession
    private let done: (RoomPlanData?) -> Void
    private var stopping = false

    init(session: ARSession, done: @escaping (RoomPlanData?) -> Void) { arSession = session; self.done = done; super.init(nibName: nil, bundle: nil) }
    required init?(coder: NSCoder) { fatalError("non utilisé") }

    override func viewDidLoad() {
        super.viewDidLoad()
        room = RoomCaptureView(frame: view.bounds, arSession: arSession)
        room.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        room.delegate = self
        room.captureSession.delegate = self
        view.addSubview(room)
    }
    override func viewDidAppear(_ a: Bool) { super.viewDidAppear(a); room.captureSession.run(configuration: RoomCaptureSession.Configuration()) }
    func finish() {
        guard !stopping else { return }
        stopping = true
        room.captureSession.stop(pauseARSession: false)
    }
    func captureView(shouldPresent roomDataForProcessing: CapturedRoomData, error: Error?) -> Bool { true }
    func captureView(didPresent r: CapturedRoom, error: Error?) {
        let d = r.walls.isEmpty ? nil : RoomScanController.convert(r)
        DispatchQueue.main.async { self.done(d) }
    }

    static func convert(_ r: CapturedRoom) -> RoomPlanData {
        var o = RoomPlanData()
        func ends(_ t: simd_float4x4, _ w: Float) -> (V2, V2) {
            let c = t.columns.3, x = t.columns.0
            return (V2(c.x - x.x * w / 2, c.z - x.z * w / 2), V2(c.x + x.x * w / 2, c.z + x.z * w / 2))
        }
        for w in r.walls {
            let e = ends(w.transform, w.dimensions.x)
            o.walls.append(.init(a: e.0, b: e.1, base: w.transform.columns.3.y - w.dimensions.y / 2, height: w.dimensions.y))
        }
        o.floorY = o.walls.map(\.base).min() ?? 0
        func add(_ s: [CapturedRoom.Surface], _ k: RoomPlanData.Opening.Kind) {
            for w in s {
                let e = ends(w.transform, w.dimensions.x)
                o.openings.append(.init(kind: k, a: e.0, b: e.1, sill: max(0, w.transform.columns.3.y - w.dimensions.y / 2 - o.floorY), height: w.dimensions.y))
            }
        }
        add(r.doors, .porte); add(r.windows, .fenetre); add(r.openings, .ouverture)
        for i in r.objects {
            let t = i.transform
            o.items.append(.init(name: name(i.category), center: V3(t.columns.3.x, t.columns.3.y, t.columns.3.z), size: i.dimensions, yaw: atan2(-t.columns.0.z, t.columns.0.x)))
        }
        return o
    }
    static func name(_ c: CapturedRoom.Object.Category) -> String {
        switch c {
        case .storage: String(localized: "rangement")
        case .refrigerator: String(localized: "réfrigérateur")
        case .stove: String(localized: "cuisinière")
        case .bed: String(localized: "lit")
        case .sink: String(localized: "évier")
        case .washerDryer: String(localized: "lave-linge")
        case .toilet: String(localized: "toilettes")
        case .bathtub: String(localized: "baignoire")
        case .oven: String(localized: "four")
        case .dishwasher: String(localized: "lave-vaisselle")
        case .table: String(localized: "table")
        case .sofa: String(localized: "canapé")
        case .chair: String(localized: "chaise")
        case .fireplace: String(localized: "cheminée")
        case .television: String(localized: "téléviseur")
        case .stairs: String(localized: "escalier")
        @unknown default: String(localized: "meuble")
        }
    }
}
#else
enum RoomSupport { static let available = false }
struct RoomScanView: View {
    let session: ARSession
    @Binding var stop: Bool
    let done: (RoomPlanData?) -> Void
    var body: some View { Color.black.onChange(of: stop) { done(nil) } }
}
#endif
