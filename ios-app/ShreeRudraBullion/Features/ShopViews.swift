import SwiftUI

struct ProductTile: View {
    let title: String
    let category: String
    let price: String
    let oldPrice: String
    let image: String
    let inStock: Bool
    let slug: String
    var badge = ""

    @Environment(Router.self) private var router
    @Environment(CartStore.self) private var cart

    var body: some View {
        Button { router.push(.product(slug)) } label: {
            VStack(alignment: .leading, spacing: 0) {
                ZStack(alignment: .topLeading) {
                    RemoteImage(url: image).frame(maxWidth: .infinity).aspectRatio(1, contentMode: .fit).clipped()
                    if !badge.isBlank {
                        Text(badge).font(.sr(11, .bold)).foregroundStyle(Sr.black)
                            .padding(.horizontal, 10).padding(.vertical, 3)
                            .background(Sr.surface, in: Capsule()).padding(10)
                    }
                    if !inStock {
                        Text(T("Out of stock")).font(.sr(11, .bold)).foregroundStyle(.white)
                            .padding(.horizontal, 10).padding(.vertical, 3)
                            .background(Sr.sell, in: Capsule()).padding(10)
                            .frame(maxWidth: .infinity, alignment: .trailing)
                    }
                }
                VStack(alignment: .leading, spacing: 0) {
                    Text(category.uppercased()).font(.sr(10, .medium)).foregroundStyle(Sr.text).lineLimit(1)
                    Text(title).font(.sr(14, .semibold)).foregroundStyle(Sr.black).lineLimit(2)
                        .multilineTextAlignment(.leading).frame(minHeight: 40, alignment: .topLeading)
                    HStack(alignment: .center) {
                        VStack(alignment: .leading, spacing: 0) {
                            Text(Money.rupees(price)).font(.sr(16, .semibold)).foregroundStyle(Sr.black).lineLimit(1).minimumScaleFactor(0.8)
                            if !oldPrice.isBlank {
                                Text(Money.rupees(oldPrice)).font(.sr(11)).foregroundStyle(Sr.text).strikethrough()
                            }
                        }
                        Spacer(minLength: 4)
                        if inStock {
                            Button {
                                cart.add(slug)
                                router.show("\(title) added to cart")
                            } label: {
                                Image(systemName: "cart.badge.plus").font(.system(size: 15, weight: .semibold))
                                    .foregroundStyle(Sr.gold).frame(width: 40, height: 40)
                                    .background(Sr.night, in: RoundedRectangle(cornerRadius: 12))
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel(T("Add to cart"))
                        }
                    }
                    .padding(.top, 6)
                }
                .padding(12)
            }
            .background(Sr.surface)
            .clipShape(RoundedRectangle(cornerRadius: 16))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Sr.line, lineWidth: 1))
        }
        .buttonStyle(.plain)
    }
}

// MARK: - Shop

struct ShopView: View {
    @Environment(Router.self) private var router
    @State private var all: [ProductItem]?
    @State private var error = ""
    @State private var query = ""
    @State private var metal = ""
    @State private var sort = "new"
    @State private var inStockOnly = false

