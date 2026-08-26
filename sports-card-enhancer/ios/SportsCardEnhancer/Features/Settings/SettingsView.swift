import SwiftUI

struct SettingsView: View {
    @Environment(AppSettings.self) private var settings

    var body: some View {
        @Bindable var settings = settings

        Form {
            Section("Enhancement API") {
                TextField("https://enhancer.example.com", text: $settings.baseURLText)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .keyboardType(.URL)
            } footer: {
                Text("Use HTTPS for a deployed private backend. 127.0.0.1 works only with a local simulator service.")
            }

            Section("Model policy") {
                Label("Listing mode never heals defects", systemImage: "checkmark.shield")
                Label("Restoration Preview is explicitly separate", systemImage: "wand.and.stars")
            }
        }
        .navigationTitle("Settings")
    }
}
