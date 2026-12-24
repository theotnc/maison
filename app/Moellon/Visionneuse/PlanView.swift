import SwiftUI
import MoellonCore

/// Plans cotés des niveaux du scan.
struct PlanView: View {
    @Environment(\.dismiss) private var dismiss
    let project: Project
    let scene: ModelScene?
    @State private var plans: [(name: String, plan: FloorPlan, level: Level?)] = []
    @State private var charge = false
    @State private var choisi = 0
    @State private var zoom: CGFloat = 1
    @State private var zoomBase: CGFloat = 1
    @State private var decalage = CGSize.zero
    @State private var decalageBase = CGSize.zero
    @AppStorage("unite") private var unite = Unite.courante

    var body: some View {
        NavigationStack {
            Group {
                if !charge { ProgressView("Calcul des coupes…").controlSize(.large) }
                else if plans.isEmpty { ContentUnavailableView("Pas de plan", systemImage: "square.split.bottomrightquarter", description: Text("Aucun mur n'a été trouvé à 1,10 m du sol.")) }
                else { dessin }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(Color.white)
            .environment(\.colorScheme, .light)
            .navigationTitle("Plan").navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Fermer") { dismiss() } }
                if plans.count > 1 {
                    ToolbarItem(placement: .principal) {
                        Picker("Niveau", selection: $choisi) { ForEach(plans.indices, id: \.self) { i in Text("Niveau \(i)").tag(i) } }.pickerStyle(.segmented)
                    }
                }
            }
        }
        .grandeFeuille()
        .task {
            let m = scene?.model, crop = project.record.crop, info = project.info
            plans = await Task.detached(priority: .userInitiated) {
                guard var m else { return [] }
                if let c = crop { m = m.cropped(to: c) }
                return PlanBuilder.plans(m, rooms: info.rooms, title: info.name, levels: info.levels)
            }.value
            charge = true
        }
        .onChange(of: choisi) { zoom = 1; zoomBase = 1; decalage = .zero; decalageBase = .zero }
    }