    private var shown: [ProductItem] {
        let words = query.lowercased().split(separator: " ").map(String.init)
        let list = (all ?? []).filter { product in
            (metal.isEmpty || product.metalType == metal)
                && (!inStockOnly || product.isInStock)
                && words.allSatisfy { word in
                    "\(product.title) \(product.category) \(product.subcategory) \(product.purity) \(product.metalType)"
                        .lowercased().contains(word)
                }
        }
        switch sort {
        case "low": return list.sorted { Money.double($0.price) < Money.double($1.price) }
        case "high": return list.sorted { Money.double($0.price) > Money.double($1.price) }
        default: return list
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 10) {
                Text(T("Shop")).font(.sr(28, .semibold)).foregroundStyle(Sr.black)
                HStack(spacing: 10) {
                    Image(systemName: "magnifyingglass").foregroundStyle(Sr.goldDeep)
                    TextField(T("Search rings, chains, coins..."), text: $query)
                        .font(.sr(15)).foregroundStyle(Sr.black).submitLabel(.search)
                    if !query.isEmpty {
                        Button { query = "" } label: { Image(systemName: "xmark.circle.fill").foregroundStyle(Sr.text) }
                            .accessibilityLabel(T("Clear search"))
                    }
                }
                .padding(.horizontal, 14)
                .frame(minHeight: 48)
                .background(Sr.cream, in: RoundedRectangle(cornerRadius: 14))
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 8) {
                        Chip(title: "All", selected: metal.isEmpty) { metal = "" }
                        ForEach(["gold", "silver", "diamond"], id: \.self) { value in
                            Chip(title: value.capitalizedFirst, selected: metal == value) { metal = metal == value ? "" : value }
                        }
                        Chip(title: "In stock", selected: inStockOnly) { inStockOnly.toggle() }
                    }
                }
            }
            .padding(16)
            .background(Sr.surface)

            ScrollView {
                HStack {
                    Text(T("\(shown.count) products")).font(.sr(13, .bold)).foregroundStyle(Sr.black)
                    Spacer()
                    ForEach([("new", "Newest"), ("low", "Price ↑"), ("high", "Price ↓")], id: \.0) { key, label in
                        Button(T(label)) { sort = key }
                            .font(.sr(12, .semibold))
                            .foregroundStyle(sort == key ? Sr.goldDeep : Sr.text)
                            .padding(.horizontal, 6)
                            .frame(minHeight: 36)
                    }
                }
                .padding(.horizontal, 14)
                .padding(.top, 10)

                if all == nil && error.isEmpty {
                    LoadingView()
                } else if !error.isEmpty {
                    VStack(spacing: 12) {
                        ErrorBox(text: error)
                        LineButton(title: "Try again") { Task { await load() } }
                    }
                    .padding(14)
                } else if shown.isEmpty {
                    EmptyStateView(icon: "magnifyingglass", title: "No products found",
                                   message: "Try another search or remove a filter.", action: "Clear filters") {
                        query = ""
                        metal = ""
                        inStockOnly = false
                    }
                } else {
                    LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible(), spacing: 12)], spacing: 12) {
                        ForEach(shown) { product in
                            ProductTile(title: product.title, category: product.category, price: product.price,
                                        oldPrice: product.oldPrice, image: product.image, inStock: product.isInStock,
                                        slug: product.slug, badge: product.purity)
                        }
                    }
                    .padding(14)
                }
            }
            .scrollDismissesKeyboard(.immediately)
            .refreshable { await load() }
        }
        .background(Sr.cream)
        .onAppear {
            query = router.shopQuery
            metal = router.shopMetal
        }
        .onChange(of: router.shopQuery) { _, value in query = value }
        .onChange(of: router.shopMetal) { _, value in metal = value }
        .task { if all == nil { await load() } }
    }

    private func load() async {
        error = ""
        do {
            all = try await API.products()
        } catch {
            self.error = ErrorMessage.api(error, fallback: "Products are unavailable right now.")
        }
    }
}

// MARK: - Product

