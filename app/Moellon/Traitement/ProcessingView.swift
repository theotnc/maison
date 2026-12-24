import SwiftUI
import MoellonCore

/// Choix de la qualité, puis avancement du traitement.
struct ProcessingView: View {
    @Environment(Library.self) private var library
    let project: Project
    /// Vrai si le traitement a abouti.
    let fini: (Bool) -> Void
    @State private var p = Processor()
    @State private var qualite = ScanQuality.standard
    @State private var completer = false
    @State private var arret = false

    var body: some View {
        VStack(spacing: 28) {
            switch p.etat {
            case .attente: choix
            case .enCours: avancement
            case .fini: fin
            case .echec(let m): echec(m)
            }
        }
        .frame(maxWidth: 620).padding(32)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Theme.fond)
        .interactiveDismissDisabled(p.etat == .enCours)
        .onAppear { qualite = project.record.quality; completer = project.record.info.preset == .facade && Photogrammetry.available }
    }

    private var choix: some View {
        VStack(alignment: .leading, spacing: 24) {
            VStack(alignment: .leading, spacing: 6) {
                Text("Créer le modèle").font(.largeTitle.bold())
                Text("\(project.record.frameCount) photos, environ \(Unite.courante.surface(project.record.coveredArea)) couverts.").foregroundStyle(.secondary)
            }
            VStack(spacing: 10) {
                ForEach(ScanQuality.allCases, id: \.self) { q in
                    Button { qualite = q } label: {
                        HStack(spacing: 14) {
                            Image(systemName: qualite == q ? "largecircle.fill.circle" : "circle").font(.title2).foregroundStyle(qualite == q ? Theme.ocre : .secondary)
                            VStack(alignment: .leading, spacing: 2) { Text(q.titre).font(.headline); Text(detail(q)).font(.subheadline).foregroundStyle(.secondary) }
                            Spacer()
                        }
                        .padding(16).background(Theme.carte, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
                        .overlay(RoundedRectangle(cornerRadius: 16, style: .continuous).strokeBorder(qualite == q ? Theme.ocre : .clear, lineWidth: 2))
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain).accessibilityAddTraits(qualite == q ? .isSelected : [])
                }
            }
            if Photogrammetry.available {
                Toggle(isOn: $completer) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("Compléter toiture et étages par les photos").font(.headline)
                        Text("Au-delà de 5 m, le LiDAR ne voit plus. La photogrammétrie prend le relais. Plus long, expérimental.").font(.subheadline).foregroundStyle(.secondary)
                    }
                }.tint(Theme.ocre)
            }
            HStack {
                Button("Plus tard") { fini(false) }.buttonStyle(GrosBouton(principal: false))
                Spacer()
                Button("Lancer le traitement") { lancer() }.buttonStyle(GrosBouton()).keyboardShortcut(.defaultAction).accessibilityIdentifier("lancerTraitement")
            }
        }
    }
    private func detail(_ q: ScanQuality) -> LocalizedStringKey {
        switch q {
        case .rapide: "Pour vérifier un scan sur place."
        case .standard: "Le bon réglage dans la plupart des cas."
        case .maximale: "Détail et textures les plus fins. Traitement plus long, fichiers plus lourds."
        }
    }
    private var avancement: some View {
        VStack(spacing: 22) {
            ZStack {
                Circle().stroke(Theme.ocre.opacity(0.18), lineWidth: 14)
                Circle().trim(from: 0, to: p.fraction).stroke(Theme.ocre, style: StrokeStyle(lineWidth: 14, lineCap: .round)).rotationEffect(.degrees(-90))
                    .animation(.easeOut(duration: 0.4), value: p.fraction)
                Text(p.fraction, format: .percent.precision(.fractionLength(0))).font(.system(size: 44, weight: .semibold, design: .rounded)).monospacedDigit()
            }
            .frame(width: 210, height: 210)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("Avancement du traitement").accessibilityValue(Text(p.fraction, format: .percent.precision(.fractionLength(0))))
            Text(p.etape).font(.title3.weight(.semibold))
            Text("Tout se passe sur l'iPad. Gardez Moellon à l'écran.").foregroundStyle(.secondary)
            Button("Arrêter") { p.cancel() }.buttonStyle(GrosBouton(principal: false))
        }
    }
    private var fin: some View {
        VStack(spacing: 18) {
            Image(systemName: "checkmark.circle.fill").font(.system(size: 64)).foregroundStyle(Theme.mousse)
            Text("Modèle prêt").font(.largeTitle.bold())
            if let r = p.remarque { Text(r).multilineTextAlignment(.center).foregroundStyle(.secondary) }
            Button("Ouvrir") { fini(true) }.buttonStyle(GrosBouton()).keyboardShortcut(.defaultAction)
        }
        .task { if p.remarque == nil { try? await Task.sleep(for: .seconds(0.9)); fini(true) } }
    }
    private func echec(_ m: String) -> some View {
        ContentUnavailableView {
            Label("Le traitement n'a pas abouti", systemImage: "exclamationmark.triangle")
        } description: { Text(m) } actions: {
            Button("Réessayer") { lancer() }.buttonStyle(GrosBouton())
            Button("Fermer") { fini(false) }.buttonStyle(GrosBouton(principal: false))
        }
    }
    private func lancer() { Task { if await p.run(project, quality: qualite, photogrammetry: completer) { library.touch(project) } } }
}

struct ReprocessView: View {
    @Environment(\.dismiss) private var dismiss
    let project: Project
    var body: some View { ProcessingView(project: project) { _ in dismiss() } }
}
