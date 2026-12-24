import SwiftUI
import AVFoundation
import MoellonCore

/// Scan complet : prise de vues, relevé du plan, puis traitement.
struct CaptureView: View {
    enum Mode { case nouveau(nom: String, preset: ScanPreset), continuer(Project), exemple(Project) }
    @Environment(Library.self) private var library
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    let mode: Mode
    var ouvrir: (Project) -> Void = { _ in }

    @State private var engine: CaptureEngine?
    @State private var demo: DemoFeed?
    @State private var hachures = true
    @State private var quitter = false
    @State private var plan = false
    @State private var arreterPlan = false
    @State private var traiter = false
    @State private var tropCourt = false
    @State private var erreur: LocalizedStringKey?
    @State private var conseilsVus = false
    @AppStorage("unite") private var unite = Unite.courante

    private var estExemple: Bool { if case .exemple = mode { true } else { false } }

    var body: some View {
        ZStack {
            Theme.nuit.ignoresSafeArea()
            if let engine {
                if plan { releve(engine) } else {
                    CameraView(engine: engine, hatch: hachures, demo: demo).ignoresSafeArea()
                    if engine.flash > 0 { Eclair(n: engine.flash) }
                    interface(engine)
                }
            } else if let erreur {
                ContentUnavailableView { Label("Scan impossible", systemImage: "camera.fill") } description: { Text(erreur) } actions: {
                    Button("Ouvrir les réglages") { openURL(URL(string: UIApplication.openSettingsURLString)!) }.buttonStyle(GrosBouton())
                    Button("Fermer") { dismiss() }.buttonStyle(GrosBouton(principal: false))
                }.foregroundStyle(.white)
            } else { ProgressView().tint(.white).controlSize(.large) }
        }
        .environment(\.colorScheme, .dark)
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
        .interactiveDismissDisabled()
        .task { await preparer() }
        .confirmationDialog("Arrêter le scan ?", isPresented: $quitter, titleVisibility: .visible) {
            Button("Enregistrer et terminer") { terminer() }
            if case .continuer = mode { Button("Abandonner la reprise", role: .destructive) { abandonner() } } else { Button("Supprimer ce scan", role: .destructive) { abandonner() } }
            Button("Continuer à scanner", role: .cancel) {}
        }
        .alert("Scan trop court", isPresented: $tropCourt) {
            Button("Fermer") { abandonner() }
        } message: { Text("Il faut au moins quelques photos pour créer un modèle. Déplacez-vous lentement autour du lieu.") }
        .fullScreenCover(isPresented: $traiter, onDismiss: { dismiss() }) {
            if let p = engine?.project { ProcessingView(project: p) { ok in traiter = false; if ok { ouvrir(p) } } }
        }
    }

    // MARK: Interface

    private func interface(_ e: CaptureEngine) -> some View {
        VStack {
            HStack(alignment: .top) {
                BoutonRond(titre: "Fermer", icone: "xmark") { fermer(e) }.panneau(25).accessibilityIdentifier("fermerScan")
                Spacer()
                VStack(spacing: 10) {
                    HStack(spacing: 22) {
                        Label("\(e.photos)", systemImage: "camera.fill").accessibilityLabel("\(e.photos) photos")
                        Label(unite.surface(e.area), systemImage: "square.dashed")
                        Chrono(debut: e.started, cumul: e.elapsed)
                    }
                    .font(.mesure).foregroundStyle(.white).padding(.horizontal, 22).frame(height: 50).panneau(25)
                    if let g = e.guidance { Conseil(g: g) { openURL(URL(string: UIApplication.openSettingsURLString)!) } }
                    else if e.phase == .preparation || (estExemple && !conseilsVus) { Astuce(preset: e.project.record.info.preset, exemple: estExemple) }
                }
                Spacer()
                MiniCarte(cases: e.map, position: e.position, cap: e.heading).frame(width: 150, height: 150).panneau(22)
            }
            Spacer()
            HStack(alignment: .bottom) {
                Legende(actif: $hachures)
                Spacer()
                commandes(e)
                Spacer()
                Button { terminer() } label: { Label("Terminer", systemImage: "checkmark") }
                    .buttonStyle(GrosBouton()).disabled(e.photos == e.firstID || e.phase == .enregistrement).accessibilityIdentifier("terminerScan")
                    .frame(width: 230, alignment: .trailing)
            }
        }
        .padding(22)
        .overlay { if e.phase == .enregistrement { ProgressView("Enregistrement du scan…").tint(.white).foregroundStyle(.white).controlSize(.large).padding(34).panneau(24) } }
    }

