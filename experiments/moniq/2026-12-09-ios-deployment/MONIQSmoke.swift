import SwiftUI

@main
struct MONIQSmokeApp: App {
    var body: some Scene {
        WindowGroup {
            VStack(alignment: .leading, spacing: 12) {
                Text("MONIQ deployment check")
                    .font(.title.bold())
                    .accessibilityAddTraits(.isHeader)
                Text("App launched")
                    .font(.headline)
                Text("This build checks that a development app can launch on the phone.")
                    .foregroundStyle(.secondary)
            }
            .padding(24)
        }
    }
}
