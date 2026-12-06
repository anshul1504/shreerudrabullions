import SwiftUI
import UIKit

// Same black + gold palette as android-app/.../ui/shop/Theme.kt (object Sr).
// Colours that change in dark mode resolve through the trait collection.

extension Color {
    init(hex: UInt32, opacity: Double = 1) {
        self.init(
            .sRGB,
            red: Double((hex >> 16) & 0xFF) / 255,
            green: Double((hex >> 8) & 0xFF) / 255,
            blue: Double(hex & 0xFF) / 255,
            opacity: opacity
        )
    }

    static func adaptive(light: UInt32, dark: UInt32) -> Color {
        Color(UIColor { traits in
            UIColor(Color(hex: traits.userInterfaceStyle == .dark ? dark : light))
        })
    }
}

enum Sr {
    static let black = Color.adaptive(light: 0x121110, dark: 0xF1F1F1)
    static let gold = Color(hex: 0xC9A04E)
    static let goldDeep = Color.adaptive(light: 0x896326, dark: 0xD4AF63)
    static let goldSoft = Color.adaptive(light: 0xF6EEDC, dark: 0x292929)
    static let cream = Color.adaptive(light: 0xF6F7F8, dark: 0x0B0B0B)
    static let surface = Color.adaptive(light: 0xFFFFFF, dark: 0x181818)
    static let text = Color.adaptive(light: 0x62676F, dark: 0xBDBDBD)
    static let night = Color(hex: 0x121110)
    static let line = Color.adaptive(light: 0xE5E6E8, dark: 0x383838)
    static let gridLine = Color.adaptive(light: 0xD8DADF, dark: 0x383838)
    static let buy = Color(hex: 0x0F7A4A)
    static let sell = Color(hex: 0xB42318)
    static let up = Color(hex: 0x15803D)
    static let down = Color(hex: 0xB91C1C)
    static let marqueeText = Color(hex: 0xE9CC91)
    static let goldButton = Color(hex: 0xD4B16B)
    static let goldButtonDisabled = Color(hex: 0xD9CBB0)
    static let errorBackground = Color(hex: 0xFDECEA)

    static let darkGradient = LinearGradient(
        colors: [Color(hex: 0x101010), Color(hex: 0x222222)],
        startPoint: .topLeading, endPoint: .bottomTrailing
    )
}

enum SrWeight {
    case regular, medium, semibold, bold

    var fontName: String {
        switch self {
        case .regular: "InterSR-Regular"
        case .medium: "InterSR-Medium"
        case .semibold: "InterSR-SemiBold"
        case .bold: "InterSR-Bold"
        }
    }
}

extension Font {
    /// Inter, the same family the Android app and website use. Scales with Dynamic Type.
    static func sr(_ size: CGFloat, _ weight: SrWeight = .regular) -> Font {
        .custom(weight.fontName, size: size, relativeTo: .body).monospacedDigit()
    }
}

// MARK: - Appearance and language (same choices as the Android Account screen)

@MainActor
@Observable
final class Preferences {
    static let shared = Preferences()

    enum Theme: String, CaseIterable { case system, light, dark }

    var theme: Theme {
        didSet { UserDefaults.standard.set(theme.rawValue, forKey: "theme_mode") }
    }
    var hindi: Bool {
        didSet { UserDefaults.standard.set(hindi ? "hi" : "en", forKey: "language") }
    }

    var colorScheme: ColorScheme? {
        switch theme {
        case .system: nil
        case .light: .light
        case .dark: .dark
        }
    }

    private init() {
        theme = Theme(rawValue: UserDefaults.standard.string(forKey: "theme_mode") ?? "") ?? .system
        hindi = UserDefaults.standard.string(forKey: "language") == "hi"
    }
}

/// Translates fixed UI labels to Hindi when selected. Product names and admin text stay as written.
@MainActor
func T(_ value: String) -> String {
    guard Preferences.shared.hindi else { return value }
    if let hit = HindiLabels.map[value] { return hit }
    if let hit = HindiLabels.map.first(where: { $0.key.caseInsensitiveCompare(value) == .orderedSame }) {
        return hit.value
    }
    let prefixes = [("Hello, ", "नमस्ते, "), ("Updated ", "अपडेट "), ("Tracking: ", "ट्रैकिंग: "),
                    ("Payment: ", "भुगतान: "), ("Qty ", "मात्रा ")]
    for (english, hindi) in prefixes where value.hasPrefix(english) {
        return hindi + value.dropFirst(english.count)
    }
    if let match = value.wholeMatch(of: /(\d+) (products|items)/) {
        return "\(match.1) उत्पाद"
    }
    return value
}

// MARK: - Number formatting (same rules as rupees()/grams() on Android)

enum Money {
    private static let indian: NumberFormatter = {
        let formatter = NumberFormatter()
        formatter.locale = Locale(identifier: "en_IN")
        formatter.numberStyle = .decimal
        formatter.maximumFractionDigits = 0
        return formatter
    }()

    /// "145230.50" -> "₹ 1,45,231".
    static func rupees(_ value: String?) -> String {
        let raw = (value ?? "").replacingOccurrences(of: ",", with: "").trimmingCharacters(in: .whitespaces)
        guard let number = Double(raw) else {
            return (value ?? "").isBlank ? "-" : "₹ \(value ?? "")"
        }
        return "₹ " + (indian.string(from: NSNumber(value: number.rounded())) ?? raw)
    }

    /// Live rates are shown without thousands separators, like the rate boards.
    static func rate(_ value: String) -> String {
        value.isBlank ? "—" : "₹ " + value.replacingOccurrences(of: ",", with: "")
    }

    static func grams(_ value: String) -> String {
        guard let number = Double(value) else { return value }
        if number >= 1000 && number.truncatingRemainder(dividingBy: 1000) == 0 {
            return "\(Int(number / 1000)) kg"
        }
        let whole = number.truncatingRemainder(dividingBy: 1) == 0
        return (whole ? "\(Int(number))" : trimmed(value)) + " g"
    }

    static func trimmed(_ value: String) -> String {
        guard value.contains(".") else { return value }
        var text = value
        while text.hasSuffix("0") { text.removeLast() }
        if text.hasSuffix(".") { text.removeLast() }
        return text
    }

    static func double(_ value: String) -> Double {
        Double(value.replacingOccurrences(of: ",", with: "")) ?? 0
    }
}