    private func commandes(_ e: CaptureEngine) -> some View {
        HStack(spacing: 20) {
            if RoomSupport.available && !estExemple && e.project.record.info.preset != .jardin {
                Button { e.pause(); arreterPlan = false; plan = true } label: {
                    VStack(spacing: 4) { Image(systemName: "square.split.bottomrightquarter").font(.title3); Text("Plan").font(.caption.weight(.semibold)) }.foregroundStyle(.white).frame(width: 68, height: 68).panneau(34)
                }.buttonStyle(.plain).accessibilityLabel("Relever le plan de la pièce")
            }
            Button { e.phase == .scan ? pause(e) : demarrer(e) } label: {
                ZStack {
                    Circle().fill(.white.opacity(0.18)); Circle().strokeBorder(.white, lineWidth: 5)
                    RoundedRectangle(cornerRadius: e.phase == .scan ? 9 : 34, style: .continuous).fill(e.phase == .scan ? Color.red : Theme.ocreClair)
                        .frame(width: e.phase == .scan ? 34 : 66, height: e.phase == .scan ? 34 : 66)
                        .animation(.spring(duration: 0.3), value: e.phase)
                }.frame(width: 86, height: 86)
            }
            .buttonStyle(.plain).disabled(e.phase == .enregistrement || e.phase == .attente)
            .accessibilityLabel(e.phase == .scan ? "Mettre en pause" : "Démarrer le scan").accessibilityIdentifier("declencheur")
        }
    }

    private func releve(_ e: CaptureEngine) -> some View {
        ZStack(alignment: .bottom) {
            RoomScanView(session: e.session, stop: $arreterPlan) { r in
                if let r { e.project.record.info.rooms.append(r.transformed(by: e.project.record.frame)); e.project.save() }
                plan = false
                e.resumeAfterRoom()
            }.ignoresSafeArea()
            VStack(spacing: 14) {
                Text("Suivez les murs de la pièce, sans passer dans une autre. Validez quand le plan est complet.").font(.callout.weight(.medium)).foregroundStyle(.white).padding(.horizontal, 20).padding(.vertical, 12).panneau(24)
                Button("Valider le plan") { arreterPlan = true }.buttonStyle(GrosBouton()).disabled(arreterPlan)
            }.padding(30)
        }
    }

    // MARK: Déroulement

    private func preparer() async {
        guard engine == nil, erreur == nil else { return }
        if case .exemple(let p) = mode {
            do {
                let f = try await Task.detached(priority: .userInitiated) { try DemoFeed(project: p) }.value
                let e = CaptureEngine(project: p)
                e.simulate(phase: .preparation)
                demo = f; engine = e
                if let i = ProcessInfo.processInfo.arguments.firstIndex(of: "-scanA"), let v = Float(ProcessInfo.processInfo.arguments[i + 1]) { await simuler(e, f, jusqua: v) }
            } catch { erreur = "L'exemple n'a pas pu être chargé." }
            return
        }
        guard CaptureSupport.available else { erreur = "Cet iPad n'a pas de scanner LiDAR. Il faut un iPad Pro de 2020 ou plus récent."; return }
        guard await AVCaptureDevice.requestAccess(for: .video) else { erreur = "Moellon a besoin de la caméra pour scanner. Autorisez-la dans Réglages › Moellon."; return }
        do {
            switch mode {
            case .nouveau(let nom, let preset):
                let e = CaptureEngine(project: try library.create(name: nom, preset: preset)); engine = e; e.prepare(continuing: false)
            case .continuer(let p):
                let e = CaptureEngine(project: p); engine = e; e.prepare(continuing: true)
            case .exemple: break
            }
        } catch { erreur = "Le dossier du scan n'a pas pu être créé. Vérifiez l'espace libre de l'iPad." }
    }
    private func demarrer(_ e: CaptureEngine) {
        conseilsVus = true
        if estExemple { e.simulate(phase: .scan); if let d = demo { Task { await simuler(e, d, jusqua: 1) } } } else { e.start() }
    }
    private func pause(_ e: CaptureEngine) { if estExemple { e.simulate(phase: .pause) } else { e.pause() } }