struct ProductView: View {
    let slug: String
    @Environment(Router.self) private var router
    @Environment(CartStore.self) private var cart
    @State private var product: ProductDetail?
    @State private var error = ""
    @State private var quantity = 1
    @State private var supportPhone = ""
    @State private var page = 0
    @State private var zoomed = false

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Product details", onBack: { router.pop() }) {
                Button { router.open(.cart) } label: {
                    Image(systemName: "bag").foregroundStyle(Sr.black).frame(width: 44, height: 44)
                }
                .accessibilityLabel(T("Cart"))
            }
            if let p = product {
                ScrollView { details(p) }
                buyBar(p)
            } else if !error.isEmpty {
                VStack(spacing: 12) {
                    ErrorBox(text: error)
                    LineButton(title: "Try again") { Task { await load() } }
                }
                .padding(18)
                Spacer()
            } else {
                LoadingView()
                Spacer()
            }
        }
        .background(Sr.surface)
        .task { await load() }
        .task { supportPhone = (try? await API.contact())?.phone ?? "" }
        .fullScreenCover(isPresented: $zoomed) {
            ZStack(alignment: .topTrailing) {
                Sr.night.ignoresSafeArea()
                RemoteImage(url: product?.images[safe: page] ?? "", contentMode: .fit)
                Button { zoomed = false } label: {
                    Image(systemName: "xmark").font(.system(size: 16, weight: .bold)).foregroundStyle(Sr.black)
                        .frame(width: 44, height: 44).background(Sr.surface, in: Circle())
                }
                .padding(16)
                .accessibilityLabel(T("Close enlarged image"))
            }
        }
    }

    private func details(_ p: ProductDetail) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            let images = p.images.isEmpty ? [""] : p.images
            TabView(selection: $page) {
                ForEach(Array(images.enumerated()), id: \.offset) { index, url in
                    RemoteImage(url: url, contentMode: .fit)
                        .onTapGesture { if !url.isBlank { zoomed = true } }
                        .tag(index)
                }
            }
            .tabViewStyle(.page(indexDisplayMode: images.count > 1 ? .always : .never))
            .aspectRatio(1, contentMode: .fit)
            .background(Sr.cream)

            VStack(alignment: .leading, spacing: 0) {
                Eyebrow(text: [p.category, p.subcategory].filter { !$0.isBlank }.joined(separator: " · "))
                Text(p.title).font(.sr(26, .semibold)).foregroundStyle(Sr.black).padding(.top, 4)
                HStack(alignment: .lastTextBaseline, spacing: 10) {
                    Text(Money.rupees(p.price)).font(.sr(28, .semibold)).foregroundStyle(Sr.black)
                    if !p.oldPrice.isBlank {
                        Text(Money.rupees(p.oldPrice)).font(.sr(14)).foregroundStyle(Sr.text).strikethrough()
                    }
                }
                .padding(.top, 10)
                Text(T("GST and delivery charges are calculated at checkout.")).font(.sr(12)).foregroundStyle(Sr.text)
                Text(T(p.isInStock ? "Available to order" : "Out of stock")).font(.sr(13, .bold))
                    .foregroundStyle(p.isInStock ? Sr.buy : Sr.sell).padding(.top, 8)

                let specs = specifications(p)
                LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 10) {
                    ForEach(specs, id: \.0) { key, value in
                        VStack(alignment: .leading, spacing: 2) {
                            Text(T(key).uppercased()).font(.sr(10, .bold)).foregroundStyle(Sr.text)
                            Text(value).font(.sr(14, .bold)).foregroundStyle(Sr.black)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(12)
                        .background(Sr.cream, in: RoundedRectangle(cornerRadius: 14))
                    }
                }
                .padding(.top, 16)

                infoRow("checkmark.seal.fill", "Review product specifications before ordering").padding(.top, 14)
                infoRow("shippingbox.fill", "Secure delivery or pickup from our store")

                let description = HTMLText.plainText(p.description)
                if !description.isEmpty {
                    Text(T("Description")).font(.sr(20, .semibold)).foregroundStyle(Sr.black).padding(.top, 16)
                    Text(description).font(.sr(14)).foregroundStyle(Sr.text).padding(.top, 6)
                }
                let shipping = HTMLText.plainText(p.shippingDetails)
                if !shipping.isEmpty {
                    Text(T("Delivery & collection")).font(.sr(20, .semibold)).foregroundStyle(Sr.black).padding(.top, 16)
                    Text(shipping).font(.sr(14)).foregroundStyle(Sr.text).padding(.top, 6)
                }
                if !supportPhone.isBlank {
                    Button(T("Questions? Ask on WhatsApp")) {
                        ExternalLinks.whatsApp(supportPhone, text: "Hello, I am interested in \(p.title)")
                    }
                    .font(.sr(14, .bold)).foregroundStyle(Sr.goldDeep).padding(.vertical, 16)
                }
            }
            .padding(18)
        }
    }

    private func specifications(_ p: ProductDetail) -> [(String, String)] {
        var specs: [(String, String)] = [("Metal", p.metalType.capitalizedFirst)]
        if !p.purity.isBlank { specs.append(("Purity", p.purity)) }
        let grams = p.weightGrams.isBlank ? (Double(p.weight).map { String($0 * 1000) } ?? "") : p.weightGrams
        if !grams.isBlank { specs.append(("Weight", "\(Money.trimmed(grams)) g")) }
        if !p.makingCharges.isBlank { specs.append(("Making", Money.rupees(p.makingCharges))) }
        if !p.hallmark.isBlank { specs.append(("Certification", p.hallmark)) }
        return specs
    }

    private func infoRow(_ icon: String, _ text: String) -> some View {
        HStack(spacing: 8) {
            Image(systemName: icon).foregroundStyle(Sr.goldDeep)
            Text(T(text)).font(.sr(13)).foregroundStyle(Sr.text)
        }
        .padding(.vertical, 4)
    }

    @ViewBuilder private func buyBar(_ p: ProductDetail) -> some View {
        if p.isInStock && p.maxQuantity > 0 {
            VStack(spacing: 8) {
                HStack {
                    Text(T("Quantity")).font(.sr(12)).foregroundStyle(Sr.text)
                    Spacer()
                    QuantityStepper(value: $quantity, max: min(p.maxQuantity, CartStore.maxQuantity))
                }
                HStack(spacing: 10) {
                    DarkButton(title: "Add to cart", icon: "cart.badge.plus") {
                        cart.add(p.slug, quantity: quantity)
                        router.show("\(p.title) added to cart")
                    }
                    GoldButton(title: "Buy now") {
                        router.requireLogin("Login to checkout securely.") {
                            cart.add(p.slug, quantity: quantity)
                            router.push(.checkout)
                        }
                    }
                }
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .background(Sr.surface)
            .overlay(alignment: .top) { Divider1() }
        } else {
            Text(T("Contact our desk for availability and alternatives.")).font(.sr(13)).foregroundStyle(Sr.text).padding(16)
        }
    }

    private func load() async {
        error = ""
        do {
            product = try await API.product(slug: slug)
        } catch {
            self.error = ErrorMessage.api(error, fallback: "This product is not available.")
        }
    }
}

