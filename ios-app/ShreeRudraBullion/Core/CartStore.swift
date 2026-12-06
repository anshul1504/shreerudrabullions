import Foundation
import Observation

/// Cart kept on the device as product slugs and quantities. Prices always come from the server.
@MainActor
@Observable
final class CartStore {
    static let shared = CartStore()
    static let maxQuantity = 10

    private(set) var items: [CartLine] = []
    var coupon: String = "" {
        didSet {
            let clean = coupon.trimmingCharacters(in: .whitespaces).uppercased()
            if clean != coupon { coupon = clean }
            UserDefaults.standard.set(coupon, forKey: "cart_coupon")
        }
    }

    var count: Int { items.reduce(0) { $0 + $1.quantity } }

    private init() {
        if let data = UserDefaults.standard.data(forKey: "cart_items"),
           let saved = try? JSONDecoder().decode([CartLine].self, from: data) {
            items = saved
        }
        coupon = UserDefaults.standard.string(forKey: "cart_coupon") ?? ""
    }

    func add(_ slug: String, quantity: Int = 1) {
        var list = items
        if let index = list.firstIndex(where: { $0.product == slug }) {
            list[index].quantity = min(list[index].quantity + quantity, Self.maxQuantity)
        } else {
            list.append(CartLine(product: slug, quantity: min(max(quantity, 1), Self.maxQuantity)))
        }
        save(list)
    }

    func set(_ slug: String, quantity: Int) {
        save(items.compactMap { line in
            guard line.product == slug else { return line }
            return quantity <= 0 ? nil : CartLine(product: slug, quantity: min(quantity, Self.maxQuantity))
        })
    }

    func quantity(of slug: String) -> Int? { items.first { $0.product == slug }?.quantity }

    func clear() {
        save([])
        coupon = ""
    }

    private func save(_ list: [CartLine]) {
        items = list
        UserDefaults.standard.set(try? JSONEncoder().encode(list), forKey: "cart_items")
    }
}
