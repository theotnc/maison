import SwiftUI
import MoellonCore

/// Accueil : tous les scans, et le bouton pour en commencer un.
struct LibraryView: View {
    @Environment(Library.self) private var library
    @State private var chemin: [Project] = []
    @State private var nouveau = false
    @State private var scan: Lancement?
    @State private var traiter: Project?
    @State private var renommer: Project?
    @State private var nom = ""
    @State private var supprimer: Project?
    @State private var reglages = false
    @State private var recherche = ""
    @AppStorage("unite") private var unite = Unite.courante

    struct Lancement: Identifiable { let id = UUID(); let mode: CaptureView.Mode }

    private var visibles: [Project] { recherche.isEmpty ? library.projects : library.projects.filter { $0.name.localizedCaseInsensitiveContains(recherche) } }

    var body: some View {
        NavigationStack(path: $chemin) {
            ScrollView {
                if !CaptureSupport.available { SansLidar { demonstration() }.padding(.horizontal, 28).padding(.top, 8) }
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 290, maximum: 440), spacing: 22)], spacing: 22) {
                    ForEach(visibles) { p in carte(p) }
                }
                .padding(28)
                if library.loaded && library.projects.isEmpty {
                    ContentUnavailableView("Aucun scan", systemImage: "cube.transparent", description: Text("Touchez « Nouveau scan » pour relever votre première pièce."))
                }
            }
            .background(Theme.fond)
            .navigationTitle("Mes scans")
            .searchable(text: $recherche, prompt: "Rechercher un scan")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) { Button("Réglages et aide", systemImage: "gearshape") { reglages = true }.accessibilityIdentifier("reglages") }
                ToolbarItem(placement: .topBarTrailing) {
                    Button { if CaptureSupport.available { nouveau = true } else { demonstration() } } label: {
                        Label(CaptureSupport.available ? "Nouveau scan" : "Voir une démonstration", systemImage: CaptureSupport.available ? "plus.viewfinder" : "play.fill").labelStyle(.titleAndIcon).font(.headline)
                    }
                    .buttonStyle(.borderedProminent).keyboardShortcut("n").accessibilityIdentifier("nouveauScan")
                }
            }
            .navigationDestination(for: Project.self) { p in ViewerView(project: p).toolbar(.hidden, for: .navigationBar) }
        }
        .sheet(isPresented: $nouveau) { NewScanView { n, p in nouveau = false; scan = Lancement(mode: .nouveau(nom: n, preset: p)) } }
        .sheet(isPresented: $reglages) { SettingsView { reglages = false; demonstration() } }
        .fullScreenCover(item: $scan) { l in CaptureView(mode: l.mode) { p in chemin = [p] } }
        .fullScreenCover(item: $traiter) { p in ProcessingView(project: p) { ok in traiter = nil; if ok { chemin = [p] } } }
        .alert("Renommer", isPresented: Binding(get: { renommer != nil }, set: { if !$0 { renommer = nil } })) {
            TextField("Nom", text: $nom)
            Button("Annuler", role: .cancel) {}
            Button("Enregistrer") { if let p = renommer, !nom.trimmingCharacters(in: .whitespaces).isEmpty { p.record.info.name = nom; library.touch(p) } }
        }
        .confirmationDialog("Supprimer « \(supprimer?.name ?? "") » ?", isPresented: Binding(get: { supprimer != nil }, set: { if !$0 { supprimer = nil } }), titleVisibility: .visible) {
            Button("Supprimer", role: .destructive) { if let p = supprimer { withAnimation { library.delete(p) } } }
        } message: { Text("Les photos, les mesures LiDAR et le modèle seront effacés de cet iPad.") }
        .task { await lancementDeTest() }
    }

    private func carte(_ p: Project) -> some View {
        Button { p.isProcessed ? chemin.append(p) : (traiter = p) } label: { ProjectCard(project: p, unite: unite) }
            .buttonStyle(.plain)
            .hoverEffect(.lift)
            .accessibilityIdentifier(p.record.example ? "exemple" : "scan")
            .contextMenu {
                if !p.record.example { Button("Renommer", systemImage: "pencil") { nom = p.name; renommer = p } }
                if p.canContinue && CaptureSupport.available { Button("Continuer le scan", systemImage: "plus.viewfinder") { scan = Lancement(mode: .continuer(p)) } }
                Button("Supprimer", systemImage: "trash", role: .destructive) { supprimer = p }
            }
    }
    private func demonstration() {
        Task {
            if !library.hasExample { await library.restoreExample() }
            if let e = library.projects.first(where: { $0.record.example }) { scan = Lancement(mode: .exemple(e)) }
        }
    }
    /// Ouvre directement un écran donné : tests d'interface et captures pour l'App Store.
    private func lancementDeTest() async {
        let a = ProcessInfo.processInfo.arguments
        guard Launch.isTest, let i = a.firstIndex(of: "-ecran"), i + 1 < a.count else { return }
        while !library.loaded { try? await Task.sleep(for: .milliseconds(50)) }
        switch a[i + 1] {
        case "scan": demonstration()
        case "modele": if let e = library.projects.first(where: { $0.record.example }) { chemin = [e] }
        default: break
        }
    }
}