    /// Déroule le parcours d'exemple image par image.
    private func simuler(_ e: CaptureEngine, _ d: DemoFeed, jusqua fin: Float) async {
        let rapide = fin < 1
        let chunk = d.chunk()
        if rapide { e.simulate(phase: .scan); conseilsVus = true }
        let n = d.source.frames.count
        while d.progress < fin, e.phase == .scan, !Task.isCancelled {
            let i = min(n - 1, Int(d.progress * Float(n - 1) + 0.5))
            if i >= e.photos, let z = d.source.depth(i) { e.simulate(d.source.frames[i], depth: z, chunk: chunk) }
            d.progress = min(1, d.progress + (rapide ? 0.4 / Float(n) : 1 / Float(n) / 30))
            e.simulate(pose: d.pose)
            if !rapide { try? await Task.sleep(for: .milliseconds(16)) } else if i % 6 == 0 { await Task.yield() }
        }
        if d.progress >= 1 { e.simulate(phase: .pause) }
    }

    private func terminer() {
        guard let e = engine else { return }
        if estExemple { e.simulate(phase: .termine); ouvrir(e.project); dismiss(); return }
        Task { if await e.finish() { library.touch(e.project); traiter = true } else { tropCourt = true } }
    }
    private func fermer(_ e: CaptureEngine) {
        if estExemple { e.simulate(phase: .termine); dismiss(); return }
        if e.photos == e.firstID { abandonner() } else { e.pause(); quitter = true }
    }
    private func abandonner() {
        if let e = engine, !estExemple {
            if case .nouveau = mode { e.stop(); library.delete(e.project) } else { e.discardAdditions(from: e.firstID) }
        }
        dismiss()
    }
}

/// Bref liseré clair à chaque photo.
private struct Eclair: View {
    let n: Int
    @State private var o = 0.0
    @Environment(\.accessibilityReduceMotion) private var calme
    var body: some View {
        Rectangle().strokeBorder(Theme.ocreClair, lineWidth: 5).opacity(o).ignoresSafeArea().allowsHitTesting(false)
            .onChange(of: n) { guard !calme else { return }; o = 0.85; withAnimation(.easeOut(duration: 0.35)) { o = 0 } }
            .accessibilityHidden(true)
    }
}

private struct Chrono: View {
    let debut: Date?, cumul: TimeInterval
    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { t in
            let s = Int(cumul + (debut.map { max(0, t.date.timeIntervalSince($0)) } ?? 0))
            Label(String(format: "%d:%02d", s / 60, s % 60), systemImage: "clock")
        }
    }
}

private struct Conseil: View {
    let g: Guidance
    let reglages: () -> Void
    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: g.icone).font(.title3).foregroundStyle(Theme.ocreClair)
            Text(g.texte).font(.headline).foregroundStyle(.white)
            if g == .cameraRefusee { Button("Réglages", action: reglages).buttonStyle(.bordered) }
        }
        .padding(.horizontal, 22).padding(.vertical, 14).panneau(26)
        .transition(.opacity)
        .accessibilityElement(children: .combine)
        .onAppear { UIAccessibility.post(notification: .announcement, argument: String(localized: g.texte)) }
    }
}

