import SwiftUI
import AVKit
import MoellonCore

struct VideoView: View {
    @Environment(\.dismiss) private var dismiss
    let project: Project
    let scene: ModelScene
    @State private var s = VideoSettings()
    @State private var apercus: [CGImage] = []
    @State private var fraction: Double?
    @State private var fichier: URL?
    @State private var lecteur: AVPlayer?
    @State private var erreur: String?
    @State private var progression: Progression?

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 24) {
                    ecran
                    Picker("Parcours", selection: $s.style) { Text("Orbite").tag(CameraPath.Style.orbite); Text("Survol").tag(CameraPath.Style.survol); Text("Visite").tag(CameraPath.Style.visite) }
                        .pickerStyle(.segmented)
                    Text(detail).font(.subheadline).foregroundStyle(.secondary)
                    Grid(alignment: .leading, horizontalSpacing: 24, verticalSpacing: 18) {
                        ligne("Format") { Picker("Format", selection: $s.format) { Text("Paysage 16:9").tag(VideoSettings.Format.paysage); Text("Portrait 9:16").tag(VideoSettings.Format.portrait); Text("Carré 1:1").tag(VideoSettings.Format.carre) } }
                        ligne("Définition") { Picker("Définition", selection: $s.definition) { Text("Full HD").tag(VideoSettings.Definition.hd); Text("4K").tag(VideoSettings.Definition.ultra) } }
                        ligne("Images par seconde") { Picker("Images par seconde", selection: $s.ips) { Text("30").tag(30); Text("60").tag(60) } }
                        ligne("Rendu") { Picker("Rendu", selection: $s.mode) { Text("Photo").tag(RenderOptions.Mode.photo); Text("Relief").tag(RenderOptions.Mode.relief); Text("Nature").tag(RenderOptions.Mode.nature) } }
                        ligne("Fond") { Picker("Fond", selection: $s.fondClair) { Text("Sombre").tag(false); Text("Clair").tag(true) } }
                    }
                    .pickerStyle(.segmented)
                    HStack { Text("Durée"); Slider(value: $s.duree, in: 5...60, step: 5) { Text("Durée") }; Text("\(Int(s.duree)) s").font(.mesure).frame(width: 52, alignment: .trailing) }
                }.padding(28)
            }
            .background(Theme.fond)
            .navigationTitle("Vidéo").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Fermer") { progression?.cancel(); dismiss() } } }
            .safeAreaInset(edge: .bottom) { bas }
            .task(id: s) { await apercevoir() }
            .onChange(of: s) { fichier = nil; lecteur = nil }
            .alert("La vidéo n'a pas pu être créée", isPresented: Binding(get: { erreur != nil }, set: { if !$0 { erreur = nil } })) { Button("Fermer", role: .cancel) {} } message: { Text(erreur ?? "") }
        }
        .interactiveDismissDisabled(fraction != nil)
    }
    private func ligne<V: View>(_ t: LocalizedStringKey, @ViewBuilder _ v: () -> V) -> some View { GridRow { Text(t).gridColumnAlignment(.leading); v() } }
    private var detail: LocalizedStringKey {
        switch s.style {
        case .orbite: "Un tour complet autour du modèle, en boucle."
        case .survol: "Descente en spirale, de la vue aérienne à la façade."
        case .visite: "Reprend le chemin que vous avez suivi en scannant, lissé."
        }
    }
    private var ecran: some View {
        let z = s.size
        return ZStack {
            RoundedRectangle(cornerRadius: 16, style: .continuous).fill(Theme.nuit)
            if let l = lecteur { VideoPlayer(player: l) }
            else if apercus.isEmpty { ProgressView().tint(.white) }
            else {
                TimelineView(.periodic(from: .now, by: s.duree / 24)) { t in
                    let i = Int(t.date.timeIntervalSinceReferenceDate / (s.duree / 24)) % apercus.count
                    Image(decorative: apercus[i], scale: 1).resizable().scaledToFit()
                }
            }
        }
        .aspectRatio(CGFloat(z.width) / CGFloat(z.height), contentMode: .fit).frame(maxHeight: 380).frame(maxWidth: .infinity)
        .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
        .accessibilityElement().accessibilityLabel("Aperçu de la vidéo")
    }
    @ViewBuilder private var bas: some View {
        HStack(spacing: 16) {
            if let f = fraction {
                ProgressView(value: f) { Text("Calcul de la vidéo : \(Int(f * 100)) %").font(.subheadline) }
                Button("Arrêter") { progression?.cancel() }
            } else if let u = fichier {
                Label("Vidéo prête", systemImage: "checkmark.circle.fill").font(.headline).foregroundStyle(Theme.mousse)
                Spacer()
                ShareLink(item: u) { Label("Partager", systemImage: "square.and.arrow.up") }.buttonStyle(GrosBouton()).accessibilityIdentifier("partagerVideo")
            } else {
                Spacer()
                Button { creer() } label: { Label("Créer la vidéo", systemImage: "film") }.buttonStyle(GrosBouton()).disabled(apercus.isEmpty).accessibilityIdentifier("creerVideo")
            }
        }.padding(20).background(.bar)
    }

    private func apercevoir() async {
        let s = s, scene = scene, crop = project.record.crop, frames = project.source().frames
        try? await Task.sleep(for: .milliseconds(150))
        guard !Task.isCancelled else { return }
        let l = await Task.detached(priority: .userInitiated) { () -> [CGImage] in
            guard let (p, fov) = VideoExporter.path(s, scene: scene, crop: crop, frames: frames), let r = try? ModelRenderer() else { return [] }
            var o = RenderOptions(); o.mode = s.mode; o.clip = crop; o.grid = s.style != .visite && !s.fondClair; o.background = s.background
            let z = s.size, k = 640 / Double(max(z.width, z.height))
            return (0..<24).compactMap { i in try? r.snapshot(scene, o, pose: p.pose(at: Float(i) / 24), fovY: fov, width: Int(Double(z.width) * k), height: Int(Double(z.height) * k)) }
        }.value
        if !Task.isCancelled { apercus = l; if l.isEmpty, s.style == .visite { self.s.style = .orbite } }
    }
    private func creer() {
        let s = s, scene = scene, crop = project.record.crop, frames = project.source().frames
        let u = ExportService.directory.appendingPathComponent("\(Exporter.slug(project.name))-\(s.style.rawValue).mp4")
        let p = Progression { f, _ in DispatchQueue.main.async { if fraction != nil { fraction = f } } }
        progression = p; fraction = 0
        UIApplication.shared.isIdleTimerDisabled = true
        Task {
            do {
                try await Task.detached(priority: .userInitiated) { try await VideoExporter.write(s, scene: scene, crop: crop, frames: frames, to: u, progress: p) }.value
                fichier = u; lecteur = AVPlayer(url: u); lecteur?.play()
            } catch is Annulation {} catch { erreur = error.localizedDescription }
            fraction = nil
            UIApplication.shared.isIdleTimerDisabled = false
        }
    }
}
