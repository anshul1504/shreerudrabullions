import SwiftUI

private var siteURL: String {
    AppConfig.apiBaseURL.absoluteString.components(separatedBy: "api/").first ?? "https://shreerudrabullion.com/"
}

struct AccountView: View {
    @Environment(Router.self) private var router
    @Environment(SessionStore.self) private var session
    @Environment(Preferences.self) private var preferences
    @State private var confirmLogout = false

    var body: some View {
        @Bindable var preferences = preferences
        ScrollView {
            VStack(spacing: 0) {
                VStack(alignment: .leading, spacing: 16) {
                    HStack(spacing: 14) {
                        AppLogo(size: 58)
                        VStack(alignment: .leading, spacing: 2) {
                            if session.isLoggedIn {
                                Text(T("Hello, \(session.userName)")).font(.sr(22, .semibold)).foregroundStyle(.white)
                                Text("+91 \(session.mobile)").font(.sr(13)).foregroundStyle(.white.opacity(0.7))
                            } else {
                                Text(T("Welcome")).font(.sr(24, .semibold)).foregroundStyle(.white)
                                Text(T("Login to book, order and track.")).font(.sr(13)).foregroundStyle(.white.opacity(0.7))
                            }
                        }
                        Spacer()
                    }
                    if !session.isLoggedIn {
                        GoldButton(title: "Login / Create Account") { router.requireLogin("Login or create a free account.") {} }
                    }
                }
                .padding(22)
                .background(Sr.darkGradient)

                VStack(spacing: 12) {
                    CardBox(padding: 8) {
                        HStack {
                            Menu {
                                Picker(T("Theme"), selection: $preferences.theme) {
                                    Text(T("System")).tag(Preferences.Theme.system)
                                    Text(T("Light")).tag(Preferences.Theme.light)
                                    Text(T("Dark")).tag(Preferences.Theme.dark)
                                }
                            } label: {
                                preferenceLabel(icon: preferences.theme == .dark ? "moon.fill" : (preferences.theme == .light ? "sun.max.fill" : "circle.lefthalf.filled"),
                                                text: T(preferences.theme.rawValue.capitalizedFirst))
                            }
                            Menu {
                                Picker(T("Language"), selection: $preferences.hindi) {
                                    Text("English").tag(false)
                                    Text("हिन्दी").tag(true)
                                }
                            } label: {
                                preferenceLabel(icon: "character.bubble", text: preferences.hindi ? "हिन्दी" : "English")
                            }
                        }
                    }
                    MenuGroup {
                        MenuRow(icon: "bag.fill", label: "My Orders") { router.requireLogin("Login to see your orders.") { router.push(.orders) } }
                        MenuRow(icon: "chart.line.uptrend.xyaxis", label: "Rate Bookings") { router.requireLogin("Login to see your bookings.") { router.push(.bookings) } }
                        MenuRow(icon: "mappin.and.ellipse", label: "Saved Addresses", last: true) { router.requireLogin("Login to manage addresses.") { router.push(.addresses) } }
                    }
                    MenuGroup {
                        MenuRow(icon: "headset", label: "Chat With Us") { router.push(.chat) }
                        MenuRow(icon: "phone.fill", label: "Contact & Support") { router.push(.contact) }
                        MenuRow(icon: "info.circle.fill", label: "About Us") { router.push(.about) }
                        MenuRow(icon: "lock.doc.fill", label: "Privacy Policy", last: true) {
                            if let url = URL(string: siteURL + "privacy-policy/") { UIApplication.shared.open(url) }
                        }
                    }
                    if session.isLoggedIn {
                        MenuGroup {
                            MenuRow(icon: "rectangle.portrait.and.arrow.right", label: "Logout", last: true) { confirmLogout = true }
                        }
                        // Apple requires accounts created in the app to be deletable from the app.
                        Button(T("Delete Account")) { router.push(.deleteAccount) }
                            .font(.sr(12)).foregroundStyle(Sr.text).padding(.vertical, 6)
                    }
                    Text("Version \(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "") · Developed by The Webfix")
                        .font(.sr(11)).foregroundStyle(Sr.text)
                }
                .padding(16)
            }
        }
        .background(Sr.cream)
        .alert(T("Logout?"), isPresented: $confirmLogout) {
            Button(T("Cancel"), role: .cancel) {}
            Button(T("Logout"), role: .destructive) { session.clear() }
        } message: {
            Text(T("You can keep browsing rates and products as a guest."))
        }
    }