    private var dessin: some View {
        let e = plans[min(choisi, plans.count - 1)]
        return VStack(spacing: 0) {
            Canvas { g, s in dessiner(e.plan, &g, s) }
                .contentShape(Rectangle())
                .gesture(MagnifyGesture().onChanged { zoom = max(0.6, min(12, zoomBase * $0.magnification)) }.onEnded { _ in zoomBase = zoom })
                .simultaneousGesture(DragGesture().onChanged { decalage = CGSize(width: decalageBase.width + $0.translation.width, height: decalageBase.height + $0.translation.height) }.onEnded { _ in decalageBase = decalage })
                .onTapGesture(count: 2) { withAnimation { zoom = 1; zoomBase = 1; decalage = .zero; decalageBase = .zero } }
                .accessibilityLabel("Plan du niveau \(choisi)")
            HStack(spacing: 28) {
                if let l = e.level {
                    chiffre("Surface intérieure", unite.surface(l.area))
                    if let h = l.ceiling { chiffre("Hauteur sous plafond", unite.longueur(h)) }
                }
                let relevees = e.plan.rooms.compactMap(\.area)
                if !relevees.isEmpty { chiffre("Pièces relevées", relevees.map { unite.surface($0) }.joined(separator: " · ")) }
                Spacer()
                Text("Exportez en SVG ou DXF depuis « Exporter ».").font(.footnote).foregroundStyle(.secondary)
            }
            .padding(20).background(Color(white: 0.96))
        }
    }
    private func chiffre(_ t: LocalizedStringKey, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) { Text(t).font(.caption).foregroundStyle(.secondary); Text(v).font(.title3.weight(.semibold)).monospacedDigit() }.accessibilityElement(children: .combine)
    }

    private func dessiner(_ p: FloorPlan, _ g: inout GraphicsContext, _ s: CGSize) {
        let (lo, hi) = p.bounds
        let w = CGFloat(hi.x - lo.x), h = CGFloat(hi.y - lo.y)
        let k = min((s.width - 100) / w, (s.height - 100) / h) * zoom
        let c = CGPoint(x: CGFloat(lo.x + hi.x) / 2, y: CGFloat(lo.y + hi.y) / 2)
        func pt(_ v: V2) -> CGPoint { CGPoint(x: (CGFloat(v.x) - c.x) * k + s.width / 2 + decalage.width, y: (CGFloat(v.y) - c.y) * k + s.height / 2 + decalage.height) }
        let encre = Color(red: 0.10, green: 0.13, blue: 0.15), cote = Color(red: 0.68, green: 0.31, blue: 0.12)
        var grille = Path()
        for x in Int(lo.x.rounded(.down)) - 1...Int(hi.x.rounded(.up)) + 1 { grille.move(to: pt(V2(Float(x), lo.y - 1))); grille.addLine(to: pt(V2(Float(x), hi.y + 1))) }
        for y in Int(lo.y.rounded(.down)) - 1...Int(hi.y.rounded(.up)) + 1 { grille.move(to: pt(V2(lo.x - 1, Float(y)))); grille.addLine(to: pt(V2(hi.x + 1, Float(y)))) }
        g.stroke(grille, with: .color(encre.opacity(0.07)), lineWidth: 1)
        var coupe = Path()
        for l in p.section where l.count > 1 { coupe.addLines(l.map(pt)) }
        g.stroke(coupe, with: .color(encre), style: StrokeStyle(lineWidth: 2, lineCap: .round, lineJoin: .round))
        for r in p.rooms {
            for i in r.items {
                var o = g; let q = pt(V2(i.center.x, i.center.z)); o.translateBy(x: q.x, y: q.y); o.rotate(by: .radians(-Double(i.yaw)))
                let b = CGRect(x: -CGFloat(i.size.x) * k / 2, y: -CGFloat(i.size.z) * k / 2, width: CGFloat(i.size.x) * k, height: CGFloat(i.size.z) * k)
                o.fill(Path(roundedRect: b, cornerRadius: 3), with: .color(encre.opacity(0.06))); o.stroke(Path(roundedRect: b, cornerRadius: 3), with: .color(encre.opacity(0.35)))
                if b.width > 46 { g.draw(Text(i.name).font(.caption2).foregroundStyle(encre.opacity(0.7)), at: q) }
            }
            for w in r.walls {
                var l = Path(); l.move(to: pt(w.a)); l.addLine(to: pt(w.b))
                g.stroke(l, with: .color(encre), style: StrokeStyle(lineWidth: max(3, 0.08 * k), lineCap: .square))
            }
            for o in r.openings {
                var l = Path(); l.move(to: pt(o.a)); l.addLine(to: pt(o.b))
                g.stroke(l, with: .color(.white), style: StrokeStyle(lineWidth: max(3, 0.08 * k) + 1))
                g.stroke(l, with: .color(o.kind == .fenetre ? Color(red: 0.24, green: 0.52, blue: 0.70) : cote), style: StrokeStyle(lineWidth: 2.5, dash: o.kind == .ouverture ? [5, 4] : []))
            }
            let milieu = r.walls.isEmpty ? V2(0, 0) : r.walls.reduce(V2(0, 0)) { $0 + $1.a + $1.b } / Float(2 * r.walls.count)
            for w in r.walls {
                let d = w.b - w.a, len = length(d)
                guard CGFloat(len) * k > 60 else { continue }
                var n = V2(-d.y, d.x) / len; if dot2(n, milieu - (w.a + w.b) / 2) > 0 { n = -n }
                let q = pt((w.a + w.b) / 2 - n * 0.28)
                var o = g; o.translateBy(x: q.x, y: q.y)
                var a = atan2(Double(d.y), Double(d.x)); if a > .pi / 2 + 0.01 { a -= .pi } else if a <= -.pi / 2 + 0.01 { a += .pi }
                o.rotate(by: .radians(a))
                o.draw(Text(unite.longueur(len)).font(.system(size: 13, weight: .semibold, design: .rounded)).foregroundStyle(cote), at: .zero)
            }
            if let a = r.area, !r.walls.isEmpty { g.draw(Text(unite.surface(a)).font(.title3.weight(.semibold)).foregroundStyle(encre), at: pt(milieu)) }
        }
        // Échelle graphique d'un mètre.
        let y = s.height - 26; var e = Path(); e.move(to: CGPoint(x: 28, y: y - 5)); e.addLine(to: CGPoint(x: 28, y: y)); e.addLine(to: CGPoint(x: 28 + k, y: y)); e.addLine(to: CGPoint(x: 28 + k, y: y - 5))
        g.stroke(e, with: .color(encre), lineWidth: 1.5)
        g.draw(Text("1 m").font(.caption).foregroundStyle(encre), at: CGPoint(x: 28 + k / 2, y: y - 12))
    }
}
private func dot2(_ a: V2, _ b: V2) -> Float { a.x * b.x + a.y * b.y }

