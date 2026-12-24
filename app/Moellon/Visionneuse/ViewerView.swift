import SwiftUI
import MoellonCore

/// Écran principal d'un scan traité : modèle 3D, outils, plan, export.
struct ViewerView: View {
    @Environment(Library.self) private var library
    @Environment(\.dismiss) private var dismiss
    let project: Project
    @State private var c = ViewerController()
    @State private var echec: LocalizedStringKey?
    @State private var sheet: Feuille?
    @State private var reprise = false
    @State private var note: NoteEnCours?
    @State private var coupe: Double = 1
    @State private var couper = false
    @State private var afficherReperes = true
    @AppStorage("unite") private var unite = Unite.courante

    enum Feuille: String, Identifiable { case export, plan, video, details, retraiter; var id: String { rawValue } }
    struct NoteEnCours: Identifiable { let id = UUID(); var point: V3; var texte = "" }

    var body: some View {
        ZStack {
            Theme.nuit.ignoresSafeArea()
            if c.scene != nil { MetalView(controller: c).ignoresSafeArea() }
            if c.scene != nil && afficherReperes { AnnotationsOverlay(c: c, annotations: project.info.annotations, unite: unite).allowsHitTesting(false).ignoresSafeArea() }
            if c.scene == nil && echec == nil {
                ProgressView("Chargement du modèle…").tint(.white).foregroundStyle(.white).controlSize(.large)
            }
            if let e = echec { ContentUnavailableView("Modèle illisible", systemImage: "exclamationmark.triangle", description: Text(e)).foregroundStyle(.white) }
            VStack(spacing: 0) {
                barreHaute
                Spacer()
                if c.tool == .rognage { CropPanel(c: c, project: project) { finRognage($0) } }
                else if c.tool == .nord { NorthPanel(project: project) { c.tool = .aucun; library.touch(project) } }
                else if couper { SlicePanel(valeur: $coupe, hauteur: hauteurCoupe, unite: unite) { couper = false; coupe = 1 } }
                aide
            }
            .padding(.horizontal, 20).padding(.vertical, 12)
            HStack { Spacer(); outils }.padding(.trailing, 20)
        }
        .environment(\.colorScheme, .dark)
        .persistentSystemOverlays(.hidden)
        .task(id: project.modelVersion) { await charger() }
        .onChange(of: coupe) { appliquerCoupe() }
        .onChange(of: couper) { appliquerCoupe() }
        .sheet(item: $sheet) { f in feuille(f) }
        .fullScreenCover(isPresented: $reprise, onDismiss: { if !project.isProcessed { dismiss() } }) { CaptureView(mode: .continuer(project)) }
        .alert("Nouvelle note", isPresented: Binding(get: { note != nil }, set: { if !$0 { note = nil } })) {
            TextField("Ce qu'il faut retenir ici", text: Binding(get: { note?.texte ?? "" }, set: { note?.texte = $0 }))
            Button("Annuler", role: .cancel) { note = nil }
            Button("Ajouter") { if let n = note { ajouter(Annotation(kind: .note, points: [n.point], text: n.texte)) }; note = nil }
        }
    }

    // MARK: Barres

    private var barreHaute: some View {
        HStack(spacing: 12) {
            Button { dismiss() } label: { Label("Mes scans", systemImage: "chevron.left").font(.headline) }
                .buttonStyle(.plain).padding(.horizontal, 16).frame(height: 50).panneau(25)
            Text(project.name).font(.headline).lineLimit(1).padding(.horizontal, 18).frame(height: 50).panneau(25)
            Spacer()
            Picker("Affichage", selection: Binding(get: { c.options.mode }, set: { c.options.mode = $0 })) {
                Text("Photo").tag(RenderOptions.Mode.photo)
                Text("Relief").tag(RenderOptions.Mode.relief)
                Text("Nature").tag(RenderOptions.Mode.nature)
            }
            .pickerStyle(.segmented).frame(width: 270).padding(7).frame(height: 50).panneau(25)
            Button { sheet = .export } label: { Label("Exporter", systemImage: "square.and.arrow.up") }
                .buttonStyle(GrosBouton())
                .accessibilityIdentifier("exporter")
        }
    }