    private func preferenceLabel(icon: String, text: String) -> some View {
        HStack(spacing: 8) {
            Image(systemName: icon).foregroundStyle(Sr.goldDeep)
            Text(text).font(.sr(13)).foregroundStyle(Sr.black)
            Image(systemName: "chevron.down").font(.system(size: 11)).foregroundStyle(Sr.text)
        }
        .frame(maxWidth: .infinity, minHeight: 44)
    }
}

private struct MenuGroup<Content: View>: View {
    @ViewBuilder let content: Content
    var body: some View {
        VStack(spacing: 0) { content }
            .background(Sr.surface, in: RoundedRectangle(cornerRadius: 16))
    }
}

private struct MenuRow: View {
    let icon: String
    let label: String
    var last = false
    let action: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            Button(action: action) {
                HStack(spacing: 12) {
                    IconCircle(systemName: icon, dark: false, size: 38)
                    Text(T(label)).font(.sr(14, .medium)).foregroundStyle(Sr.black)
                    Spacer()
                    Image(systemName: "chevron.right").font(.system(size: 13, weight: .semibold)).foregroundStyle(Sr.text)
                }
                .padding(.horizontal, 16)
                .padding(.vertical, 12)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            if !last { Rectangle().fill(Sr.line).frame(height: 1).padding(.leading, 66) }
        }
    }
}

/// Loads a list for a signed-in screen, with retry and an empty state.
private struct LoadList<Item: Identifiable, Row: View, Empty: View>: View {
    let title: String
    let load: () async throws -> [Item]
    @ViewBuilder let empty: Empty
    @ViewBuilder let row: (Item, @escaping () -> Void) -> Row

    @Environment(Router.self) private var router
    @State private var items: [Item]?
    @State private var error = ""
    @State private var version = 0

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: title, onBack: { router.pop() })
            Group {
                if !error.isEmpty {
                    VStack(spacing: 12) {
                        ErrorBox(text: error)
                        LineButton(title: "Try again") { version += 1 }
                    }
                    .padding(16)
                    Spacer()
                } else if let items {
                    if items.isEmpty {
                        empty
                        Spacer()
                    } else {
                        ScrollView {
                            LazyVStack(spacing: 12) {
                                ForEach(items) { item in row(item) { version += 1 } }
                            }
                            .padding(16)
                        }
                        .refreshable { version += 1 }
                    }
                } else {
                    LoadingView()
                    Spacer()
                }
            }
        }
        .background(Sr.cream)
        .task(id: version) {
            error = ""
            do { items = try await load() } catch {
                self.error = ErrorMessage.api(error, fallback: "Something went wrong. Please try again.")
            }
        }
    }
}

struct OrdersView: View {
    @Environment(Router.self) private var router

    var body: some View {
        LoadList(title: "My Orders", load: { try await API.orders() }) {
            EmptyStateView(icon: "bag.fill", title: "No orders yet", message: "Your jewellery and bullion orders will show here.",
                           action: "Start Shopping") { router.openShop() }
        } row: { order, _ in
            Button { router.push(.order(id: order.id, placed: false)) } label: {
                CardBox {
                    HStack {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(order.number).font(.sr(18, .semibold)).foregroundStyle(Sr.black)
                            Text("\(order.itemCount) item(s) · \(order.fulfilmentLabel)").font(.sr(12)).foregroundStyle(Sr.text)
                        }
                        Spacer()
                        StatusPill(label: order.statusLabel, status: order.status)
                    }
                    HStack {
                        Text(T("Payment: \(order.paymentStatusLabel)")).font(.sr(12)).foregroundStyle(Sr.text)
                        Spacer()
                        Text(Money.rupees(order.total)).font(.sr(15, .bold)).foregroundStyle(Sr.black)
                    }
                    .padding(.top, 8)
                }
            }
            .buttonStyle(.plain)
        }
    }
}

