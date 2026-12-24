// swift-tools-version:5.10
import PackageDescription

let package = Package(
    name: "MoellonCore",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "MoellonCore", targets: ["MoellonCore"]),
    ],
    targets: [
        .target(name: "MoellonCore"),
        // Scène de démonstration et outil de vérification : non inclus dans l'app.
        .target(name: "MoellonDemo", dependencies: ["MoellonCore"]),
        .executableTarget(name: "moellon-cli", dependencies: ["MoellonCore", "MoellonDemo"]),
        .testTarget(name: "MoellonCoreTests", dependencies: ["MoellonCore", "MoellonDemo"]),
    ]
)