struct QuantityStepper: View {
    @Binding var value: Int
    var max: Int = CartStore.maxQuantity
    var enabled = true
    var onChange: ((Int) -> Void)?

    var body: some View {
        HStack(spacing: 0) {
            Button { set(value - 1) } label: { Image(systemName: "minus").frame(width: 44, height: 40) }
                .disabled(!enabled || value <= 1)
                .accessibilityLabel(T("Less"))
            Text("\(value)").font(.sr(15, .bold)).foregroundStyle(Sr.black).frame(minWidth: 24)
            Button { set(value + 1) } label: { Image(systemName: "plus").frame(width: 44, height: 40) }
                .disabled(!enabled || value >= max)
                .accessibilityLabel(T("More"))
        }
        .foregroundStyle(Sr.black)
        .overlay(Capsule().stroke(Sr.line, lineWidth: 1))
    }

    private func set(_ new: Int) {
        value = new
        onChange?(new)
    }
}

extension Array {
    subscript(safe index: Int) -> Element? { indices.contains(index) ? self[index] : nil }
}

// MARK: - Cart

struct CartView: View {
    @Environment(Router.self) private var router
    @Environment(CartStore.self) private var cart
    @State private var priced: PricedCart?
    @State private var error = ""
    @State private var couponInput = ""
    @State private var pricing = false
    @State private var refresh = 0

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                VStack(alignment: .leading, spacing: 0) {
                    Text(T("My Cart")).font(.sr(26, .semibold)).foregroundStyle(Sr.black)
                    Text(T("Review your selection")).font(.sr(12)).foregroundStyle(Sr.text)
                }
                Spacer()
                if cart.count > 0 {
                    Text(T("\(cart.count) items")).font(.sr(12, .semibold)).foregroundStyle(Sr.goldDeep)
                        .padding(.horizontal, 12).padding(.vertical, 7).background(Sr.goldSoft, in: Capsule())
                }
            }
            .padding(.horizontal, 18)
            .padding(.vertical, 14)
            .background(Sr.surface)

            if cart.items.isEmpty {
                Spacer()
                VStack(spacing: 14) {
                    Image(systemName: "bag.fill").font(.system(size: 34)).foregroundStyle(Sr.goldDeep)
                        .frame(width: 92, height: 92).background(Sr.goldSoft, in: Circle())
                    Text(T("Your cart is empty")).font(.sr(26, .semibold)).foregroundStyle(Sr.black)
                    Text(T("Find something special in our collection.")).font(.sr(14)).foregroundStyle(Sr.text)
                    GoldButton(title: "Start Shopping") { router.openShop() }
                    Button(T("View Live Rates")) { router.open(.rates) }.font(.sr(13, .semibold)).foregroundStyle(Sr.goldDeep)
                }
                .padding(24)
                Spacer()
            } else {
                ScrollView { content.padding(16) }
                if let p = priced { checkoutBar(p) }
            }
        }
        .background(Sr.cream)
        .onAppear { couponInput = cart.coupon }
        .task(id: PriceKey(items: cart.items, refresh: refresh)) { await price() }
    }

    @ViewBuilder private var content: some View {
        VStack(alignment: .leading, spacing: 14) {
            if !error.isEmpty {
                ErrorBox(text: error)
                LineButton(title: "Try again") { refresh += 1 }
            }
            if priced == nil && pricing { LoadingView() }
            if let p = priced {
                ForEach(p.problems, id: \.self) { ErrorBox(text: $0) }
                ForEach(p.items) { item in cartRow(item) }
                CardBox(padding: 14) {
                    Text(T("Have a coupon?")).font(.sr(14, .semibold)).foregroundStyle(Sr.black)
                    HStack(alignment: .bottom, spacing: 10) {
                        SrField(label: "Coupon code", text: $couponInput, capitalization: .characters)
                        LineButton(title: "Apply", fill: false) {
                            guard !pricing else { return }
                            cart.coupon = couponInput
                            refresh += 1
                        }
                        .frame(width: 100)
                    }
                    .padding(.top, 10)
                    let message = p.couponError.isBlank ? (p.coupon.isBlank ? "" : "Coupon \(p.coupon) applied.") : p.couponError
                    if !message.isEmpty {
                        Text(T(message)).font(.sr(12)).foregroundStyle(p.couponError.isBlank ? Sr.goldDeep : Sr.sell).padding(.top, 8)
                    }
                }
                PriceSummary(cart: p)
                if !p.orderNote.isBlank { Text(p.orderNote).font(.sr(12)).foregroundStyle(Sr.text) }
                Label(T("Final prices verified at checkout"), systemImage: "checkmark.seal.fill")
                    .font(.sr(11)).foregroundStyle(Sr.text)
            }
        }
    }

    private func cartRow(_ item: PricedItem) -> some View {
        let quantity = cart.quantity(of: item.slug) ?? item.quantity
        return VStack(spacing: 12) {
            HStack(alignment: .top, spacing: 12) {
                RemoteImage(url: item.image).frame(width: 82, height: 82).clipShape(RoundedRectangle(cornerRadius: 12))
                    .onTapGesture { router.push(.product(item.slug)) }
                VStack(alignment: .leading, spacing: 4) {
                    Text(item.title).font(.sr(15, .semibold)).foregroundStyle(Sr.black).lineLimit(2)
                    Text(T(item.inStock ? "In stock" : "Out of stock")).font(.sr(11)).foregroundStyle(item.inStock ? Sr.goldDeep : Sr.sell)
                    Text(Money.rupees(item.unitPrice)).font(.sr(13)).foregroundStyle(Sr.text)
                }
                Spacer()
                Button { cart.set(item.slug, quantity: 0) } label: {
                    Image(systemName: "xmark").foregroundStyle(Sr.text).frame(width: 40, height: 40)
                }
                .disabled(pricing)
                .accessibilityLabel(T("Remove"))
            }
            Divider1()
            HStack {
                QuantityStepper(value: .constant(quantity), max: min(item.available, CartStore.maxQuantity),
                                enabled: !pricing && item.inStock) { cart.set(item.slug, quantity: $0) }
                Spacer()
                Text(Money.rupees(item.lineTotal)).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
            }
        }
        .padding(14)
        .background(Sr.surface, in: RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Sr.line, lineWidth: 1))
    }

    private func checkoutBar(_ p: PricedCart) -> some View {
        HStack(spacing: 16) {
            VStack(alignment: .leading, spacing: 0) {
                Text(T(pricing ? "Updating total..." : "Total")).font(.sr(11)).foregroundStyle(Sr.text)
                Text(Money.rupees(p.total)).font(.sr(22, .semibold)).foregroundStyle(Sr.black).lineLimit(1)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            GoldButton(title: "Checkout", loading: pricing,
                       enabled: !pricing && error.isEmpty && p.shopOpen && p.problems.isEmpty && !p.items.isEmpty && p.items.allSatisfy(\.inStock)) {
                router.requireLogin("Login or create a free account to place your order.") { router.push(.checkout) }
            }
        }
        .padding(16)
        .background(Sr.surface)
        .overlay(alignment: .top) { Divider1() }
    }

    private func price() async {
        guard !cart.items.isEmpty else {
            priced = nil
            error = ""
            return
        }
        pricing = true
        error = ""
        defer { pricing = false }
        do {
            priced = try await API.priceCart(CartRequest(items: cart.items, coupon: cart.coupon))
        } catch is CancellationError {
        } catch {
            self.error = ErrorMessage.api(error, fallback: "Could not load your cart.")
        }
    }
}