    private var outils: some View {
        VStack(spacing: 4) {
            BoutonRond(titre: "Mesurer", icone: "ruler", actif: c.tool == .mesure) { basculer(.mesure) }.accessibilityIdentifier("mesurer")
            BoutonRond(titre: "Poser une note", icone: "text.bubble", actif: c.tool == .note) { basculer(.note) }
            BoutonRond(titre: "Rogner", icone: "cube.transparent", actif: c.tool == .rognage) { basculer(.rognage) }.accessibilityIdentifier("rogner")
            BoutonRond(titre: "Couper en hauteur", icone: "square.split.1x2", actif: couper) { c.tool = .aucun; couper.toggle(); coupe = couper ? 0.45 : 1 }.accessibilityIdentifier("couper")
            Divider().frame(width: 34)
            BoutonRond(titre: "Visiter à hauteur d'yeux", icone: "figure.walk", actif: c.camera.walking) { c.camera.walking ? c.leaveWalk() : c.walk() }.accessibilityIdentifier("visiter")
            Menu {
                Button("Vue d'ensemble", systemImage: "cube") { c.go(.ensemble) }
                Button("Vue de dessus", systemImage: "square.grid.3x3") { c.go(.dessus) }
                Button("Face avant", systemImage: "arrow.up") { c.go(.avant) }
                Button("Face arrière", systemImage: "arrow.down") { c.go(.arriere) }
                Button("Côté gauche", systemImage: "arrow.right") { c.go(.gauche) }
                Button("Côté droit", systemImage: "arrow.left") { c.go(.droite) }
                Divider()
                Toggle("Fil de fer", systemImage: "grid", isOn: Binding(get: { c.options.wire }, set: { c.options.wire = $0 }))
                Toggle("Grille au sol", systemImage: "squareshape.split.3x3", isOn: Binding(get: { c.options.grid }, set: { c.options.grid = $0 }))
                Toggle("Mesures et notes", systemImage: "mappin.and.ellipse", isOn: $afficherReperes)
            } label: { Image(systemName: "viewfinder").font(.system(size: 19, weight: .semibold)).foregroundStyle(.white).frame(width: 50, height: 50).contentShape(Circle()) }
                .accessibilityLabel("Points de vue et affichage")
            Divider().frame(width: 34)
            BoutonRond(titre: "Plan coté", icone: "square.split.bottomrightquarter") { sheet = .plan }.accessibilityIdentifier("plan")
            BoutonRond(titre: "Créer une vidéo", icone: "film") { sheet = .video }.accessibilityIdentifier("video")
            Menu {
                Button("Détails et repères", systemImage: "info.circle") { sheet = .details }
                Button("Régler le nord", systemImage: "location.north.line") { basculer(.nord) }
                if !project.record.example {
                    Button("Retraiter…", systemImage: "arrow.triangle.2.circlepath") { sheet = .retraiter }
                    if project.canContinue && CaptureSupport.available { Button("Continuer le scan", systemImage: "plus.viewfinder") { reprise = true } }
                }
            } label: { Image(systemName: "ellipsis").font(.system(size: 19, weight: .semibold)).foregroundStyle(.white).frame(width: 50, height: 50).contentShape(Circle()) }
                .accessibilityLabel("Autres actions")
        }
        .padding(6).panneau(31)
    }

    @ViewBuilder private var aide: some View {
        let t: LocalizedStringKey? = switch c.tool {
        case .mesure: c.pending == nil ? "Touchez le premier point." : "Touchez le second point."
        case .note: "Touchez l'endroit à annoter."
        default: c.camera.walking ? "Glissez pour regarder, touchez deux fois un endroit pour y aller." : nil
        }
        if let t { Text(t).font(.callout.weight(.medium)).padding(.horizontal, 18).padding(.vertical, 11).panneau(22).padding(.top, 10) }
    }

    @ViewBuilder private func feuille(_ f: Feuille) -> some View {
        switch f {
        case .export: ExportView(project: project).grandeFeuille()
        case .plan: PlanView(project: project, scene: c.scene)
        case .video: if let s = c.scene { VideoView(project: project, scene: s).grandeFeuille() }
        case .details: DetailsView(project: project) { c.redraw() }
        case .retraiter: ReprocessView(project: project)
        }
    }

    // MARK: Actions

