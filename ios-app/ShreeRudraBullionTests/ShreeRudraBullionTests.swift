import Foundation
import Testing
@testable import ShreeRudraBullion

struct MobileNumberTests {
    @Test(arguments: [
        ("9876543210", "9876543210"),
        ("+91 98765 43210", "9876543210"),
        ("919876543210", "9876543210"),
        ("98765432109999", "9876543210"),
        ("abc", ""),
    ])
    func normalisesIndianMobile(input: String, expected: String) {
        #expect(input.indianMobileDigits == expected)
    }

    @Test func validatesFirstDigitAndLength() {
        #expect("9876543210".isValidIndianMobile)
        #expect("6000000000".isValidIndianMobile)
        #expect(!"5876543210".isValidIndianMobile)
        #expect(!"987654321".isValidIndianMobile)
    }
}

struct FormattingTests {
    @Test func titleCase() {
        #expect("  rAHUL   kumar ".titleCased == "Rahul Kumar")
    }

    @Test func ifBlankFallsBack() {
        #expect("  ".ifBlank("Customer") == "Customer")
        #expect("Asha".ifBlank("Customer") == "Asha")
    }

    @Test func rateMovement() {
        #expect(RateMovement.compare("1,25,400", "1,25,300") == 1)
        #expect(RateMovement.compare("125300", "125400") == -1)
        #expect(RateMovement.compare("125300", "125300") == 0)
        #expect(RateMovement.compare("-", "125300") == 0)
        #expect(RateMovement.compare("125300", nil) == 0)
    }

    @Test func htmlToPlainText() {
        let html = "<p>Pure&nbsp;gold &amp; silver</p><ul><li>BIS</li><li>999</li></ul>Line<br/>Two"
        #expect(HTMLText.plainText(html) == "Pure gold & silver\n• BIS\n• 999\nLine\nTwo")
    }
}

struct ErrorMessageTests {
    @Test func prefersDetail() {
        #expect(ErrorMessage.parseBody(#"{"detail": "Invalid mobile number or password."}"#) == "Invalid mobile number or password.")
    }

    @Test func fallsBackToFirstFieldError() {
        let body = #"{"mobile": ["A signup request for this mobile number is already pending."]}"#
        #expect(ErrorMessage.parseBody(body) == "A signup request for this mobile number is already pending.")
    }