struct BookingsView: View {
    @Environment(Router.self) private var router

    var body: some View {
        LoadList(title: "Rate Bookings", load: { try await API.bookings() }) {
            EmptyStateView(icon: "chart.line.uptrend.xyaxis", title: "No bookings yet", message: "Book gold or silver at the live rate.",
                           action: "Go To Live Rates") { router.open(.rates) }
        } row: { booking, reload in
            CardBox {
                HStack(spacing: 8) {
                    Text(booking.sideLabel.uppercased()).font(.sr(11, .bold)).foregroundStyle(.white)
                        .padding(.horizontal, 10).padding(.vertical, 3)
                        .background(booking.side == "buy" ? Sr.buy : Sr.sell, in: Capsule())
                    Text(booking.rateLabel).font(.sr(17, .semibold)).foregroundStyle(Sr.black)
                    Spacer()
                    StatusPill(label: booking.statusLabel, status: booking.status)
                }
                HStack {
                    figure("Quantity", Money.grams(booking.quantityGrams))
                    figure("Rate / \(booking.unit)", Money.rate(booking.rate))
                    figure("Amount", Money.rupees(booking.amount).replacingOccurrences(of: ",", with: ""))
                }
                .padding(.top, 10)
                if !booking.adminNote.isBlank {
                    Text(booking.adminNote).font(.sr(12)).foregroundStyle(Sr.black).padding(.top, 8)
                }
                if booking.status == "pending" {
                    Button(T("Cancel booking")) {
                        Task {
                            _ = try? await API.cancelBooking(booking.id)
                            reload()
                        }
                    }
                    .font(.sr(13, .bold)).foregroundStyle(Sr.sell).padding(.top, 8)
                }
            }
        }
    }

    private func figure(_ label: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(T(label).uppercased()).font(.sr(10, .bold)).foregroundStyle(Sr.text)
            Text(value).font(.sr(14, .bold)).foregroundStyle(Sr.black).lineLimit(1).minimumScaleFactor(0.8)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct AddressesView: View {
    var body: some View {
        LoadList(title: "Saved Addresses", load: { try await API.addresses() }) {
            EmptyStateView(icon: "mappin.and.ellipse", title: "No saved addresses", message: "Addresses you use at checkout are saved here.")
        } row: { address, reload in
            CardBox {
                Text(address.name).font(.sr(17, .semibold)).foregroundStyle(Sr.black)
                Text(address.phone).font(.sr(13)).foregroundStyle(Sr.black)
                Text(address.summary).font(.sr(13)).foregroundStyle(Sr.text)
                Button(T("Delete")) {
                    Task {
                        try? await API.deleteAddress(address.id)
                        reload()
                    }
                }
                .font(.sr(13, .bold)).foregroundStyle(Sr.sell).padding(.top, 8)
            }
        }
    }
}

// MARK: - About / contact

struct AboutView: View {
    @Environment(Router.self) private var router
    @State private var about: AboutInfo?

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "About Us", onBack: { router.pop() })
            if let a = about {
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        ZStack(alignment: .bottomLeading) {
                            RemoteImage(url: a.whoImage.ifBlank(a.headerBackground))
                            LinearGradient(colors: [.clear, Color(hex: 0x080706, opacity: 0.9)], startPoint: .top, endPoint: .bottom)
                            VStack(alignment: .leading, spacing: 2) {
                                Eyebrow(text: a.whoSubtitle.ifBlank("Who we are"), color: Sr.gold)
                                Text(a.whoTitle.ifBlank("Shree Rudra Bullion & Jewels")).font(.sr(24, .semibold)).foregroundStyle(.white)
                            }
                            .padding(18)
                        }
                        .frame(height: 220)
                        .clipShape(RoundedRectangle(cornerRadius: 16))
                        Text(HTMLText.plainText(a.whoDescription)).font(.sr(15)).foregroundStyle(Sr.text)
                        HStack(spacing: 10) {
                            ForEach([("Live", "Rates every 3s"), ("999", "Pure gold & silver"), ("100%", "Transparent")], id: \.0) { big, small in
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(big).font(.sr(22, .semibold)).foregroundStyle(Sr.black)
                                    Text(T(small)).font(.sr(11)).foregroundStyle(Sr.text)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .padding(12)
                                .background(Sr.surface, in: RoundedRectangle(cornerRadius: 16))
                            }
                        }
                        ForEach([("lock.fill", a.missionTitle.ifBlank("Our Mission"), a.missionText),
                                 ("info.circle.fill", a.visionTitle.ifBlank("Our Vision"), a.visionText)], id: \.1) { icon, title, body in
                            VStack(alignment: .leading, spacing: 6) {
                                IconCircle(systemName: icon, dark: false)
                                Text(T(title)).font(.sr(22, .semibold)).foregroundStyle(.white).padding(.top, 4)
                                Text(HTMLText.plainText(body)).font(.sr(14)).foregroundStyle(.white.opacity(0.8))
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(20)
                            .background(Sr.darkGradient, in: RoundedRectangle(cornerRadius: 22))
                        }
                    }
                    .padding(16)
                }
            } else {
                LoadingView()
                Spacer()
            }
        }
        .background(Sr.cream)
        .task { about = try? await API.about() }
    }
}

