import Foundation

// Shop, booking and chat payloads. Mirrors android-app/.../data/ShopApi.kt.

struct LoginOrSignupResult: Decodable, Sendable {
    @Default<DefaultZero> var id: Int
    @DString var status: String
    @DString var message: String
    var access: String?
    var refresh: String?
    var user: AppUser?
}

struct BookingSettings: Decodable, Sendable {
    @Default<DefaultTrue> var isEnabled: Bool
    @Default<DefaultTrue> var allowBuy: Bool
    @Default<DefaultTrue> var allowSell: Bool
    @Default<DefaultZero> var rateLockSeconds: Int
    var gold: GramLimits?
    var silver: GramLimits?
    @DString var closedMessage: String
}

struct GramLimits: Decodable, Sendable {
    @DString var minGrams: String
    @DString var maxGrams: String
}

struct QuoteRequest: Encodable, Sendable {
    let rateKey: String
    let side: String
    let quantityGrams: String
}

struct BookingQuote: Decodable, Sendable, Equatable {
    @DString var quoteToken: String
    @DString var side: String
    @DString var rateKey: String
    @DString var rateLabel: String
    @DString var unit: String
    @DString var quantityGrams: String
    @DString var rate: String
    @DString var amount: String
    @Default<DefaultZero> var expiresIn: Int

    static func == (lhs: BookingQuote, rhs: BookingQuote) -> Bool { lhs.quoteToken == rhs.quoteToken }
}

struct BookRequest: Encodable, Sendable {
    let quoteToken: String
    var note: String = ""
}

struct Booking: Decodable, Sendable, Identifiable {
    @Default<DefaultZero> var id: Int
    @DString var side: String
    @DString var sideLabel: String
    @DString var rateLabel: String
    @DString var unit: String
    @DString var quantityGrams: String
    @DString var rate: String
    @DString var amount: String
    @DString var status: String
    @DString var statusLabel: String
    @DString var adminNote: String
    @DString var createdAt: String
}

struct BookingCreated: Decodable, Sendable {
    @DString var message: String
    var booking: Booking?
}

struct BookingList: Decodable, Sendable {
    @Default<DefaultEmptyList<Booking>> var bookings: [Booking]
}

struct CartLine: Codable, Sendable, Equatable {
    let product: String
    var quantity: Int
}

struct CartRequest: Encodable, Sendable {
    let items: [CartLine]
    var coupon: String = ""
    var fulfilment: String?
}

struct PricedItem: Decodable, Sendable, Identifiable {
    @Default<DefaultZero> var productId: Int
    @DString var slug: String
    @DString var title: String
    @DString var image: String
    @DString var unitPrice: String
    @Default<DefaultZero> var quantity: Int
    @Default<DefaultZero> var available: Int
    @Default<DefaultTrue> var inStock: Bool
    @DString var lineTotal: String

    var id: String { slug }
}

struct Option: Decodable, Sendable, Identifiable {
    @DString var key: String
    @DString var label: String
    var id: String { key }
}

struct PricedCart: Decodable, Sendable {
    @Default<DefaultEmptyList<PricedItem>> var items: [PricedItem]
    @Default<DefaultZero> var itemCount: Int
    @DString var subtotal: String
    @DString var coupon: String
    @DString var couponError: String
    @DString var discount: String
    @DString var gstPercent: String
    @DString var gstAmount: String
    @DString var shippingFee: String
    @DString var total: String
    @DString var fulfilment: String
    @Default<DefaultEmptyList<Option>> var fulfilmentOptions: [Option]
    @Default<DefaultEmptyList<Option>> var paymentMethods: [Option]
    @Default<DefaultEmptyList<String>> var problems: [String]
    @Default<DefaultTrue> var shopOpen: Bool
    @DString var closedMessage: String
    @DString var orderNote: String
}

struct AddressInput: Encodable, Sendable {
    let name: String
    let phone: String
    var line1 = ""
    var line2 = ""
    var city = ""
    var state = "Madhya Pradesh"
    var pincode = ""
}

struct Address: Decodable, Sendable, Identifiable {
    @Default<DefaultZero> var id: Int
    @DString var name: String
    @DString var phone: String
    @DString var line1: String
    @DString var line2: String
    @DString var city: String
    @DString var state: String
    @DString var pincode: String

    var summary: String {
        [line1, line2, city, state, pincode].filter { !$0.isBlank }.joined(separator: ", ")
    }
}

struct AddressList: Decodable, Sendable {
    @Default<DefaultEmptyList<Address>> var addresses: [Address]
}

struct OrderRequest: Encodable, Sendable {
    let items: [CartLine]
    let coupon: String
    let fulfilment: String
    let paymentMethod: String
    var address: AddressInput?
    var addressId: Int?
    var saveAddress = false
    var note = ""
}

struct OrderItem: Decodable, Sendable, Identifiable {
    @DString var productSlug: String
    @DString var title: String
    @DString var image: String
    @DString var unitPrice: String
    @Default<DefaultZero> var quantity: Int
    @DString var lineTotal: String

    var id: String { productSlug + title }
}

struct Order: Decodable, Sendable, Identifiable {
    @Default<DefaultZero> var id: Int
    @DString var number: String
    @DString var status: String
    @DString var statusLabel: String
    @DString var fulfilment: String
    @DString var fulfilmentLabel: String
    @DString var paymentMethodLabel: String
    @Default<DefaultFalse> var needsPayment: Bool
    @DString var paymentStatus: String
    @DString var paymentStatusLabel: String
    @DString var subtotal: String
    @DString var discount: String
    @DString var coupon: String
    @DString var gstPercent: String
    @DString var gstAmount: String
    @DString var shippingFee: String
    @DString var total: String
    @DString var name: String
    @DString var phone: String
    @DString var address: String
    @DString var adminNote: String
    @DString var trackingInfo: String
    @Default<DefaultFalse> var canCancel: Bool
    @DString var createdAt: String
    @Default<DefaultZero> var itemCount: Int
    @DString var firstItem: String
    @Default<DefaultEmptyList<OrderItem>> var items: [OrderItem]
}

struct OrderCreated: Decodable, Sendable {
    @DString var message: String
    let order: Order
}

struct OrderList: Decodable, Sendable {
    @Default<DefaultEmptyList<Order>> var orders: [Order]
}

struct ChatRequest: Encodable, Sendable {
    let message: String
}

struct ChatLink: Decodable, Sendable, Hashable {
    @DString var label: String
    @DString var url: String

    static func == (lhs: ChatLink, rhs: ChatLink) -> Bool { lhs.url == rhs.url && lhs.label == rhs.label }
    func hash(into hasher: inout Hasher) { hasher.combine(url); hasher.combine(label) }
}

struct ChatReply: Decodable, Sendable {
    @DString var reply: String
    @Default<DefaultEmptyList<String>> var suggestions: [String]
    @Default<DefaultEmptyList<ChatLink>> var links: [ChatLink]
    @Default<DefaultEmptyList<ProductItem>> var products: [ProductItem]
}

struct EmptyResponse: Decodable, Sendable {}
