import Foundation
import Observation

@Observable
final class AppSettings {
    private static let baseURLKey = "sports-card-enhancer.base-url"

    var baseURLText: String {
        didSet { UserDefaults.standard.set(baseURLText, forKey: Self.baseURLKey) }
    }

    init() {
        self.baseURLText = UserDefaults.standard.string(forKey: Self.baseURLKey)
            ?? "http://127.0.0.1:8000"
    }

    var baseURL: URL? {
        URL(string: baseURLText.trimmingCharacters(in: .whitespacesAndNewlines))
    }
}