struct ContactView: View {
    @Environment(Router.self) private var router
    @Environment(SessionStore.self) private var session
    @State private var info: ContactInfo?
    @State private var email = ""
    @State private var message = ""
    @State private var sending = false
    @State private var error = ""

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Contact & Support", onBack: { router.pop() })
            ScrollView {
                VStack(spacing: 12) {
                    let phones = (info?.footerPhoneNumbers ?? []).isEmpty ? [info?.phone ?? ""].filter { !$0.isBlank } : (info?.footerPhoneNumbers ?? [])
                    if !(info?.bookingPhoneNumbers ?? []).isEmpty || !(info?.helpPhoneNumbers ?? []).isEmpty {
                        CardBox { TradingContacts(booking: info?.bookingPhoneNumbers ?? [], help: info?.helpPhoneNumbers ?? []) }
                    } else {
                        ForEach(phones, id: \.self) { phone in
                            Button { ExternalLinks.dial(phone) } label: {
                                CardBox {
                                    HStack(spacing: 12) {
                                        IconCircle(systemName: "phone.fill")
                                        VStack(alignment: .leading, spacing: 0) {
                                            Text(T("Call the desk")).font(.sr(12)).foregroundStyle(Sr.text)
                                            Text(phone).font(.sr(16, .bold)).foregroundStyle(Sr.black)
                                        }
                                        Spacer()
                                    }
                                }
                            }
                            .buttonStyle(.plain)
                        }
                    }
                    if let phone = phones.first {
                        GoldButton(title: "Chat on WhatsApp") {
                            ExternalLinks.whatsApp(phone, text: "Hello, I need help with Shree Rudra Bullion.")
                        }
                    }
                    if let address = info?.address, !address.isBlank {
                        CardBox {
                            HStack(spacing: 12) {
                                IconCircle(systemName: "mappin.and.ellipse")
                                Text(address).font(.sr(14)).foregroundStyle(Sr.black)
                            }
                        }
                    }
                    CardBox {
                        Text(T("Send us a message")).font(.sr(19, .semibold)).foregroundStyle(Sr.black)
                        VStack(spacing: 8) {
                            if !error.isEmpty { ErrorBox(text: error) }
                            SrField(label: "Email (optional)", text: $email, keyboard: .emailAddress, capitalization: .never)
                            SrField(label: "How can we help?", text: $message, multiline: true)
                            GoldButton(title: "Send", loading: sending) { send() }.padding(.top, 4)
                        }
                        .padding(.top, 10)
                    }
                }
                .padding(16)
            }
            .scrollDismissesKeyboard(.interactively)
        }
        .background(Sr.cream)
        .task { info = try? await API.contact() }
    }

    private func send() {
        guard !message.isBlank else { error = "Write your message."; return }
        router.requireLogin("Login to send a message to the desk.") {
            sending = true
            Task {
                defer { sending = false }
                do {
                    _ = try await API.submitContact(ContactRequest(
                        name: session.userName, email: email.ifBlank("noreply@shreerudrabullion.com"),
                        phone: session.mobile, message: message.trimmingCharacters(in: .whitespacesAndNewlines)))
                    message = ""
                    error = ""
                    router.show("Message sent. We will get back to you soon.")
                } catch {
                    self.error = ErrorMessage.api(error, fallback: "Could not send the message.")
                }
            }
        }
    }
}

