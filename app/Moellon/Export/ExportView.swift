import SwiftUI
import MoellonCore

struct ExportView: View {
    @Environment(\.dismiss) private var dismiss
    let project: Project
    @State private var service = ExportService()
    @State private var resultat: Resultat?
    @State private var erreur: String?
    @AppStorage("consigneClaude") private var consigne = ""
    @FocusState private var saisie: Bool

    struct Resultat: Identifiable, Equatable { let id = UUID(); let url: URL; let taille: Int64; let kind: ExportKind }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 30) {
                    claude
                    groupe("Modèle 3D", [.fbx, .obj, .glb, .usdz, .ply])
                    groupe("Plans et données", [.plans, .dataset])
                    Text("Les modèles sont en mètres, à l'échelle réelle, sol à zéro et murs alignés sur les axes. Chaque type de surface est un objet séparé.").font(.footnote).foregroundStyle(.secondary)
                }.padding(28)
            }
            .background(Theme.fond)
            .navigationTitle("Exporter").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Fermer") { service.cancel(); dismiss() } } }
            .safeAreaInset(edge: .bottom) { bas }
            .alert("L'export a échoué", isPresented: Binding(get: { erreur != nil }, set: { if !$0 { erreur = nil } })) { Button("Fermer", role: .cancel) {} } message: { Text(erreur ?? "") }
        }
    }

    private var claude: some View {
        VStack(alignment: .leading, spacing: 14) {
            Label("Travailler avec Claude", systemImage: "sparkles").font(.title3.bold())
            Text("Un dossier que Claude sait lire seul : dimensions, plans, vues cotées, photos reliées aux points du modèle et outils de mesure.").foregroundStyle(.secondary)
            TextField("Votre demande, par exemple : « Propose un aménagement de la terrasse, budget 5 000 € »", text: $consigne, axis: .vertical)
                .lineLimit(2...5).focused($saisie).padding(14).background(Theme.fond, in: RoundedRectangle(cornerRadius: 12, style: .continuous)).accessibilityIdentifier("consigne")
            HStack(spacing: 14) { bouton(.claudeCompact); bouton(.claudeComplet) }
        }
        .padding(20).background(Theme.carte, in: RoundedRectangle(cornerRadius: Theme.rayon, style: .continuous))
    }
    private func groupe(_ t: LocalizedStringKey, _ k: [ExportKind]) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(t).font(.title3.bold())
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 250), spacing: 14)], spacing: 14) { ForEach(k) { bouton($0) } }
        }
    }
    private func bouton(_ k: ExportKind) -> some View {
        Button { saisie = false; lancer(k) } label: {
            VStack(alignment: .leading, spacing: 7) {
                HStack {
                    Image(systemName: k.icone).foregroundStyle(Theme.ocre)
                    Text(k.titre).font(.headline)
                    Spacer()
                    if service.enCours == k { ProgressView() }
                }
                Text(k.detail).font(.subheadline).foregroundStyle(.secondary).multilineTextAlignment(.leading)
                Spacer(minLength: 0)
            }
            .padding(16).frame(maxWidth: .infinity, minHeight: 116, alignment: .topLeading)
            .background(k == .claudeCompact || k == .claudeComplet ? AnyShapeStyle(Theme.fond) : AnyShapeStyle(Theme.carte), in: RoundedRectangle(cornerRadius: 16, style: .continuous))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain).hoverEffect(.highlight).disabled(service.enCours != nil).accessibilityIdentifier("export-\(k.rawValue)")
    }

    @ViewBuilder private var bas: some View {
        if service.enCours != nil {
            HStack(spacing: 16) {
                ProgressView(value: service.fraction) { Text("Préparation du fichier…").font(.subheadline) }
                Button("Arrêter") { service.cancel() }
            }.padding(20).background(.bar)
        } else if let r = resultat {
            HStack(spacing: 16) {
                Image(systemName: "checkmark.circle.fill").font(.title2).foregroundStyle(Theme.mousse)
                VStack(alignment: .leading, spacing: 2) {
                    Text(r.url.lastPathComponent).font(.headline).lineLimit(1).truncationMode(.middle)
                    Text("\(r.taille.formatted(.byteCount(style: .file))) · aussi dans Fichiers › Moellon › Exports").font(.subheadline).foregroundStyle(.secondary)
                }
                Spacer()
                ShareLink(item: r.url) { Label("Partager", systemImage: "square.and.arrow.up") }.buttonStyle(GrosBouton()).accessibilityIdentifier("partager")
            }.padding(20).background(.bar)
        }
    }

    private func lancer(_ k: ExportKind) {
        resultat = nil
        Task {
            do {
                let u = try await service.run(k, project: project, consigne: consigne.trimmingCharacters(in: .whitespacesAndNewlines))
                let n = (try? FileManager.default.attributesOfItem(atPath: u.path)[.size] as? NSNumber)?.int64Value ?? 0
                withAnimation { resultat = Resultat(url: u, taille: n, kind: k) }
                UIAccessibility.post(notification: .announcement, argument: String(localized: "Fichier prêt"))
            } catch is Annulation {} catch { erreur = error.localizedDescription }
        }
    }
}