private struct Astuce: View {
    let preset: ScanPreset, exemple: Bool
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if exemple { Text("Démonstration").font(.headline); Text("Touchez le bouton pour voir un scan se dérouler. Les hachures disparaissent à mesure que les surfaces sont relevées.") }
            else {
                Text("Avant de commencer").font(.headline)
                switch preset {
                case .interieur: Text("Tenez l'iPad à hauteur de poitrine. Longez les murs, puis passez au centre en visant le sol et le plafond.")
                case .facade: Text("Faites le tour à 3 m des murs, puis un second tour en visant le haut. Revenez à votre point de départ.")
                case .jardin: Text("Marchez en allers-retours espacés de 2 m, iPad incliné vers le sol. Terminez par le tour des arbres et clôtures.")
                }
            }
        }
        .font(.callout).foregroundStyle(.white).frame(maxWidth: 420, alignment: .leading).padding(20).panneau(24)
    }
}

private struct Legende: View {
    @Binding var actif: Bool
    var body: some View {
        Button { actif.toggle() } label: {
            HStack(spacing: 12) {
                Canvas { g, s in
                    for x in stride(from: -s.height, to: s.width, by: 7) { var p = Path(); p.move(to: CGPoint(x: x, y: s.height)); p.addLine(to: CGPoint(x: x + s.height, y: 0)); g.stroke(p, with: .color(Theme.ocreClair), lineWidth: 2) }
                }
                .frame(width: 30, height: 30).background(.black.opacity(0.35)).clipShape(RoundedRectangle(cornerRadius: 7)).opacity(actif ? 1 : 0.35)
                Text("Hachuré : reste à scanner").font(.subheadline.weight(.medium)).foregroundStyle(.white)
            }
            .padding(.horizontal, 16).frame(height: 50).panneau(25)
        }
        .buttonStyle(.plain).frame(width: 260, alignment: .leading)
        .accessibilityLabel("Afficher les zones à scanner").accessibilityAddTraits(actif ? .isSelected : [])
    }
}

/// Surfaces couvertes, vues de dessus, avec la position de l'iPad.
struct MiniCarte: View {
    let cases: [SIMD2<Int32>]
    let position: V3
    let cap: Float
    var body: some View {
        Canvas { g, s in
            var lo = SIMD2<Float>(position.x - 3, position.z - 3), hi = SIMD2<Float>(position.x + 3, position.z + 3)
            for c in cases { let p = SIMD2(Float(c.x), Float(c.y)) * 0.2; lo = simd_min(lo, p); hi = simd_max(hi, p + SIMD2(0.2, 0.2)) }
            let e = max(hi.x - lo.x, hi.y - lo.y) * 1.08, k = Float(min(s.width, s.height)) / e, c = (lo + hi) / 2
            func pt(_ p: SIMD2<Float>) -> CGPoint { CGPoint(x: CGFloat((p.x - c.x) * k) + s.width / 2, y: CGFloat((p.y - c.y) * k) + s.height / 2) }
            var path = Path()
            let t = CGFloat(0.2 * k) + 0.4
            for q in cases { path.addRect(CGRect(origin: pt(SIMD2(Float(q.x), Float(q.y)) * 0.2), size: CGSize(width: t, height: t))) }
            g.fill(path, with: .color(.white.opacity(0.72)))
            let p = pt(SIMD2(position.x, position.z))
            g.translateBy(x: p.x, y: p.y); g.rotate(by: .radians(Double(cap)))
            var f = Path(); f.move(to: CGPoint(x: 0, y: -10)); f.addLine(to: CGPoint(x: 7, y: 8)); f.addLine(to: CGPoint(x: 0, y: 4)); f.addLine(to: CGPoint(x: -7, y: 8)); f.closeSubpath()
            g.stroke(f, with: .color(Theme.nuit), style: StrokeStyle(lineWidth: 3, lineJoin: .round)); g.fill(f, with: .color(Theme.ocreClair))
        }
        .padding(12)
        .accessibilityElement().accessibilityLabel("Carte des zones couvertes")
    }
}
