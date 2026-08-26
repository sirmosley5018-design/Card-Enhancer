import SwiftUI

struct RootView: View {
    var body: some View {
        TabView {
            NavigationStack {
                EnhanceView()
            }
            .tabItem {
                Label("Enhance", systemImage: "sparkles.rectangle.stack")
            }

            NavigationStack {
                SettingsView()
            }
            .tabItem {
                Label("Settings", systemImage: "gearshape")
            }
        }
    }
}
