import Foundation
import MoellonCore

/// Mise en forme des longueurs et surfaces, dans le système choisi.
enum Unite: String, CaseIterable, Identifiable {
    case metrique, imperial
    var id: String { rawValue }
    static var courante: Unite {
        if let s = UserDefaults.standard.string(forKey: "unite"), let u = Unite(rawValue: s) { return u }
        return Locale.current.measurementSystem == .us ? .imperial : .metrique
    }
    func longueur(_ m: Float) -> String {
        switch self {
        case .metrique:
            return m < 1 ? "\(Double(m * 100).formatted(.number.precision(.fractionLength(m < 0.1 ? 1 : 0)))) cm" : "\(Double(m).formatted(.number.precision(.fractionLength(2)))) m"
        case .imperial:
            let pouces = Double(m) / 0.0254, pieds = Int(pouces / 12)
            let reste = (pouces - Double(pieds) * 12).formatted(.number.precision(.fractionLength(1)))
            return pieds > 0 ? "\(pieds)′ \(reste)″" : "\(reste)″"
        }
    }
    func surface(_ m2: Float) -> String {
        switch self {
        case .metrique: return "\(Double(m2).formatted(.number.precision(.fractionLength(m2 < 20 ? 1 : 0)))) m²"
        case .imperial: return "\((Double(m2) * 10.7639).formatted(.number.precision(.fractionLength(0)))) ft²"
        }
    }
}

extension ScanPreset {
    var titre: LocalizedStringResource {
        switch self { case .interieur: "Intérieur"; case .facade: "Maison et abords"; case .jardin: "Jardin et terrain" }
    }
    var detail: LocalizedStringResource {
        switch self {
        case .interieur: "Pièces, couloirs, escaliers. Détail fin et plan coté."
        case .facade: "Façades, terrasse, dépendances. Toiture complétée par les photos."
        case .jardin: "Allées, massifs, clôtures, dénivelés. Grandes surfaces."
        }
    }
    var icone: String {
        switch self { case .interieur: "sofa.fill"; case .facade: "house.fill"; case .jardin: "tree.fill" }
    }
}
extension ScanQuality {
    var titre: LocalizedStringResource {
        switch self { case .rapide: "Rapide"; case .standard: "Standard"; case .maximale: "Maximale" }
    }
}
extension MoellonCore.Category {
    var titre: LocalizedStringResource {
        switch self {
        case .autre: "Autre"; case .mur: "Murs"; case .sol: "Sols"; case .plafond: "Plafonds"; case .table: "Tables"; case .siege: "Sièges"
        case .fenetre: "Fenêtres"; case .porte: "Portes"; case .terrain: "Terrain"; case .vegetation: "Végétation"; case .toiture: "Toiture"
        }
    }
}