private struct PriceKey: Equatable {
    let items: [CartLine]
    let refresh: Int
}

struct PriceSummary: View {
    let cart: PricedCart

    var body: some View {
        CardBox {
            Text(T("Order Summary")).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
            VStack(spacing: 8) {
                SummaryLine(label: "Subtotal", value: Money.rupees(cart.subtotal))
                if Money.double(cart.discount) > 0 {
                    SummaryLine(label: "\(T("Discount")) (\(cart.coupon))", value: "- \(Money.rupees(cart.discount))")
                }
                SummaryLine(label: "GST (\(Money.trimmed(cart.gstPercent))%)", value: Money.rupees(cart.gstAmount))
                SummaryLine(label: "Shipping", value: Money.double(cart.shippingFee) > 0 ? Money.rupees(cart.shippingFee) : T("Free"))
                Divider1()
                SummaryLine(label: "Total", value: Money.rupees(cart.total), bold: true)
            }
            .padding(.top, 10)
        }
    }
}

// MARK: - Checkout

struct CheckoutView: View {
    @Environment(Router.self) private var router
    @Environment(CartStore.self) private var cart
    @Environment(SessionStore.self) private var session
    @State private var fulfilment: String?
    @State private var payment: String?
    @State private var priced: PricedCart?
    @State private var addresses: [Address] = []
    @State private var addressId: Int?
    @State private var name = ""
    @State private var phone = ""
    @State private var line1 = ""
    @State private var line2 = ""
    @State private var city = ""
    @State private var state = "Madhya Pradesh"
    @State private var pincode = ""
    @State private var note = ""
    @State private var error = ""
    @State private var placing = false

