import SwiftUI

struct HomeView: View {
    @Environment(Router.self) private var router
    @State private var rates = RatesState()
    @State private var home: HomeInfo?

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 10) {
                AppLogo(size: 40)
                VStack(alignment: .leading, spacing: 0) {
                    Text("Shree Rudra").font(.sr(20, .semibold)).foregroundStyle(Sr.black).lineLimit(1)
                    Text("Bullion & Jewels · Jhabua").font(.sr(10)).foregroundStyle(Sr.text).lineLimit(1)
                }
                Spacer()
                iconButton("headset", label: "Chat With Us") { router.push(.chat) }
                iconButton("person.crop.circle", label: "Account") { router.open(.account) }
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .background(Sr.surface)
            Divider1()

            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    Button { router.openShop() } label: {
                        HStack(spacing: 10) {
                            Image(systemName: "magnifyingglass").foregroundStyle(Sr.goldDeep)
                            Text(T("Search bullion & jewellery")).font(.sr(13)).foregroundStyle(Sr.text)
                            Spacer()
                        }
                        .padding(.horizontal, 14)
                        .frame(minHeight: 46)
                        .background(Sr.cream, in: RoundedRectangle(cornerRadius: 12))
                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(Sr.line, lineWidth: 1))
                    }
                    .buttonStyle(.plain)
                    .padding(.horizontal, 18)
                    .padding(.vertical, 12)

                    hero
                    marketCard.padding(.horizontal, 18)

                    HStack(spacing: 10) {
                        trustTile("bolt.fill", "Live rates")
                        trustTile("lock.fill", "Rate lock")
                        trustTile("checkmark.seal.fill", "Desk support")
                    }
                    .padding(.horizontal, 18)
                    .padding(.top, 20)

                    SectionHeader(eyebrow: "Quick shop", title: "Shop By Metal").padding(.horizontal, 18).padding(.top, 24)
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 8) {
                            Chip(title: "Gold", selected: false) { router.openShop(metal: "gold") }
                            Chip(title: "Silver", selected: false) { router.openShop(metal: "silver") }
                            Chip(title: "24K", selected: false) { router.openShop(query: "24K") }
                            Chip(title: "22K", selected: false) { router.openShop(query: "22K") }
                            Chip(title: "18K", selected: false) { router.openShop(query: "18K") }
                            Chip(title: "Coins", selected: false) { router.openShop(query: "coin") }
                        }
                        .padding(.horizontal, 18)
                    }
                    .padding(.top, 12)

                    SectionHeader(eyebrow: "Collections", title: "Bullion & Jewellery", action: "View all") { router.openShop() }
                        .padding(.horizontal, 18).padding(.top, 24)
                    collections.padding(.top, 12)

                    ForEach(productSections) { section in
                        ProductShelf(section: section).padding(.top, 24)
                    }

                    bookingBanner.padding(.horizontal, 18).padding(.top, 24)
                    journey.padding(.top, 24)
                    testimonials
                    whyUs.padding(.top, 24)
                    helpCard.padding(.horizontal, 18).padding(.top, 24).padding(.bottom, 30)
                }
            }
        }
        .background(Sr.surface)
        .onAppear { rates.start() }
        .onDisappear { rates.stop() }
        .task { if home == nil { home = try? await API.home() } }
        .refreshable { home = try? await API.home() }
    }

    private var productSections: [HomeProductSection] {
        let sections = (home?.productSections ?? []).filter { !$0.products.isEmpty }
        if !sections.isEmpty { return sections }
        guard let products = home?.products, !products.isEmpty else { return [] }
        var fallback = HomeProductSection()
        fallback.key = "new_arrivals"
        fallback.title = "New Arrivals"
        fallback.subtitle = "Fresh from our collection"
        fallback.products = products
        return [fallback]
    }

    private func iconButton(_ icon: String, label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: icon).font(.system(size: 20)).foregroundStyle(Sr.goldDeep).frame(width: 44, height: 44)
        }
        .accessibilityLabel(T(label))
    }

    private var hero: some View {
        let campaign = home?.sliders.first { !$0.image.isBlank }
        return ZStack(alignment: .leading) {
            if let campaign {
                RemoteImage(url: campaign.image)
            } else {
                Color.clear.overlay { Image("SplashBackground").resizable().scaledToFill() }.clipped()
            }
            LinearGradient(colors: [Color(hex: 0x121110, opacity: 0.92), Color(hex: 0x121110, opacity: 0.2)],
                           startPoint: .leading, endPoint: .trailing)
            VStack(alignment: .leading, spacing: 8) {
                Eyebrow(text: "BULLION & FINE JEWELLERY", color: Sr.gold)
                Text(campaign?.title.isBlank == false ? campaign!.title : T("Precious metals.\nTimeless elegance."))
                    .font(.sr(26, .semibold)).foregroundStyle(.white).lineLimit(2)
                Text(T("Discover our collection. Book bullion at live rates."))
                    .font(.sr(13)).foregroundStyle(.white.opacity(0.88))
                GoldButton(title: "Explore Collection", icon: "arrow.right") { router.openShop() }
                    .frame(width: 210).padding(.top, 8)
            }
            .padding(18)
        }
        .frame(height: 220)
        .clipShape(RoundedRectangle(cornerRadius: 18))
        .padding(.horizontal, 18)
        .padding(.bottom, 16)
    }

    private var marketCard: some View {
        let rows = rates.data?.rows ?? []
        let preview = rows.filter { $0.key == "gold_rtgs" || $0.key == "silver_rtgs" }
        let shown = preview.isEmpty ? Array(rows.prefix(2)) : preview
        return VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(T("Live Market")).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
                Spacer()
                LiveDot(active: rates.isLive)
            }
            if shown.isEmpty {
                Text(T(rates.error.isEmpty ? (rates.data == nil ? "Loading rates..." : "Rates are currently unavailable") : rates.error))
                    .font(.sr(13)).foregroundStyle(Sr.text).padding(.vertical, 12)
            } else {
                HStack(spacing: 16) {
                    ForEach(Array(shown.enumerated()), id: \.element.id) { index, row in
                        if index > 0 { Rectangle().fill(Sr.line).frame(width: 1, height: 62) }
                        let move = rates.moves["\(row.key):sell"] ?? 0
                        VStack(alignment: .leading, spacing: 2) {
                            Text(row.label).font(.sr(11, .medium)).foregroundStyle(Sr.text).lineLimit(1)
                            Text(Money.rate(row.sell)).font(.sr(21, .semibold))
                                .foregroundStyle(move == 1 ? Sr.up : (move == -1 ? Sr.down : Sr.black))
                                .lineLimit(1).minimumScaleFactor(0.7)
                            Text(row.unit).font(.sr(11)).foregroundStyle(Sr.text)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                    }
                }
                .padding(.top, 16)
            }
            Divider1().padding(.top, 12)
            Button { router.open(.rates) } label: {
                HStack {
                    Text(T("View Live Rates")).font(.sr(13, .semibold))
                    Spacer()
                    Image(systemName: "arrow.right")
                }
                .foregroundStyle(Sr.goldDeep)
                .frame(minHeight: 44)
            }
        }
        .padding(16)
        .background(Sr.surface, in: RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Sr.line, lineWidth: 1))
    }

    private func trustTile(_ icon: String, _ label: String) -> some View {
        VStack(spacing: 6) {
            Image(systemName: icon).font(.system(size: 20)).foregroundStyle(Sr.goldDeep)
            Text(T(label)).font(.sr(11, .semibold)).foregroundStyle(Sr.black).multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 8)
    }

    private var collections: some View {
        let categories = home?.categories ?? []
        return ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 12) {
                CollectionCard(title: "Gold Bullion", subtitle: "Book at live rate", image: home?.sliders.first?.image ?? "") { router.open(.rates) }
                CollectionCard(title: "Silver Bullion", subtitle: "Peti, chorsa & kacchi",
                               image: categories.first { $0.title.localizedCaseInsensitiveContains("silver") }?.image ?? "") { router.open(.rates) }
                ForEach(categories, id: \.id) { category in
                    CollectionCard(title: category.title, subtitle: category.subtitle.ifBlank("Shop now"), image: category.image) {
                        router.openShop(query: category.title)
                    }
                }
            }
            .padding(.horizontal, 18)
        }
    }

    private var bookingBanner: some View {
        VStack(alignment: .leading, spacing: 6) {
            Eyebrow(text: "Bullion booking", color: Sr.gold)
            Text(T("Lock Today's Rate In One Tap")).font(.sr(24, .semibold)).foregroundStyle(.white)
            Text(T("Choose Buy or Sell, enter grams, and our desk confirms it."))
                .font(.sr(13)).foregroundStyle(.white.opacity(0.75))
            GoldButton(title: "Book Now") { router.open(.rates) }.frame(width: 170).padding(.top, 10)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(22)
        .background(Sr.darkGradient, in: RoundedRectangle(cornerRadius: 16))
    }

    private var journey: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader(eyebrow: "Simple & personal", title: "Your Booking Journey")
            ForEach([("01", "Choose your metal", "Compare the live Buy and Sell rates."),
                     ("02", "Lock your rate", "Enter the quantity and review your quote."),
                     ("03", "Desk confirmation", "Track the request in Account → Rate Bookings.")], id: \.0) { number, title, body in
                HStack(spacing: 0) {
                    Text(number).font(.sr(27, .semibold)).foregroundStyle(Sr.goldDeep).frame(width: 48, alignment: .leading)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(T(title)).font(.sr(14, .bold)).foregroundStyle(Sr.black)
                        Text(T(body)).font(.sr(12)).foregroundStyle(Sr.text)
                    }
                    Spacer()
                }
                .padding(14)
                .background(Sr.cream, in: RoundedRectangle(cornerRadius: 14))
            }
        }
        .padding(.horizontal, 18)
    }

    /// Only testimonials actually entered by the admin are shown.
    @ViewBuilder private var testimonials: some View {
        let items = (home?.testimonials ?? []).filter { !$0.message.isBlank }
        if !items.isEmpty {
            SectionHeader(eyebrow: "From our customers", title: "Words Of Trust").padding(.horizontal, 18).padding(.top, 24)
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 12) {
                    ForEach(Array(items.enumerated()), id: \.offset) { _, review in
                        VStack(alignment: .leading, spacing: 0) {
                            Text("“").font(.sr(36, .semibold)).foregroundStyle(Sr.goldDeep)
                            Text(review.message).font(.sr(13)).foregroundStyle(Sr.black).lineLimit(6)
                            Text(review.name).font(.sr(13, .bold)).foregroundStyle(Sr.black).padding(.top, 14)
                            if !review.role.isBlank { Text(review.role).font(.sr(11)).foregroundStyle(Sr.text) }
                        }
                        .frame(width: 280, alignment: .leading)
                        .padding(20)
                        .background(Sr.cream, in: RoundedRectangle(cornerRadius: 18))
                    }
                }
                .padding(.horizontal, 18)
            }
            .padding(.top, 12)
        }
    }

    private var whyUs: some View {
        VStack(alignment: .leading, spacing: 10) {
            SectionHeader(eyebrow: "Why choose us", title: "The Promise Of Purity").padding(.bottom, 2)
            ForEach([("rosette", "Transparent rate display", "Compare current Buy and Sell prices before booking."),
                     ("checkmark.seal.fill", "Product details", "Review weight, purity and availability before ordering."),
                     ("checkmark.circle.fill", "Personal, safe dealing", "Every booking and order is confirmed by our desk.")], id: \.1) { icon, title, body in
                HStack(spacing: 12) {
                    IconCircle(systemName: icon)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(T(title)).font(.sr(15, .bold)).foregroundStyle(Sr.black)
                        Text(T(body)).font(.sr(12)).foregroundStyle(Sr.text)
                    }
                    Spacer()
                }
                .padding(14)
                .background(Sr.cream, in: RoundedRectangle(cornerRadius: 18))
            }
        }
        .padding(.horizontal, 18)
    }

    private var helpCard: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(T("Need help?")).font(.sr(22, .semibold)).foregroundStyle(Sr.black)
            Text((home?.address).flatMap { $0.isBlank ? nil : $0 } ?? T("Talk to our bullion desk")).font(.sr(13)).foregroundStyle(Sr.text)
            if let home, !home.weekdayTime.isBlank {
                Text("\(home.weekdayLabel): \(home.weekdayTime)").font(.sr(12)).foregroundStyle(Sr.text)
            }
            TradingContacts(booking: home?.bookingPhoneNumbers ?? [], help: home?.helpPhoneNumbers ?? []).padding(.top, 14)
            HStack(spacing: 10) {
                DarkButton(title: "Call", icon: "phone.fill") {
                    if let phone = home?.phone, !phone.isBlank { ExternalLinks.dial(phone) }
                }
                DarkButton(title: "Chat", icon: "bubble.left.and.bubble.right.fill") { router.push(.chat) }
            }
            .padding(.top, 12)
            Button(T("About us")) { router.push(.about) }
                .font(.sr(13, .bold)).foregroundStyle(Sr.goldDeep).padding(.vertical, 10)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(20)
        .background(Sr.goldSoft, in: RoundedRectangle(cornerRadius: 16))
    }
}