// MARK: - Chat

private struct ChatMessage: Identifiable {
    let id = UUID()
    let fromUser: Bool
    let text: String
    var links: [ChatLink] = []
    var products: [ProductItem] = []
}

struct ChatView: View {
    @Environment(Router.self) private var router
    @State private var messages = [ChatMessage(fromUser: false, text: "Namaste! I am the Shree Rudra assistant. Ask me about today's rates, booking, orders, timings or products.")]
    @State private var suggestions = ["Gold rate today", "How to book?", "My order status", "Store timings"]
    @State private var input = ""
    @State private var typing = false

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Chat With Us", onBack: { router.pop() })
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(spacing: 10) {
                        ForEach(messages) { message in bubble(message).id(message.id) }
                        if typing {
                            Text(T("Typing...")).font(.sr(13)).foregroundStyle(Sr.text)
                                .frame(maxWidth: .infinity, alignment: .leading).id("typing")
                        }
                    }
                    .padding(16)
                }
                .onChange(of: messages.count) { _, _ in
                    withAnimation { proxy.scrollTo(messages.last?.id, anchor: .bottom) }
                }
                .scrollDismissesKeyboard(.interactively)
            }
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(suggestions, id: \.self) { suggestion in
                        Chip(title: suggestion, selected: false) { send(suggestion) }
                    }
                }
                .padding(.horizontal, 12)
            }
            .padding(.vertical, 6)
            HStack(spacing: 8) {
                TextField(T("Type your question..."), text: $input)
                    .font(.sr(15))
                    .padding(.horizontal, 16)
                    .frame(minHeight: 46)
                    .background(Sr.cream, in: Capsule())
                    .submitLabel(.send)
                    .onSubmit { send(input) }
                Button { send(input) } label: {
                    Image(systemName: "paperplane.fill").foregroundStyle(.white)
                        .frame(width: 46, height: 46).background(Sr.goldButton, in: Circle())
                }
                .accessibilityLabel(T("Send"))
            }
            .padding(12)
            .background(Sr.surface)
        }
        .background(Sr.cream)
    }

    private func bubble(_ message: ChatMessage) -> some View {
        VStack(alignment: message.fromUser ? .trailing : .leading, spacing: 6) {
            Text(message.text)
                .font(.sr(14))
                .foregroundStyle(message.fromUser ? .white : Sr.black)
                .padding(.horizontal, 14)
                .padding(.vertical, 10)
                .background(message.fromUser ? Sr.night : Sr.surface, in: RoundedRectangle(cornerRadius: 18))
                .frame(maxWidth: 300, alignment: message.fromUser ? .trailing : .leading)
            ForEach(message.products) { product in
                Button { router.push(.product(product.slug)) } label: {
                    HStack(spacing: 10) {
                        RemoteImage(url: product.image).frame(width: 44, height: 44).clipShape(RoundedRectangle(cornerRadius: 10))
                        VStack(alignment: .leading, spacing: 0) {
                            Text(product.title).font(.sr(13, .bold)).foregroundStyle(Sr.black).lineLimit(1)
                            Text(Money.rupees(product.price)).font(.sr(12, .bold)).foregroundStyle(Sr.goldDeep)
                        }
                        Spacer()
                    }
                    .padding(8)
                    .frame(maxWidth: 300)
                    .background(Sr.surface, in: RoundedRectangle(cornerRadius: 14))
                }
                .buttonStyle(.plain)
            }
            ForEach(message.links, id: \.self) { link in
                Button(link.label) { open(link.url) }
                    .font(.sr(13, .bold)).foregroundStyle(Sr.goldDeep)
                    .padding(.horizontal, 14).padding(.vertical, 7)
                    .background(Sr.goldSoft, in: Capsule())
            }
        }
        .frame(maxWidth: .infinity, alignment: message.fromUser ? .trailing : .leading)
    }

    private func send(_ text: String) {
        let clean = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !clean.isEmpty, !typing else { return }
        messages.append(ChatMessage(fromUser: true, text: clean))
        input = ""
        typing = true
        Task {
            defer { typing = false }
            do {
                let reply = try await API.chat(clean)
                messages.append(ChatMessage(fromUser: false, text: reply.reply, links: reply.links, products: reply.products))
                if !reply.suggestions.isEmpty { suggestions = reply.suggestions }
            } catch {
                messages.append(ChatMessage(fromUser: false, text: ErrorMessage.api(error, fallback: "I could not reach the desk right now. Please try again.")))
            }
        }
    }

    /// Chat links point at website pages; open the matching app screen instead.
    private func open(_ url: String) {
        let path = url.hasPrefix("app://") ? "/" + url.dropFirst("app://".count) : url
        let query = URLComponents(string: path)?.queryItems?.first { $0.name == "q" }?.value ?? ""
        switch true {
        case path.hasPrefix("/rates"), path.hasPrefix("/bullion-rates"): router.open(.rates)
        case path.hasPrefix("/account/#bookings"), path.hasPrefix("/bookings"):
            router.requireLogin("Login to see your bookings.") { router.push(.bookings) }
        case path.hasPrefix("/orders/"):
            if let id = Int(path.dropFirst("/orders/".count).trimmingCharacters(in: CharacterSet(charactersIn: "/"))) {
                router.requireLogin("Login to see your order.") { router.push(.order(id: id, placed: false)) }
            }
        case path.hasPrefix("/orders"): router.requireLogin("Login to see your orders.") { router.push(.orders) }
        case path.hasPrefix("/account"): router.open(.account)
        case path.hasPrefix("/category"), path.hasPrefix("/shop"): router.openShop(query: query)
        case path.hasPrefix("/product/"):
            router.push(.product(path.dropFirst("/product/".count).trimmingCharacters(in: CharacterSet(charactersIn: "/"))))
        case path.hasPrefix("/cart"): router.open(.cart)
        case path.hasPrefix("/contact"): router.push(.contact)
        case path.hasPrefix("/"):
            if let link = URL(string: siteURL + path.dropFirst()) { UIApplication.shared.open(link) }
        default:
            if let link = URL(string: url) { UIApplication.shared.open(link) }
        }
    }
}