    private func charger() async {
        guard project.isProcessed else { dismiss(); return }
        let u = project.folder.model
        do {
            let s = try await Task.detached(priority: .userInitiated) { try ModelScene.load(u) }.value
            c.options.clip = project.record.crop
            c.show(s)
            c.onPoint = { t, p in point(t, p) }
        } catch { echec = "Le fichier du modèle est absent ou abîmé. Relancez le traitement depuis la bibliothèque." }
    }
    private func basculer(_ t: ViewerTool) { couper = false; c.tool = c.tool == t ? .aucun : t; if c.tool != .rognage { c.options.clip = project.record.crop } }
    private func point(_ t: ViewerTool, _ p: V3) {
        switch t {
        case .mesure:
            if let a = c.pending { ajouter(Annotation(kind: .mesure, points: [a, p], text: "")); c.pending = nil } else { c.pending = p }
        case .note: note = NoteEnCours(point: p)
        default: break
        }
    }
    private func ajouter(_ a: Annotation) { project.record.info.annotations.append(a); library.touch(project); c.redraw() }
    private var hauteurCoupe: Float { let b = c.scene?.bounds ?? Bounds(min: V3(0, 0, 0), max: V3(0, 1, 0)); return b.min.y + b.size.y * Float(coupe) }
    private func appliquerCoupe() {
        guard let b = c.scene?.bounds else { return }
        var r = project.record.crop ?? Bounds(min: b.min - V3(0.1, 0.1, 0.1), max: b.max + V3(0.1, 0.1, 0.1))
        if couper { r.max.y = min(r.max.y, hauteurCoupe); c.options.clip = r } else { c.options.clip = project.record.crop }
    }
    private func finRognage(_ b: Bounds?) {
        project.record.crop = b; library.touch(project)
        c.options.clip = b; c.tool = .aucun
    }
}

/// Mesures et notes dessinées par-dessus le modèle.
struct AnnotationsOverlay: View {
    let c: ViewerController
    let annotations: [Annotation]
    let unite: Unite
    var body: some View {
        let tick = c.tick
        // Les positions se calculent avec la taille du calque lui-même : elles sont justes dès le premier affichage.
        Canvas { g, taille in
            _ = tick
            for a in annotations { dessiner(a, taille, &g) }
            if let p = c.pending, let s = c.screen(p, taille) { point(s, &g) }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text("\(annotations.count) repères sur le modèle"))
    }
    private func point(_ s: CGPoint, _ g: inout GraphicsContext) {
        g.fill(Path(ellipseIn: CGRect(x: s.x - 7, y: s.y - 7, width: 14, height: 14)), with: .color(.white))
        g.fill(Path(ellipseIn: CGRect(x: s.x - 4.5, y: s.y - 4.5, width: 9, height: 9)), with: .color(Theme.ocreClair))
    }
    private func dessiner(_ a: Annotation, _ taille: CGSize, _ g: inout GraphicsContext) {
        guard a.points.allSatisfy({ c.options.clip?.contains($0) ?? true }) else { return }
        let pts = a.points.map { c.screen($0, taille) }
        guard !pts.contains(nil) else { return }
        let s = pts.compactMap { $0 }
        let mid = a.points.reduce(V3(0, 0, 0), +) / Float(a.points.count)
        let cache = c.hidden(mid)
        if cache && c.camera.walking { return }      // en visite, seuls les repères visibles comptent
        g.opacity = cache ? 0.35 : 1
        if s.count == 2 {
            var p = Path(); p.move(to: s[0]); p.addLine(to: s[1])
            g.stroke(p, with: .color(.black.opacity(0.45)), style: StrokeStyle(lineWidth: 5, lineCap: .round))
            g.stroke(p, with: .color(Theme.ocreClair), style: StrokeStyle(lineWidth: 2.5, lineCap: .round))
        }
        for q in s { point(q, &g) }
        var label = a.text
        if let d = a.distance { label = unite.longueur(d) + (a.text.isEmpty ? "" : "  \(a.text)") }
        guard !label.isEmpty else { return }
        let t = g.resolve(Text(label).font(.mesure).foregroundStyle(.white)), z = t.measure(in: CGSize(width: 260, height: 100))
        let o = CGPoint(x: s.map(\.x).reduce(0, +) / CGFloat(s.count), y: s.map(\.y).reduce(0, +) / CGFloat(s.count) - 26)
        let r = CGRect(x: o.x - z.width / 2 - 10, y: o.y - z.height / 2 - 6, width: z.width + 20, height: z.height + 12)
        g.fill(Path(roundedRect: r, cornerRadius: r.height / 2), with: .color(Theme.nuit.opacity(0.86)))
        g.stroke(Path(roundedRect: r, cornerRadius: r.height / 2), with: .color(.white.opacity(0.18)))
        g.draw(t, at: o)
    }
}