struct ProjectCard: View {
    let project: Project
    let unite: Unite
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Thumbnail(url: project.folder.thumbnail, version: project.record.modified)
                .aspectRatio(4 / 3, contentMode: .fit)
                .overlay(alignment: .topLeading) {
                    if !project.isProcessed { Label("À traiter", systemImage: "hourglass").font(.caption.weight(.semibold)).padding(.horizontal, 10).padding(.vertical, 6).background(.regularMaterial, in: Capsule()).padding(12) }
                }
            VStack(alignment: .leading, spacing: 5) {
                Text(project.name).font(.titreScan).lineLimit(1)
                HStack(spacing: 14) {
                    Label { Text(project.record.info.preset.titre) } icon: { Image(systemName: project.record.info.preset.icone) }
                    if let a = project.record.info.levels.first?.area, a > 3 { Text(unite.surface(a)) }
                    Spacer(minLength: 0)
                    Text(project.record.info.date, format: .dateTime.day().month(.abbreviated).year())
                }
                .font(.subheadline).foregroundStyle(.secondary).lineLimit(1)
            }
            .padding(16)
        }
        .background(Theme.carte)
        .clipShape(RoundedRectangle(cornerRadius: Theme.rayon, style: .continuous))
        .shadow(color: .black.opacity(0.07), radius: 10, y: 4)
        .contentShape(RoundedRectangle(cornerRadius: Theme.rayon, style: .continuous))
        .accessibilityElement(children: .combine)
    }
}

struct Thumbnail: View {
    let url: URL
    var version: Date
    @State private var image: UIImage?
    var body: some View {
        Theme.calcaire
            .overlay { if let image { Image(uiImage: image).resizable().scaledToFill() } else { Image(systemName: "cube.transparent").font(.system(size: 40)).foregroundStyle(.secondary) } }
            .clipped()
            .task(id: version) {
                let u = url
                image = await Task.detached { UIImage(contentsOfFile: u.path)?.preparingForDisplay() }.value
            }
    }
}

/// Bandeau des iPad sans LiDAR.
private struct SansLidar: View {
    let demo: () -> Void
    var body: some View {
        HStack(spacing: 18) {
            Image(systemName: "sensor.tag.radiowaves.forward").font(.title).foregroundStyle(Theme.ocre).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 3) {
                Text("Cet iPad n'a pas de scanner LiDAR").font(.headline)
                Text("Pour scanner, il faut un iPad Pro de 2020 ou plus récent. Ici, vous pouvez ouvrir l'exemple, mesurer et tester les exports.").font(.subheadline).foregroundStyle(.secondary)
            }
            Spacer()
        }
        .padding(18).background(Theme.carte, in: RoundedRectangle(cornerRadius: Theme.rayon, style: .continuous))
    }
}

/// Choix du type de lieu avant de scanner.
struct NewScanView: View {
    @Environment(Library.self) private var library
    @Environment(\.dismiss) private var dismiss
    let lancer: (String, ScanPreset) -> Void
    @State private var preset = ScanPreset.interieur
    @State private var nom = ""
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 26) {
                    VStack(spacing: 12) {
                        ForEach(ScanPreset.allCases, id: \.self) { p in
                            Button { preset = p } label: {
                                HStack(spacing: 18) {
                                    Image(systemName: p.icone).font(.title2).frame(width: 54, height: 54).foregroundStyle(preset == p ? .white : Theme.ocre)
                                        .background(preset == p ? AnyShapeStyle(Theme.ocre) : AnyShapeStyle(Theme.ocre.opacity(0.14)), in: RoundedRectangle(cornerRadius: 14, style: .continuous))
                                    VStack(alignment: .leading, spacing: 3) { Text(p.titre).font(.headline); Text(p.detail).font(.subheadline).foregroundStyle(.secondary) }
                                    Spacer()
                                    if preset == p { Image(systemName: "checkmark").font(.headline).foregroundStyle(Theme.ocre) }
                                }
                                .padding(16).background(Theme.carte, in: RoundedRectangle(cornerRadius: 18, style: .continuous)).contentShape(Rectangle())
                            }.buttonStyle(.plain).accessibilityAddTraits(preset == p ? .isSelected : [])
                        }
                    }
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Nom du scan").font(.headline)
                        TextField(library.suggestedName(preset), text: $nom).textFieldStyle(.plain).font(.title3).padding(16).background(Theme.carte, in: RoundedRectangle(cornerRadius: 14, style: .continuous)).submitLabel(.done)
                    }
                    if Device.freeSpace < 3_000_000_000 { Label("Moins de 3 Go libres : le scan risque d'être interrompu.", systemImage: "exclamationmark.triangle.fill").font(.subheadline).foregroundStyle(Theme.ocre) }
                }.padding(28)
            }
            .background(Theme.fond)
            .navigationTitle("Nouveau scan").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Annuler") { dismiss() } } }
            .safeAreaInset(edge: .bottom) {
                Button { let n = nom.trimmingCharacters(in: .whitespaces); lancer(n.isEmpty ? library.suggestedName(preset) : n, preset) } label: { Text("Ouvrir la caméra").frame(maxWidth: .infinity) }
                    .buttonStyle(GrosBouton()).padding(.horizontal, 28).padding(.vertical, 16).background(.bar)
            }
        }
    }
}
