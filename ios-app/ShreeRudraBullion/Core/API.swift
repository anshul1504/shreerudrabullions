import Foundation

/// All backend endpoints (website/api_urls.py), same set as Android's ApiService + ShopApiService.
/// `authorized: true` attaches the login token when there is one; guests still get public data.
@MainActor
enum API {
    private static var client: APIClient { .shared }

    // MARK: Auth & profile

    static func signup(_ request: SignupRequest) async throws -> LoginOrSignupResult {
        try await client.send("auth/signup-request/", method: "POST", body: request, authorized: false)
    }

    static func login(_ request: LoginRequest) async throws -> LoginResponse {
        try await client.send("auth/login/", method: "POST", body: request, authorized: false)
    }

    static func signupStatus(mobile: String) async throws -> SignupStatusResponse {
        try await client.send("auth/signup-status/", query: [URLQueryItem(name: "mobile", value: mobile)], authorized: false)
    }

    static func registerDevice(_ token: String) async throws -> MessageResponse {
        try await client.send("devices/", method: "POST", body: DeviceRequest(token: token, platform: "ios"))
    }

    static func deleteAccount(_ request: DeleteAccountRequest) async throws -> MessageResponse {
        try await client.send("profile/delete-account/", method: "POST", body: request)
    }

    // MARK: Public content

    static func home() async throws -> HomeInfo { try await client.send("home/") }
    static func about() async throws -> AboutInfo { try await client.send("about/") }
    static func liveRates() async throws -> LiveRatesResponse { try await client.send("live-rates/") }
    static func contact() async throws -> ContactInfo { try await client.send("contact/") }

    static func products() async throws -> [ProductItem] {
        let response: ProductsResponse = try await client.send("products/")
        return response.products
    }

    static func product(slug: String) async throws -> ProductDetail {
        let escaped = slug.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? slug
        return try await client.send("products/\(escaped)/")
    }

    static func submitContact(_ request: ContactRequest) async throws -> MessageResponse {
        try await client.send("contact/", method: "POST", body: request)
    }

    static func chat(_ message: String) async throws -> ChatReply {
        try await client.send("chat/", method: "POST", body: ChatRequest(message: message))
    }

    // MARK: Rate booking

    static func bookingSettings() async throws -> BookingSettings {
        try await client.send("bookings/settings/", authorized: false)
    }

    static func quote(_ request: QuoteRequest) async throws -> BookingQuote {
        try await client.send("bookings/quote/", method: "POST", body: request)
    }

    static func book(_ request: BookRequest) async throws -> BookingCreated {
        try await client.send("bookings/", method: "POST", body: request)
    }

    static func bookings() async throws -> [Booking] {
        let response: BookingList = try await client.send("bookings/")
        return response.bookings
    }

    static func cancelBooking(_ id: Int) async throws -> BookingCreated {
        try await client.send("bookings/\(id)/cancel/", method: "POST")
    }

    // MARK: Shop

    static func priceCart(_ request: CartRequest) async throws -> PricedCart {
        try await client.send("cart/price/", method: "POST", body: request, authorized: false)
    }

    static func placeOrder(_ request: OrderRequest) async throws -> OrderCreated {
        try await client.send("orders/", method: "POST", body: request)
    }

    static func orders() async throws -> [Order] {
        let response: OrderList = try await client.send("orders/")
        return response.orders
    }

    static func order(_ id: Int) async throws -> Order { try await client.send("orders/\(id)/") }

    static func cancelOrder(_ id: Int) async throws -> OrderCreated {
        try await client.send("orders/\(id)/cancel/", method: "POST")
    }

    static func addresses() async throws -> [Address] {
        let response: AddressList = try await client.send("addresses/")
        return response.addresses
    }

    static func deleteAddress(_ id: Int) async throws {
        let _: EmptyResponse = try await client.send("addresses/\(id)/", method: "DELETE")
    }
}
