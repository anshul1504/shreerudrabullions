import SwiftUI

@main
struct ShreeRudraBullionApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(SessionStore.shared)
                .environment(CartStore.shared)
                .environment(Router.shared)
                .environment(Preferences.shared)
                .tint(Sr.goldDeep)
                .dynamicTypeSize(...DynamicTypeSize.xxLarge)
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .background {
                ApprovalChecker.schedule()
            }
        }
    }
}

/// Splash, then straight into the app. Guests can browse everything; login is a popup.
struct RootView: View {
    @Environment(Preferences.self) private var preferences
    @State private var showSplash = true

    var body: some View {
        ZStack {
            MainShell()
            if showSplash {
                SplashView().transition(.opacity).zIndex(1)
            }
            if let required = UpdateGate.shared.required {
                UpdateRequiredView(required: required).zIndex(2)
            }
        }
        .preferredColorScheme(showSplash ? .dark : preferences.colorScheme)
        .animation(.easeInOut(duration: 0.3), value: showSplash)
        .task {
            #if DEBUG
            // Screenshot helper: `-startTab rates` / `-startRoute product:<slug>` launch arguments.
            if let tab = UserDefaults.standard.string(forKey: "startTab").flatMap(Tab.init(rawValue:)) {
                Router.shared.open(tab)
            }
            if let route = UserDefaults.standard.string(forKey: "startRoute") {
                let parts = route.split(separator: ":", maxSplits: 1).map(String.init)
                switch parts.first {
                case "product": Router.shared.push(.product(parts.last ?? ""))
                case "chat": Router.shared.push(.chat)
                case "about": Router.shared.push(.about)
                case "contact": Router.shared.push(.contact)
                case "orders": Router.shared.push(.orders)
                case "bookings": Router.shared.push(.bookings)
                case "checkout": Router.shared.push(.checkout)
                case "login": Router.shared.requireLogin("Login or create a free account.") {}
                default: break
                }
            }
            #endif
            try? await Task.sleep(for: .milliseconds(1300))
            showSplash = false
        }
    }
}

struct SplashView: View {
    var body: some View {
        ZStack {
            Sr.night.ignoresSafeArea()
            Color.clear.overlay { Image("SplashBackground").resizable().scaledToFill().opacity(0.25) }.clipped().ignoresSafeArea()
            VStack(spacing: 0) {
                AppLogo(size: 150)
                Text("Shree Rudra").font(.sr(34, .semibold)).foregroundStyle(Sr.gold).padding(.top, 24)
                Text("BULLION & JEWELS").font(.sr(13, .bold)).foregroundStyle(.white.opacity(0.8))
            }
            VStack {
                Spacer()
                Text("Developed by The Webfix").font(.sr(12)).foregroundStyle(.white.opacity(0.5)).padding(.bottom, 24)
            }
        }
    }
}

struct MainShell: View {
    @Environment(Router.self) private var router
    @Environment(SessionStore.self) private var session

    var body: some View {
        @Bindable var router = router
        NavigationStack(path: $router.path) {
            VStack(spacing: 0) {
                Group {
                    switch router.tab {
                    case .home: HomeView()
                    case .shop: ShopView()
                    case .rates: RatesView()
                    case .cart: CartView()
                    case .account: AccountView()
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                BottomTabs()
            }
            .background(Sr.cream)
            .toolbar(.hidden, for: .navigationBar)
            .navigationDestination(for: Route.self) { route in
                Group {
                    switch route {
                    case .product(let slug): ProductView(slug: slug)
                    case .checkout: CheckoutView()
                    case .order(let id, let placed): OrderView(id: id, placed: placed)
                    case .orders: OrdersView()
                    case .bookings: BookingsView()
                    case .addresses: AddressesView()
                    case .about: AboutView()
                    case .contact: ContactView()
                    case .chat: ChatView()
                    case .deleteAccount: DeleteAccountView()
                    }
                }
                .toolbar(.hidden, for: .navigationBar)
                .background(Sr.cream)
            }
        }
        .sheet(item: $router.authRequest) { request in
            AuthSheet(reason: request.reason) {
                // Close the popup once, then continue after it has gone, so a screen
                // pushed by the action is not lost in the dismiss animation.
                router.authRequest = nil
                Task {
                    try? await Task.sleep(for: .milliseconds(450))
                    request.action()
                }
            }
            .presentationDetents([.large])
        }
        .overlay(alignment: .bottom) {
            if let toast = router.toast {
                Text(T(toast))
                    .font(.sr(14, .medium))
                    .foregroundStyle(.white)
                    .padding(.horizontal, 16)
                    .padding(.vertical, 12)
                    .background(Sr.night, in: RoundedRectangle(cornerRadius: 12))
                    .padding(.bottom, 96)
                    .padding(.horizontal, 20)
                    .transition(.move(edge: .bottom).combined(with: .opacity))
            }
        }
        .animation(.easeInOut(duration: 0.2), value: router.toast)
        .onChange(of: session.signedOutMessage) { _, message in
            if !message.isEmpty {
                router.show(message)
                session.signedOutMessage = ""
            }
        }
    }
}

struct BottomTabs: View {
    @Environment(Router.self) private var router
    @Environment(CartStore.self) private var cart

    var body: some View {
        HStack(alignment: .bottom, spacing: 0) {
            ForEach(Tab.allCases, id: \.self) { tab in
                let selected = router.tab == tab
                let isRates = tab == .rates
                Button {
                    if tab == .shop { router.openShop() } else { router.open(tab) }
                } label: {
                    VStack(spacing: 3) {
                        ZStack(alignment: .topTrailing) {
                            Image(systemName: selected && !isRates ? tab.icon + ".fill" : tab.icon)
                                .font(.system(size: isRates ? 21 : 19, weight: .medium))
                                .foregroundStyle(isRates ? Sr.night : (selected ? Sr.goldDeep : Sr.text))
                                .frame(width: isRates ? 48 : 34, height: isRates ? 48 : 34)
                                .background(
                                    isRates ? AnyShapeStyle(Sr.gold) : AnyShapeStyle(selected ? Sr.goldSoft : .clear),
                                    in: RoundedRectangle(cornerRadius: isRates ? 24 : 12)
                                )
                                .overlay {
                                    if isRates { Circle().stroke(Sr.surface, lineWidth: 3) }
                                }
                                .shadow(color: isRates ? .black.opacity(0.18) : .clear, radius: 5, y: 2)
                            if tab == .cart && cart.count > 0 {
                                Text(cart.count > 99 ? "99+" : "\(cart.count)")
                                    .font(.sr(10, .bold))
                                    .foregroundStyle(.white)
                                    .padding(.horizontal, 5)
                                    .frame(minWidth: 18, minHeight: 18)
                                    .background(Sr.goldDeep, in: Capsule())
                                    .offset(x: 6, y: -4)
                            }
                        }
                        Text(T(tab.label))
                            .font(.sr(11, selected || isRates ? .semibold : .medium))
                            .foregroundStyle(selected || isRates ? Sr.black : Sr.text)
                            .lineLimit(1)
                    }
                    .frame(maxWidth: .infinity)
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(T(tab.label))
                .accessibilityAddTraits(selected ? .isSelected : [])
            }
        }
        .padding(.horizontal, 8)
        .padding(.top, 6)
        .padding(.bottom, 4)
        .background(Sr.surface.shadow(.drop(color: .black.opacity(0.06), radius: 6, y: -2)), ignoresSafeAreaEdges: .bottom)
    }
}
