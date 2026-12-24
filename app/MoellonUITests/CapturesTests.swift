import XCTest

/// Parcourt l'app et enregistre les captures destinées à l'App Store.
final class CapturesTests: XCTestCase {
    private var app: XCUIApplication!
    private let dossier = ProcessInfo.processInfo.environment["CAPTURES"]

    override func setUp() {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .landscapeLeft
    }
    private func lancer(_ args: [String] = []) {
        app = XCUIApplication()
        let langue = ProcessInfo.processInfo.environment["LANGUE"] ?? "fr"
        app.launchArguments = ["-essaiUI", "-AppleLanguages", "(\(langue))", "-AppleLocale", langue == "fr" ? "fr_FR" : "en_GB"] + args
        app.launch()
    }
    private func capture(_ nom: String) {
        let s = XCUIScreen.main.screenshot()
        let a = XCTAttachment(screenshot: s); a.name = nom; a.lifetime = .keepAlways; add(a)
        if let d = dossier { try? FileManager.default.createDirectory(atPath: d, withIntermediateDirectories: true); try? s.pngRepresentation.write(to: URL(fileURLWithPath: d).appendingPathComponent(nom + ".png")) }
    }
    private func attendre(_ e: XCUIElement, _ t: TimeInterval = 90) { XCTAssertTrue(e.waitForExistence(timeout: t), "\(e) absent") }

    func test1Bibliotheque() {
        lancer()
        attendre(app.buttons["exemple"]); sleep(2)
        capture("bibliotheque")
        app.buttons["reglages"].tap(); attendre(app.buttons["demonstration"]); sleep(1); capture("reglages")
    }
    func test2Modele() {
        lancer(["-ecran", "modele"])
        attendre(app.buttons["exporter"]); let m = app.descendants(matching: .any)["modele3D"]; attendre(m); sleep(3)
        capture("modele")
        app.buttons["mesurer"].tap()
        m.coordinate(withNormalizedOffset: CGVector(dx: 0.46, dy: 0.50)).tap(); sleep(1)
        m.coordinate(withNormalizedOffset: CGVector(dx: 0.58, dy: 0.60)).tap(); sleep(1)
        capture("mesure")
        app.buttons["mesurer"].tap()
        app.buttons["couper"].tap(); sleep(2); capture("coupe"); app.buttons["couper"].tap()
        app.buttons["rogner"].tap(); sleep(1); capture("rognage"); app.buttons["rogner"].tap()
        app.buttons["visiter"].tap(); sleep(3); capture("visite")
    }
    func test3PlanVideoExport() {
        lancer(["-ecran", "modele"])
        attendre(app.buttons["exporter"]); sleep(2)
        app.buttons["plan"].tap(); sleep(4); capture("plan"); app.buttons.matching(NSPredicate(format: "label IN {'Fermer','Close'}")).firstMatch.tap(); sleep(1)
        app.buttons["video"].tap(); attendre(app.buttons["creerVideo"]); sleep(5); capture("video"); app.buttons.matching(NSPredicate(format: "label IN {'Fermer','Close'}")).firstMatch.tap(); sleep(1)
        app.buttons["exporter"].tap(); attendre(app.buttons["export-claudeCompact"]); sleep(1); capture("export")
        app.buttons["export-claudeCompact"].tap(); attendre(app.descendants(matching: .any)["partager"], 240); capture("export-pret")
    }
    func test4Scan() {
        lancer(["-ecran", "scan", "-scanA", "0.27"])
        attendre(app.buttons["declencheur"], 120); sleep(20); capture("scan")
        app.terminate()
        lancer(["-ecran", "scan", "-scanA", "0.80"])
        attendre(app.buttons["declencheur"], 120); sleep(35); capture("scan-interieur")
    }
}