    @Test func httpErrorUsesBody() {
        let error = APIError.http(status: 400, body: Data(#"{"detail":"Current password is incorrect."}"#.utf8))
        #expect(ErrorMessage.api(error, fallback: "x") == "Current password is incorrect.")
    }

    @Test func unauthorizedNetworkMessage() {
        let error = APIError.http(status: 401, body: Data())
        #expect(ErrorMessage.network(error, fallback: "x") == "Your session has expired. Please sign in again.")
    }
}

struct DecodingTests {
    private let decoder: JSONDecoder = {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return decoder
    }()

    @Test func decodesProductListWithMissingAndNullFields() throws {
        let json = #"""
        {"products": [{"id": 3, "title": "Gold Coin 10g", "slug": "gold-coin-10g", "category": "Coins",
          "metal_type": "gold", "purity": "999", "price": "72000.00", "old_price": null,
          "is_in_stock": false, "image": ""}]}
        """#
        let response = try decoder.decode(ProductsResponse.self, from: Data(json.utf8))
        let product = try #require(response.products.first)
        #expect(product.title == "Gold Coin 10g")
        #expect(product.metalType == "gold")
        #expect(product.oldPrice == "")
        #expect(product.subcategory == "")
        #expect(product.isInStock == false)
    }

    @Test func decodesHomeVisibilityFlagsWithDefaults() throws {
        let json = #"{"site_name": "Shree Rudra Bullion", "app_products_page_is_visible": false}"#
        let home = try decoder.decode(HomeInfo.self, from: Data(json.utf8))
        #expect(home.appHomePageIsVisible)
        #expect(!home.appProductsPageIsVisible)
        #expect(home.sliders.isEmpty)
    }

    @Test func decodesLiveRatesIgnoringExtraKeys() throws {
        let json = #"""
        {"market_open": true, "rate_source": "live", "rate_updated": "10:30",
         "market_summary": {"usd_inr": "84.1"}, "market_base_rates": {},
         "rows": [{"key": "gold999", "label": "Gold 999", "unit": "10 GM", "buy": "1,25,000", "sell": "1,25,400", "formula": ""}]}
        """#
        let rates = try decoder.decode(LiveRatesResponse.self, from: Data(json.utf8))
        #expect(rates.marketOpen)
        #expect(rates.rows.first?.sell == "1,25,400")
    }

    @Test func encodesRequestsInSnakeCase() throws {
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let data = try encoder.encode(SignupRequest(name: "A", mobile: "9876543210", password: "p", confirmPassword: "p", fcmToken: "t"))
        let object = try #require(try JSONSerialization.jsonObject(with: data) as? [String: Any])
        #expect(object["confirm_password"] as? String == "p")
        #expect(object["fcm_token"] as? String == "t")
    }
}

struct ShopModelTests {
    private let decoder: JSONDecoder = {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return decoder
    }()

    @Test func futuresComeFromMarketBaseRates() throws {
        let json = #"""
        {"rows": [], "market_base_rates": {"gold_buy": "129900", "gold_sell": "130100", "silver_buy": "161000", "silver_sell": "162000"},
         "marquee_bottom": "Rates are indicative", "buy_booking_open": false}
        """#
        let rates = try decoder.decode(LiveRatesResponse.self, from: Data(json.utf8))
        #expect(rates.futureRows.map(\.key) == ["future_gold", "future_silver"])
        #expect(rates.futureRows.first?.sell == "130100")
        #expect(rates.marqueeBottom == "Rates are indicative")
        #expect(!rates.buyBookingOpen)
        #expect(rates.sellBookingOpen)
    }

    @Test func decodesPricedCartAndOrderRequestEncoding() throws {
        let json = #"""
        {"items": [{"product_id": 1, "slug": "coin", "title": "Coin", "unit_price": "100", "quantity": 2,
          "available": 5, "in_stock": true, "line_total": "200"}], "total": "206",
         "payment_methods": [{"key": "cod", "label": "Cash on delivery"}]}
        """#
        let cart = try decoder.decode(PricedCart.self, from: Data(json.utf8))
        #expect(cart.items.first?.lineTotal == "200")
        #expect(cart.shopOpen)
        #expect(cart.paymentMethods.first?.key == "cod")

        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let request = OrderRequest(items: [CartLine(product: "coin", quantity: 2)], coupon: "", fulfilment: "delivery",
                                   paymentMethod: "cod", addressId: 4)
        let object = try #require(try JSONSerialization.jsonObject(with: encoder.encode(request)) as? [String: Any])
        #expect(object["payment_method"] as? String == "cod")
        #expect(object["address_id"] as? Int == 4)
    }

    @Test func moneyFormatting() {
        #expect(Money.rupees("145230.50") == "₹ 1,45,231")
        #expect(Money.rupees("") == "-")
        #expect(Money.rate("1,30,224") == "₹ 130224")
        #expect(Money.grams("1000") == "1 kg")
        #expect(Money.grams("10") == "10 g")
        #expect(Money.trimmed("1.500") == "1.5")
    }
}

@MainActor
struct CartStoreTests {
    @Test func addCapsAndRemoves() {
        let cart = CartStore.shared
        cart.clear()
        cart.add("coin", quantity: 8)
        cart.add("coin", quantity: 8)
        #expect(cart.quantity(of: "coin") == CartStore.maxQuantity)
        cart.coupon = " gold10 "
        #expect(cart.coupon == "GOLD10")
        cart.set("coin", quantity: 0)
        #expect(cart.items.isEmpty)
        cart.clear()
    }
}

@MainActor
struct SessionStoreTests {
    @Test func sessionLifecycle() throws {
        let suite = "session-tests-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let keychain = KeychainStore(service: "com.shreerudra.bullion.tests.\(UUID().uuidString)")
        defer { keychain.removeAll() }

        let store = SessionStore(defaults: defaults, keychain: keychain)
        #expect(!store.isLoggedIn)

        let login = try JSONDecoder().decode(
            LoginResponse.self,
            from: Data(#"{"access":"a1","refresh":"r1","user":{"id":1,"name":"Tester","mobile":"9876543210"}}"#.utf8)
        )
        store.setPendingSignup("9876543210")
        store.setSession(login)
        #expect(store.isLoggedIn)
        #expect(store.authorization == "Bearer a1")
        #expect(store.pendingSignupMobile.isEmpty)

        let reloaded = SessionStore(defaults: defaults, keychain: keychain)
        #expect(reloaded.accessToken == "a1")
        #expect(reloaded.userName == "Tester")

        store.expireSession()
        #expect(!store.isLoggedIn)
        #expect(!store.signedOutMessage.isEmpty)
    }
}