private struct CollectionCard: View {
    let title: String
    let subtitle: String
    let image: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            ZStack(alignment: .bottomLeading) {
                Sr.darkGradient
                if image.isBlank {
                    Image(systemName: "rosette").font(.system(size: 56)).foregroundStyle(Sr.gold.opacity(0.35))
                        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading).padding(20)
                } else {
                    RemoteImage(url: image)
                }
                LinearGradient(colors: [.clear, Color(hex: 0x080706, opacity: 0.9)], startPoint: .top, endPoint: .bottom)
                VStack(alignment: .leading, spacing: 2) {
                    Text(T(subtitle).uppercased()).font(.sr(10, .bold)).foregroundStyle(Sr.gold).lineLimit(1)
                    Text(T(title)).font(.sr(17, .semibold)).foregroundStyle(.white).lineLimit(2).multilineTextAlignment(.leading)
                }
                .padding(14)
                Image(systemName: "arrow.right").font(.system(size: 14, weight: .bold)).foregroundStyle(Sr.night)
                    .frame(width: 32, height: 32).background(Sr.gold, in: Circle())
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topTrailing).padding(12)
            }
            .frame(width: 164, height: 184)
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
        .buttonStyle(.plain)
    }
}

private struct ProductShelf: View {
    let section: HomeProductSection
    @Environment(Router.self) private var router

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader(eyebrow: section.subtitle, title: section.title, action: "View all") {
                router.openShop(query: section.query, metal: section.metal)
            }
            .padding(.horizontal, 18)
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(alignment: .top, spacing: 12) {
                    ForEach(section.products) { product in
                        ProductTile(title: product.title, category: product.category, price: product.price,
                                    oldPrice: product.oldPrice, image: product.image, inStock: product.isInStock,
                                    slug: product.slug)
                            .frame(width: 170)
                    }
                }
                .padding(.horizontal, 18)
            }
        }
    }
}
