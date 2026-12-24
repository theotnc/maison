import SwiftUI
import MoellonCore

struct SettingsView: View {
    @Environment(Library.self) private var library
    @Environment(\.dismiss) private var dismiss
    let demonstration: () -> Void
    @AppStorage("unite") private var unite = Unite.courante
    @State private var poids: Int64 = 0

    private static let site = URL(string: "https://theotnc.github.io/maison/app/")!

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    NavigationLink { HelpView() } label: { Label("Réussir un scan", systemImage: "lightbulb") }
                    NavigationLink { ClaudeHelpView() } label: { Label("Travailler avec Claude", systemImage: "sparkles") }
                    Button { demonstration() } label: { Label("Voir une démonstration du scan", systemImage: "play.circle") }.accessibilityIdentifier("demonstration")
                    if !library.hasExample { Button { Task { await library.restoreExample() } } label: { Label("Remettre la maison d'exemple", systemImage: "house") } }
                }
                Section("Mesures") {
                    Picker("Unités", selection: $unite) { Text("Mètres").tag(Unite.metrique); Text("Pieds et pouces").tag(Unite.imperial) }
                }
                Section {
                    LabeledContent("Fichiers exportés", value: poids.formatted(.byteCount(style: .file, spellsOutZero: false)))
                    Button("Effacer les fichiers exportés", role: .destructive) { try? FileManager.default.removeItem(at: ExportService.directory); poids = 0 }.disabled(poids == 0)
                } header: { Text("Stockage") } footer: { Text("Vos scans ne sont pas touchés. Les exports se retrouvent aussi dans Fichiers › Moellon.") }
                Section {
                    Link(destination: Self.site.appendingPathComponent("confidentialite.html")) { Label("Confidentialité", systemImage: "hand.raised") }
                    Link(destination: Self.site.appendingPathComponent("assistance.html")) { Label("Assistance", systemImage: "questionmark.circle") }
                } footer: {
                    Text("Moellon ne collecte rien : ni compte, ni publicité, ni mesure d'audience. Vos scans restent sur cet iPad tant que vous ne les partagez pas.\n\nVersion \(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                }
            }
            .navigationTitle("Réglages et aide").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Terminer") { dismiss() } } }
        }
        .task {
            poids = await Task.detached {
                guard let e = FileManager.default.enumerator(at: ExportService.directory, includingPropertiesForKeys: [.fileSizeKey]) else { return 0 }
                var n: Int64 = 0
                while let u = e.nextObject() as? URL { n += Int64((try? u.resourceValues(forKeys: [.fileSizeKey]))?.fileSize ?? 0) }
                return n
            }.value
        }
    }
}

private struct Etape: View {
    let icone: String, titre: LocalizedStringKey, texte: LocalizedStringKey
    var body: some View {
        HStack(alignment: .top, spacing: 18) {
            Image(systemName: icone).font(.title2).foregroundStyle(Theme.ocre).frame(width: 40).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 4) { Text(titre).font(.headline); Text(texte).foregroundStyle(.secondary) }
        }.accessibilityElement(children: .combine)
    }
}

struct HelpView: View {
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 28) {
                Etape(icone: "tortoise.fill", titre: "Allez lentement", texte: "Un pas par seconde. Le contour s'illumine à chaque photo : si rien ne se passe, c'est que vous êtes immobile ou trop rapide.")
                Etape(icone: "square.dashed", titre: "Effacez les hachures", texte: "Tout ce qui est hachuré n'a pas encore été photographié de près. La carte en haut à droite montre les zones couvertes vues du ciel.")
                Etape(icone: "ruler", titre: "Restez entre 1 et 4 m", texte: "Le LiDAR porte à 5 m. Pour une toiture ou un étage, reculez et photographiez-les aussi : la photogrammétrie les ajoute au traitement.")
                Etape(icone: "arrow.triangle.capsulepath", titre: "Refermez la boucle", texte: "Revenez à votre point de départ avant de terminer. L'iPad corrige alors les petites erreurs accumulées.")
                Etape(icone: "sun.max.fill", titre: "Choisissez la lumière", texte: "Dehors, un ciel couvert donne les plus belles textures. Dedans, ouvrez les volets et allumez tout.")
                Etape(icone: "rectangle.on.rectangle.slash", titre: "Vitres et miroirs", texte: "Le laser les traverse ou s'y perd. Leur surface sera absente ou fausse : c'est normal, les photos restent bonnes.")
                Etape(icone: "square.split.2x2", titre: "Découpez les grands lieux", texte: "Un scan par étage et un pour le jardin. Au-delà de quinze minutes, l'iPad chauffe et le suivi perd en précision.")
            }.padding(28).frame(maxWidth: 720, alignment: .leading).frame(maxWidth: .infinity)
        }
        .background(Theme.fond).navigationTitle("Réussir un scan").navigationBarTitleDisplayMode(.inline)
    }
}

