import SwiftUI

@main
struct MoellonApp: App {
    @State private var library = Library()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(library)
                .tint(Theme.ocre)
        }
    }
}

struct RootView: View {
    @Environment(Library.self) private var library
    @AppStorage("accueilVu") private var welcomeSeen = false

    var body: some View {
        LibraryView()
            .fullScreenCover(isPresented: Binding(get: { !welcomeSeen && !Launch.isTest }, set: { if !$0 { welcomeSeen = true } })) {
                WelcomeView { welcomeSeen = true }
            }
            .task { await library.load() }
    }
}

/// Options de lancement utilisées par les tests d'interface et les captures d'écran.
enum Launch {
    static let isTest = ProcessInfo.processInfo.arguments.contains("-essaiUI")
}