    /// Online payment needs the Razorpay SDK, which this iOS build does not include yet.
    private var paymentMethods: [Option] { (priced?.paymentMethods ?? []).filter { $0.key != "online" } }

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Checkout", onBack: { router.pop() })
            if let p = priced {
                ScrollView { form(p).padding(16) }
                    .scrollDismissesKeyboard(.interactively)
                HStack {
                    VStack(alignment: .leading, spacing: 0) {
                        Text(T("Total")).font(.sr(12)).foregroundStyle(Sr.text)
                        Text(Money.rupees(p.total)).font(.sr(22, .semibold)).foregroundStyle(Sr.black)
                    }
                    Spacer()
                    GoldButton(title: "Place Order", loading: placing, enabled: p.shopOpen && payment != nil) { place() }
                        .frame(width: 190)
                }
                .padding(14)
                .background(Sr.surface)
                .overlay(alignment: .top) { Divider1() }
            } else if !error.isEmpty {
                ErrorBox(text: error).padding(16)
                Spacer()
            } else {
                LoadingView()
                Spacer()
            }
        }
        .background(Sr.cream)
        .task {
            name = session.userName
            phone = session.mobile
            if let saved = try? await API.addresses() {
                addresses = saved
                addressId = saved.first?.id
            }
        }
        .task(id: fulfilment) { await price() }
    }

    @ViewBuilder private func form(_ p: PricedCart) -> some View {
        VStack(spacing: 14) {
            if !error.isEmpty { ErrorBox(text: error) }
            CardBox {
                StepTitle(number: 1, title: "Delivery method")
                ForEach(p.fulfilmentOptions) { option in
                    Choice(title: option.label,
                           subtitle: option.key == "pickup" ? "Collect from our Jhabua store" : "Delivered to your address",
                           selected: fulfilment == option.key) { fulfilment = option.key }
                }
            }
            CardBox {
                let delivery = fulfilment == "delivery"
                StepTitle(number: 2, title: delivery ? "Delivery address" : "Pickup contact")
                if delivery && !addresses.isEmpty {
                    ForEach(addresses) { address in
                        Choice(title: "\(address.name) · \(address.phone)", subtitle: address.summary, selected: addressId == address.id) {
                            addressId = address.id
                        }
                    }
                    Choice(title: "+ Add a new address", subtitle: "", selected: addressId == nil) { addressId = nil }
                }
                if !delivery || addressId == nil {
                    VStack(spacing: 8) {
                        SrField(label: "Full name", text: $name, capitalization: .words)
                        SrField(label: "Mobile number", text: $phone, keyboard: .phonePad)
                        if delivery {
                            SrField(label: "House / street", text: $line1)
                            SrField(label: "Area / landmark (optional)", text: $line2)
                            HStack(spacing: 8) {
                                SrField(label: "City", text: $city, capitalization: .words)
                                SrField(label: "PIN code", text: $pincode, keyboard: .numberPad)
                            }
                            SrField(label: "State", text: $state, capitalization: .words)
                        }
                    }
                    .padding(.top, 6)
                }
            }
            CardBox {
                StepTitle(number: 3, title: "Payment")
                if paymentMethods.isEmpty {
                    Text(T("No payment method is available. Please contact the desk.")).font(.sr(13)).foregroundStyle(Sr.text)
                }
                ForEach(paymentMethods) { method in
                    Choice(title: method.label, subtitle: "", selected: payment == method.key) { payment = method.key }
                }
            }
            CardBox {
                StepTitle(number: 4, title: "Note (optional)")
                SrField(label: "Anything we should know?", text: $note, multiline: true)
            }
            CardBox {
                Text(T("Your items")).font(.sr(18, .semibold)).foregroundStyle(Sr.black).padding(.bottom, 8)
                ForEach(p.items.filter(\.inStock)) { item in
                    HStack(spacing: 10) {
                        RemoteImage(url: item.image).frame(width: 48, height: 48).clipShape(RoundedRectangle(cornerRadius: 10))
                        VStack(alignment: .leading, spacing: 0) {
                            Text(item.title).font(.sr(13, .bold)).foregroundStyle(Sr.black).lineLimit(1)
                            Text(T("Qty \(item.quantity)")).font(.sr(12)).foregroundStyle(Sr.text)
                        }
                        Spacer()
                        Text(Money.rupees(item.lineTotal)).font(.sr(13, .bold)).foregroundStyle(Sr.black)
                    }
                    .padding(.vertical, 6)
                }
            }
            PriceSummary(cart: p)
        }
    }

    private func price() async {
        guard !cart.items.isEmpty else { return }
        do {
            let result = try await API.priceCart(CartRequest(items: cart.items, coupon: cart.coupon, fulfilment: fulfilment))
            priced = result
            if fulfilment == nil { fulfilment = result.fulfilment }
            if !paymentMethods.contains(where: { $0.key == payment }) { payment = paymentMethods.first?.key }
            error = result.problems.first ?? (result.shopOpen ? "" : result.closedMessage)
        } catch is CancellationError {
        } catch {
            self.error = ErrorMessage.api(error, fallback: "Could not load checkout.")
        }
    }

    private func place() {
        guard let fulfilment, let payment else { return }
        let useSaved = fulfilment == "delivery" && addressId != nil
        let request = OrderRequest(
            items: cart.items, coupon: cart.coupon, fulfilment: fulfilment, paymentMethod: payment,
            address: useSaved ? nil : AddressInput(name: name, phone: phone, line1: line1, line2: line2,
                                                   city: city, state: state, pincode: pincode),
            addressId: useSaved ? addressId : nil,
            saveAddress: fulfilment == "delivery" && !useSaved,
            note: note.trimmingCharacters(in: .whitespacesAndNewlines))
        placing = true
        error = ""
        hideKeyboard()
        Task {
            defer { placing = false }
            do {
                let result = try await API.placeOrder(request)
                cart.clear()
                router.pop()
                router.push(.order(id: result.order.id, placed: true))
            } catch {
                self.error = ErrorMessage.api(error, fallback: "Could not place the order.")
            }
        }
    }
}

