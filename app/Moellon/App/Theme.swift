import SwiftUI

/// Palette de l'app : ardoise, calcaire et ocre, les matériaux d'un mur en moellons.
enum Theme {
    static let ocre = Color("Ocre")
    static let ardoise = Color("Ardoise")
    static let calcaire = Color("Calcaire")
    static let fond = Color("Fond")
    static let carte = Color("Carte")
    static let mousse = Color("Mousse")
    /// Fond fixe des écrans immersifs (scan, visionneuse), en clair comme en sombre.
    static let nuit = Color(red: 0.075, green: 0.098, blue: 0.114)
    /// Ocre lisible sur fond sombre.
    static let ocreClair = Color(red: 0.96, green: 0.71, blue: 0.34)

    static let rayon: CGFloat = 18
}

extension Font {
    static let titreScan = Font.system(.title3, design: .default, weight: .semibold)
    static let mesure = Font.system(.callout, design: .rounded, weight: .semibold).monospacedDigit()
}

/// Panneau translucide posé sur la caméra ou le modèle 3D.
struct Panneau: ViewModifier {
    var rayon: CGFloat = Theme.rayon
    @Environment(\.accessibilityReduceTransparency) private var opaque
    func body(content: Content) -> some View {
        content
            .background(opaque ? AnyShapeStyle(Theme.nuit) : AnyShapeStyle(.ultraThinMaterial), in: RoundedRectangle(cornerRadius: rayon, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: rayon, style: .continuous).strokeBorder(.white.opacity(0.12)))
            .environment(\.colorScheme, .dark)
    }
}
extension View {
    /// Feuille en pleine page là où le système le permet.
    @ViewBuilder func grandeFeuille() -> some View { if #available(iOS 18.0, *) { presentationSizing(.page) } else { self } }
    func panneau(_ rayon: CGFloat = Theme.rayon) -> some View { modifier(Panneau(rayon: rayon)) }
}

struct GrosBouton: ButtonStyle {
    var principal = true
    @Environment(\.isEnabled) private var actif
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.headline)
            .padding(.horizontal, 22).frame(minHeight: 50)
            .foregroundStyle(principal ? Color(red: 0.10, green: 0.08, blue: 0.05) : .primary)
            .background(principal ? AnyShapeStyle(Theme.ocreClair) : AnyShapeStyle(.quaternary), in: Capsule())
            .opacity(actif ? (configuration.isPressed ? 0.75 : 1) : 0.4)
            .contentShape(Capsule())
            .hoverEffect(.lift)
    }
}

/// Bouton rond des barres d'outils immersives.
struct BoutonRond: View {
    let titre: LocalizedStringKey
    let icone: String
    var actif = false
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            Image(systemName: icone)
                .font(.system(size: 19, weight: .semibold))
                .frame(width: 50, height: 50)
                .foregroundStyle(actif ? Color(red: 0.10, green: 0.08, blue: 0.05) : .white)
                .background(actif ? AnyShapeStyle(Theme.ocreClair) : AnyShapeStyle(.clear), in: Circle())
                .contentShape(Circle())
        }
        .buttonStyle(.plain)
        .hoverEffect(.highlight)
        .accessibilityLabel(titre)
        .accessibilityAddTraits(actif ? .isSelected : [])
    }
}