struct ClaudeHelpView: View {
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 28) {
                Etape(icone: "1.circle.fill", titre: "Écrivez votre demande", texte: "Dans « Exporter », décrivez ce que vous voulez : un réaménagement, un devis de surfaces, une page 3D, un plan à refaire.")
                Etape(icone: "2.circle.fill", titre: "Créez le Pack Claude", texte: "Le compact tient dans une conversation. Le complet convient à Claude Code, en ajoutant le dossier à votre projet.")
                Etape(icone: "3.circle.fill", titre: "Envoyez le fichier ZIP", texte: "Joignez-le à votre message. Claude y trouve votre demande, les dimensions, les plans et des photos reliées aux points du modèle.")
                Etape(icone: "text.bubble.fill", titre: "Annotez avant d'exporter", texte: "Vos mesures et vos notes sont transmises avec leur position exacte. Une note « mur à abattre » vaut mieux qu'une longue explication.")
                Text("Moellon n'envoie rien tout seul et n'est pas édité par Anthropic. Claude est une marque d'Anthropic.").font(.footnote).foregroundStyle(.secondary)
            }.padding(28).frame(maxWidth: 720, alignment: .leading).frame(maxWidth: .infinity)
        }
        .background(Theme.fond).navigationTitle("Travailler avec Claude").navigationBarTitleDisplayMode(.inline)
    }
}

/// Premier lancement : ce que fait l'app, en un écran.
struct WelcomeView: View {
    let suite: () -> Void
    var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 34) {
                    Image("Marque").resizable().scaledToFit().frame(width: 104, height: 104).clipShape(RoundedRectangle(cornerRadius: 24, style: .continuous)).accessibilityHidden(true)
                    VStack(alignment: .leading, spacing: 10) {
                        Text("Votre maison en 3D, à l'échelle").font(.system(size: 44, weight: .bold)).fixedSize(horizontal: false, vertical: true)
                        Text("Marchez, Moellon relève. Vous obtenez un modèle photo-réaliste aux bonnes dimensions.").font(.title3).foregroundStyle(.secondary)
                    }
                    Etape(icone: "viewfinder", titre: "Scannez la maison et le jardin", texte: "Le LiDAR mesure, la caméra photographie. L'écran montre en direct ce qui reste à relever.")
                    Etape(icone: "ruler", titre: "Mesurez, coupez, annotez", texte: "Plan coté de chaque niveau, distances au doigt, notes accrochées aux murs.")
                    Etape(icone: "square.and.arrow.up", titre: "Exportez partout", texte: "FBX, OBJ, GLB, USDZ, vidéo, plans SVG et DXF, et un dossier prêt pour Claude.")
                    Etape(icone: "lock.fill", titre: "Tout reste chez vous", texte: "Le calcul se fait sur l'iPad. Aucun compte, aucune donnée envoyée.")
                }
                .padding(48).frame(maxWidth: 680, alignment: .leading).frame(maxWidth: .infinity)
            }
            Button(action: suite) { Text("Commencer").frame(maxWidth: 360) }.buttonStyle(GrosBouton()).keyboardShortcut(.defaultAction).padding(24).accessibilityIdentifier("commencer")
        }
        .background(Theme.fond)
    }
}
