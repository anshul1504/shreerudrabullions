import Foundation
import Observation

/// Mandatory update: the server answers 426 when this build is below the admin's minimum.
@MainActor
@Observable
final class UpdateGate {
    static let shared = UpdateGate()

    struct Required: Equatable {
        let message: String
        let storeURL: URL
    }

    /// Opens the App Store search when the admin has not saved the app's own link yet.
    static let fallbackStoreURL = URL(string: "https://apps.apple.com/in/search?term=Shree%20Rudra%20Bullion")!

    static let buildNumber: String = (Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String) ?? "0"

    private(set) var required: Required?

    func handleUpgradeRequired(_ body: Data) {
        let json = (try? JSONSerialization.jsonObject(with: body)) as? [String: Any]
        let link = (json?["store_url"] as? String).flatMap(URL.init(string:))
        required = Required(
            message: (json?["detail"] as? String) ?? "",
            storeURL: link?.scheme == "https" ? link! : Self.fallbackStoreURL
        )
    }
}