// MARK: - Delete account

struct DeleteAccountView: View {
    @Environment(Router.self) private var router
    @Environment(SessionStore.self) private var session
    @State private var password = ""
    @State private var error = ""
    @State private var loading = false

    var body: some View {
        VStack(spacing: 0) {
            TopBar(title: "Delete Account", onBack: { router.pop() })
            VStack(spacing: 12) {
                CardBox {
                    Text(T("This permanently deletes your account.")).font(.sr(19, .semibold)).foregroundStyle(Sr.black)
                    Text(T("Your login and saved details are removed. Enter your password to confirm."))
                        .font(.sr(14)).foregroundStyle(Sr.text).padding(.top, 6)
                }
                if !error.isEmpty { ErrorBox(text: error) }
                SrField(label: "Current password", text: $password, secure: true, capitalization: .never)
                LineButton(title: loading ? "Deleting..." : "Delete My Account", color: Sr.sell) {
                    guard !password.isEmpty else { error = "Enter your password."; return }
                    loading = true
                    Task {
                        defer { loading = false }
                        do {
                            _ = try await API.deleteAccount(DeleteAccountRequest(currentPassword: password))
                            session.clear()
                            router.open(.home)
                        } catch {
                            self.error = ErrorMessage.api(error, fallback: "Could not delete the account.")
                        }
                    }
                }
                Spacer()
            }
            .padding(16)
        }
        .background(Sr.cream)
    }
}