/// Fiche d'un scan : chiffres, repères, notes.
struct DetailsView: View {
    @Environment(Library.self) private var library
    @Environment(\.dismiss) private var dismiss
    @Bindable var project: Project
    let change: () -> Void
    @AppStorage("unite") private var unite = Unite.courante
    @State private var taille: Int64?

    var body: some View {
        let r = project.record
        NavigationStack {
            Form {
                Section("Lieu") {
                    LabeledContent("Type") { Text(r.info.preset.titre) }
                    LabeledContent("Date", value: r.info.date.formatted(date: .long, time: .shortened))
                    ForEach(Array(r.info.levels.enumerated()), id: \.offset) { i, l in
                        LabeledContent("Niveau \(i)", value: [unite.surface(l.area), l.ceiling.map { unite.longueur($0) }].compactMap { $0 }.joined(separator: " · "))
                    }
                    if let n = r.info.northAzimuth { LabeledContent("Orientation", value: "\(Int(n.rounded()))° (\(ScanInfo.cardinal(n)))") }
                }
                if let p = r.info.report {
                    Section("Modèle") {
                        LabeledContent("Photos utilisées", value: p.framesUsed.formatted())
                        LabeledContent("Triangles", value: p.triangles.formatted())
                        LabeledContent("Surface photographiée", value: p.texturedFraction.formatted(.percent.precision(.fractionLength(0))))
                        if let t = taille { LabeledContent("Place occupée", value: t.formatted(.byteCount(style: .file))) }
                    }
                }
                Section("Notes pour Claude et vos exports") {
                    TextField("Contexte, contraintes, projets…", text: Binding(get: { project.record.info.notes }, set: { project.record.info.notes = $0 }), axis: .vertical).lineLimit(3...8)
                }
                Section("Mesures et notes") {
                    if r.info.annotations.isEmpty { Text("Aucun repère. Utilisez les outils Mesurer et Poser une note.").foregroundStyle(.secondary) }
                    ForEach($project.record.info.annotations) { $a in
                        HStack {
                            Image(systemName: a.kind == .mesure ? "ruler" : "text.bubble").foregroundStyle(Theme.ocre)
                            TextField(a.kind == .mesure ? "Nommer cette mesure" : "Texte de la note", text: $a.text)
                            if let d = a.distance { Text(unite.longueur(d)).font(.mesure) }
                        }
                    }
                    .onDelete { project.record.info.annotations.remove(atOffsets: $0) }
                }
            }
            .navigationTitle(project.name).navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Terminer") { dismiss() } }; ToolbarItem(placement: .topBarLeading) { EditButton() } }
        }
        .task { let p = project; taille = await Task.detached { p.size() }.value }
        .onDisappear { library.touch(project); change() }
    }
}
