import SwiftUI

enum Tab: String, CaseIterable {
    case home, shop, rates, cart, account

    var label: String {
        switch self {
        case .home: "Home"
        case .shop: "Shop"
        case .rates: "Live Rates"
        case .cart: "Cart"
        case .account: "Account"
        }
    }

    var icon: String {
        switch self {
        case .home: "house"
        case .shop: "storefront"
        case .rates: "chart.line.uptrend.xyaxis"
        case .cart: "bag"
        case .account: "person.crop.circle"
        }
    }
}

enum Route: Hashable {
    case product(String)
    case checkout
    case order(id: Int, placed: Bool)
    case orders, bookings, addresses, about, contact, chat, deleteAccount
}

struct AuthRequest: Identifiable {
    let id = UUID()
    let reason: String
    let action: () -> Void
}

/// Tab selection, the pushed screens, the "please login" popup and short toasts.
@MainActor
@Observable
final class Router {
    static let shared = Router()

    var tab: Tab = .home
    var path = NavigationPath()
    var authRequest: AuthRequest?
    var toast: String?
    var shopQuery = ""
    var shopMetal = ""

    func open(_ tab: Tab) {
        path = NavigationPath()
        self.tab = tab
    }

    func openShop(query: String = "", metal: String = "") {
        shopQuery = query
        shopMetal = metal
        open(.shop)
    }

    func push(_ route: Route) { path.append(route) }

    func pop() { if !path.isEmpty { path.removeLast() } }

    /// Runs `action` now when signed in; otherwise shows the login popup first.
    func requireLogin(_ reason: String, _ action: @escaping () -> Void) {
        if SessionStore.shared.isLoggedIn {
            action()
        } else {
            authRequest = AuthRequest(reason: reason, action: action)
        }
    }

    func show(_ message: String) {
        toast = message
        Task {
            try? await Task.sleep(for: .seconds(2.4))
            if toast == message { toast = nil }
        }
    }
}