private struct StepTitle: View {
    let number: Int
    let title: String

    var body: some View {
        HStack(spacing: 10) {
            Text("\(number)").font(.sr(13, .bold)).foregroundStyle(Sr.gold)
                .frame(width: 28, height: 28).background(Sr.night, in: Circle())
            Text(T(title)).font(.sr(19, .semibold)).foregroundStyle(Sr.black)
        }
        .padding(.bottom, 10)
    }
}

private struct Choice: View {
    let title: String
    let subtitle: String
    let selected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 10) {
                Image(systemName: selected ? "largecircle.fill.circle" : "circle")
                    .font(.system(size: 20)).foregroundStyle(selected ? Sr.goldDeep : Sr.text)
                VStack(alignment: .leading, spacing: 1) {
                    Text(T(title)).font(.sr(14, .bold)).foregroundStyle(Sr.black).multilineTextAlignment(.leading)
                    if !subtitle.isBlank {
                        Text(T(subtitle)).font(.sr(12)).foregroundStyle(Sr.text).multilineTextAlignment(.leading)
                    }
                }
                Spacer()
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
            .background(selected ? Sr.goldSoft : Sr.surface, in: RoundedRectangle(cornerRadius: 14))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(selected ? Sr.goldDeep : Sr.line, lineWidth: 1))
        }
        .buttonStyle(.plain)
        .padding(.vertical, 4)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

// MARK: - Order

struct OrderView: View {
    let id: Int
    let placed: Bool
    @Environment(Router.self) private var router
    @State private var order: Order?
    @State private var error = ""