struct SlicePanel: View {
    @Binding var valeur: Double
    let hauteur: Float
    let unite: Unite
    let fermer: () -> Void
    var body: some View {
        HStack(spacing: 16) {
            Image(systemName: "square.split.1x2").accessibilityHidden(true)
            Slider(value: $valeur, in: 0.02...1) { Text("Hauteur de coupe") }.frame(maxWidth: 420)
            Text(unite.longueur(hauteur)).font(.mesure).frame(width: 84, alignment: .trailing)
            Button("Terminer", action: fermer).font(.headline).buttonStyle(.plain)
        }
        .padding(.horizontal, 22).frame(height: 62).panneau(31)
    }
}

/// Rognage : six curseurs, un par face de la boîte. Rien n'est effacé, on peut revenir en arrière.
struct CropPanel: View {
    let c: ViewerController
    let project: Project
    let terminer: (Bounds?) -> Void
    @State private var bas = SIMD3<Double>(0, 0, 0)
    @State private var haut = SIMD3<Double>(1, 1, 1)

    private var total: Bounds { c.scene?.bounds ?? Bounds(min: V3(0, 0, 0), max: V3(1, 1, 1)) }
    private var boite: Bounds {
        let b = total, s = b.size
        return Bounds(min: b.min + V3(Float(bas.x), Float(bas.y), Float(bas.z)) * s - V3(0.01, 0.01, 0.01), max: b.min + V3(Float(haut.x), Float(haut.y), Float(haut.z)) * s + V3(0.01, 0.01, 0.01))
    }
    var body: some View {
        VStack(spacing: 14) {
            HStack(spacing: 28) {
                axe("Gauche – droite", 0); axe("Avant – arrière", 2); axe("Bas – haut", 1)
            }
            HStack {
                Text("Le rognage s'applique à l'affichage et aux exports. Le scan complet est conservé.").font(.footnote).foregroundStyle(.secondary)
                Spacer()
                Button("Tout garder") { terminer(nil) }.buttonStyle(GrosBouton(principal: false))
                Button("Rogner") { terminer(boite) }.buttonStyle(GrosBouton()).accessibilityIdentifier("validerRognage")
            }
        }
        .padding(20).frame(maxWidth: 900).panneau(26)
        .onAppear {
            guard let k = project.record.crop else { return }
            let b = total, s = b.size
            for a in 0..<3 { bas[a] = Double(max(0, min(1, (k.min[a] - b.min[a]) / s[a]))); haut[a] = Double(max(0, min(1, (k.max[a] - b.min[a]) / s[a]))) }
        }
        .onChange(of: bas) { c.options.clip = boite }
        .onChange(of: haut) { c.options.clip = boite }
    }
    private func axe(_ t: LocalizedStringKey, _ a: Int) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(t).font(.subheadline.weight(.semibold))
            Slider(value: Binding(get: { bas[a] }, set: { bas[a] = min($0, haut[a] - 0.02) }), in: 0...1) { Text(t) }
            Slider(value: Binding(get: { haut[a] }, set: { haut[a] = max($0, bas[a] + 0.02) }), in: 0...1) { Text(t) }
        }
    }
}

struct NorthPanel: View {
    let project: Project
    let terminer: () -> Void
    var body: some View {
        let a = Binding<Double>(get: { Double(project.record.info.northAzimuth ?? 0) }, set: { project.record.info.northAzimuth = Float($0) })
        HStack(spacing: 18) {
            Image(systemName: "location.north.line.fill").rotationEffect(.degrees(-a.wrappedValue)).foregroundStyle(Theme.ocreClair).font(.title2).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 2) {
                Text("Nord").font(.headline)
                Text("Direction de l'arrière du modèle sur la boussole.").font(.footnote).foregroundStyle(.secondary)
            }
            Slider(value: a, in: 0...359, step: 1) { Text("Nord") }.frame(maxWidth: 320)
            Text("\(Int(a.wrappedValue))°").font(.mesure).frame(width: 52, alignment: .trailing)
            Button("Terminer", action: terminer).font(.headline).buttonStyle(.plain)
        }
        .padding(.horizontal, 22).padding(.vertical, 12).panneau(28)
    }
}