    private static let deliverySteps = [("placed", "Placed"), ("confirmed", "Confirmed"), ("packed", "Packed"), ("shipped", "Shipped"), ("delivered", "Delivered")]
    private static let pickupSteps = [("placed", "Placed"), ("confirmed", "Confirmed"), ("packed", "Packed"), ("ready", "Ready"), ("delivered", "Collected")]

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Order Details", onBack: { if router.path.isEmpty { router.open(.home) } else { router.pop() } })
            if let o = order {
                ScrollView { details(o).padding(16) }
            } else if !error.isEmpty {
                ErrorBox(text: error).padding(16)
                Spacer()
            } else {
                LoadingView()
                Spacer()
            }
        }
        .background(Sr.cream)
        .task { await load() }
        .refreshable { await load() }
    }

    private func details(_ o: Order) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            if placed {
                VStack(spacing: 4) {
                    IconCircle(systemName: "checkmark.seal.fill", dark: false, size: 60)
                    Text(T("Thank you! Order placed.")).font(.sr(22, .semibold)).foregroundStyle(Sr.black).padding(.top, 6)
                    Text(T("We will confirm it shortly.")).font(.sr(13)).foregroundStyle(Sr.text)
                }
                .frame(maxWidth: .infinity)
                .padding(20)
                .background(Color.adaptive(light: 0xF1FAF5, dark: 0x163327), in: RoundedRectangle(cornerRadius: 20))
            }
            HStack {
                VStack(alignment: .leading, spacing: 0) {
                    Eyebrow(text: "Order")
                    Text(o.number).font(.sr(24, .semibold)).foregroundStyle(Sr.black)
                }
                Spacer()
                StatusPill(label: o.statusLabel, status: o.status)
            }
            if o.status == "cancelled" {
                ErrorBox(text: "This order was cancelled.")
            } else {
                let steps = o.fulfilment == "pickup" ? Self.pickupSteps : Self.deliverySteps
                let at = steps.firstIndex { $0.0 == o.status } ?? -1
                HStack(alignment: .top, spacing: 0) {
                    ForEach(Array(steps.enumerated()), id: \.offset) { index, step in
                        VStack(spacing: 4) {
                            Text(index <= at ? "✓" : "\(index + 1)").font(.sr(12, .bold))
                                .foregroundStyle(index <= at ? Sr.gold : Sr.text)
                                .frame(width: 28, height: 28)
                                .background(index <= at ? Sr.night : Sr.goldSoft, in: Circle())
                            Text(T(step.1)).font(.sr(10, index == at ? .bold : .regular))
                                .foregroundStyle(index == at ? Sr.black : Sr.text)
                        }
                        .frame(maxWidth: .infinity)
                    }
                }
            }
            if !o.trackingInfo.isBlank { Text(T("Tracking: \(o.trackingInfo)")).font(.sr(13)).foregroundStyle(Sr.black) }
            if !o.adminNote.isBlank { Text(o.adminNote).font(.sr(13)).foregroundStyle(Sr.black) }
            CardBox {
                Text(T("Items")).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
                ForEach(o.items) { item in
                    HStack(spacing: 10) {
                        RemoteImage(url: item.image).frame(width: 48, height: 48).clipShape(RoundedRectangle(cornerRadius: 10))
                        VStack(alignment: .leading, spacing: 0) {
                            Text(item.title).font(.sr(13, .bold)).foregroundStyle(Sr.black).lineLimit(1)
                            Text("\(Money.rupees(item.unitPrice)) × \(item.quantity)").font(.sr(12)).foregroundStyle(Sr.text)
                        }
                        Spacer()
                        Text(Money.rupees(item.lineTotal)).font(.sr(13, .bold)).foregroundStyle(Sr.black)
                    }
                    .padding(.vertical, 6)
                }
                VStack(spacing: 6) {
                    SummaryLine(label: "GST", value: Money.rupees(o.gstAmount))
                    SummaryLine(label: "Shipping", value: Money.double(o.shippingFee) > 0 ? Money.rupees(o.shippingFee) : T("Free"))
                    if Money.double(o.discount) > 0 { SummaryLine(label: "Discount", value: "- \(Money.rupees(o.discount))") }
                    SummaryLine(label: "Total", value: Money.rupees(o.total), bold: true)
                }
                .padding(.top, 8)
            }
            CardBox {
                Text(o.fulfilmentLabel).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
                Text("\(o.name) · \(o.phone)").font(.sr(13)).foregroundStyle(Sr.black)
                if !o.address.isBlank { Text(o.address).font(.sr(13)).foregroundStyle(Sr.text) }
                Text(T("Payment: \(o.paymentMethodLabel) (\(o.paymentStatusLabel))")).font(.sr(13)).foregroundStyle(Sr.text).padding(.top, 8)
            }
            if o.needsPayment && o.status != "cancelled" {
                Text(T("Online payment for this order can be completed on our website or Android app, or contact the desk."))
                    .font(.sr(12)).foregroundStyle(Sr.text)
            }
            LineButton(title: "Refresh status") { Task { await load() } }
            if o.canCancel {
                LineButton(title: "Cancel Order", color: Sr.sell) {
                    Task {
                        do { order = try await API.cancelOrder(o.id).order } catch {
                            self.error = ErrorMessage.api(error, fallback: "Could not cancel the order.")
                        }
                    }
                }
            }
            if !error.isEmpty { ErrorBox(text: error) }
        }
    }

    private func load() async {
        do {
            order = try await API.order(id)
        } catch {
            self.error = ErrorMessage.api(error, fallback: "Could not load the order.")
        }
    }
}
