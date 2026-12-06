import SwiftUI

// Building blocks matching the Android Compose components (GoldButton, Chip, Card, ...).

/// Text that follows the Hindi/English choice. Use plain Text for product names and admin text.
struct L: View {
    let value: String
    init(_ value: String) { self.value = value }
    var body: some View { Text(T(value)) }
}

struct Eyebrow: View {
    let text: String
    var color: Color = Sr.goldDeep

    var body: some View {
        Text(T(text).uppercased())
            .font(.sr(11, .bold))
            .tracking(1.2)
            .foregroundStyle(color)
    }
}

struct SectionHeader: View {
    let eyebrow: String
    let title: String
    var action: String?
    var onAction: () -> Void = {}

    var body: some View {
        HStack(alignment: .bottom) {
            VStack(alignment: .leading, spacing: 4) {
                Eyebrow(text: eyebrow)
                Text(T(title)).font(.sr(21, .semibold)).foregroundStyle(Sr.black)
            }
            Spacer()
            if let action {
                Button(T(action), action: onAction)
                    .font(.sr(13, .bold))
                    .foregroundStyle(Sr.goldDeep)
            }
        }
    }
}

struct GoldButton: View {
    let title: String
    var icon: String?
    var loading = false
    var enabled = true
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            ZStack {
                if loading {
                    ProgressView().tint(Sr.night)
                } else {
                    HStack(spacing: 8) {
                        if let icon { Image(systemName: icon).font(.system(size: 15, weight: .semibold)) }
                        Text(T(title)).font(.sr(14, .semibold)).multilineTextAlignment(.center)
                    }
                }
            }
            .foregroundStyle(Sr.night)
            .frame(maxWidth: .infinity, minHeight: 52)
            .padding(.horizontal, 12)
            .background(enabled ? Sr.goldButton : Sr.goldButtonDisabled, in: RoundedRectangle(cornerRadius: 12))
        }
        .buttonStyle(.plain)
        .disabled(!enabled || loading)
    }
}

struct DarkButton: View {
    let title: String
    var icon: String?
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 8) {
                if let icon { Image(systemName: icon).font(.system(size: 15, weight: .semibold)) }
                Text(T(title)).font(.sr(14, .semibold))
            }
            .foregroundStyle(Sr.gold)
            .frame(maxWidth: .infinity, minHeight: 52)
            .background(Sr.night, in: RoundedRectangle(cornerRadius: 12))
        }
        .buttonStyle(.plain)
    }
}

struct LineButton: View {
    let title: String
    var color: Color = Sr.black
    var fill = true
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(T(title))
                .font(.sr(14, .semibold))
                .foregroundStyle(color)
                .padding(.horizontal, 18)
                .frame(maxWidth: fill ? .infinity : nil, minHeight: 52)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(color.opacity(0.4), lineWidth: 1))
        }
        .buttonStyle(.plain)
    }
}

struct SrField: View {
    let label: String
    @Binding var text: String
    var secure = false
    var keyboard: UIKeyboardType = .default
    var multiline = false
    var capitalization: TextInputAutocapitalization = .sentences

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(T(label)).font(.sr(13, .medium)).foregroundStyle(Sr.text)
            Group {
                if secure {
                    SecureField("", text: $text)
                } else if multiline {
                    TextField("", text: $text, axis: .vertical).lineLimit(3...6)
                } else {
                    TextField("", text: $text)
                }
            }
            .font(.sr(15))
            .foregroundStyle(Sr.black)
            .keyboardType(keyboard)
            .textInputAutocapitalization(capitalization)
            .autocorrectionDisabled(keyboard != .default || secure)
            .padding(.horizontal, 14)
            .frame(minHeight: 50)
            .background(Sr.surface, in: RoundedRectangle(cornerRadius: 12))
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Sr.line, lineWidth: 1))
            .accessibilityLabel(T(label))
        }
    }
}

struct Chip: View {
    let title: String
    let selected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(T(title))
                .font(.sr(12, .semibold))
                .foregroundStyle(selected ? Sr.gold : Sr.black)
                .padding(.horizontal, 16)
                .frame(minHeight: 44)
                .background(selected ? Sr.night : Sr.surface, in: Capsule())
                .overlay(Capsule().stroke(selected ? Sr.black : Sr.line, lineWidth: 1))
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

struct RemoteImage: View {
    let url: String
    var contentMode: ContentMode = .fill

    /// Takes the size it is offered (never the photo's own size), so wide photos cannot
    /// push the layout wider than the screen.
    var body: some View {
        Color.clear
            .overlay { image }
            .clipped()
    }

    @ViewBuilder private var image: some View {
        if let link = URL(string: url), !url.isBlank {
            AsyncImage(url: link, transaction: Transaction(animation: .easeOut(duration: 0.2))) { phase in
                switch phase {
                case .success(let image):
                    image.resizable().aspectRatio(contentMode: contentMode)
                case .failure:
                    placeholder
                default:
                    Sr.cream
                }
            }
        } else {
            placeholder
        }
    }

    private var placeholder: some View {
        ZStack {
            Sr.goldSoft
            Text("SRB").font(.sr(18, .semibold)).foregroundStyle(Sr.goldDeep)
        }
    }
}

struct IconCircle: View {
    let systemName: String
    var dark = true
    var size: CGFloat = 44

    var body: some View {
        Image(systemName: systemName)
            .font(.system(size: size * 0.4, weight: .semibold))
            .foregroundStyle(dark ? Sr.gold : Sr.goldDeep)
            .frame(width: size, height: size)
            .background(dark ? Sr.night : Sr.goldSoft, in: Circle())
            .accessibilityHidden(true)
    }
}

struct StatusPill: View {
    let label: String
    let status: String

    var body: some View {
        let colors: (Color, Color) = switch status {
        case "confirmed", "delivered", "paid": (Color(hex: 0xE7F6EE), Sr.buy)
        case "rejected", "cancelled", "failed", "refunded": (Color(hex: 0xFDECEA), Sr.sell)
        case "packed", "shipped", "ready": (Color(hex: 0xE8F1FB), Color(hex: 0x1D5FA8))
        default: (Color(hex: 0xFFF4DB), Color(hex: 0x9A6700))
        }
        Text(T(label))
            .font(.sr(12, .bold))
            .foregroundStyle(colors.1)
            .padding(.horizontal, 12)
            .padding(.vertical, 5)
            .background(colors.0, in: Capsule())
    }
}

struct CardBox<Content: View>: View {
    var padding: CGFloat = 18
    var color: Color = Sr.surface
    @ViewBuilder let content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 0) { content }
            .padding(padding)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(color, in: RoundedRectangle(cornerRadius: 16))
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Sr.line, lineWidth: 1))
    }
}

struct LoadingView: View {
    var body: some View {
        ProgressView().tint(Sr.goldDeep).frame(maxWidth: .infinity).padding(40)
    }
}

struct EmptyStateView: View {
    let icon: String
    let title: String
    let message: String
    var action: String?
    var onAction: () -> Void = {}

    var body: some View {
        VStack(spacing: 0) {
            IconCircle(systemName: icon, dark: false, size: 64)
            Text(T(title)).font(.sr(22, .semibold)).foregroundStyle(Sr.black).padding(.top, 16)
            Text(T(message)).font(.sr(14)).foregroundStyle(Sr.text)
                .multilineTextAlignment(.center).padding(.top, 6)
            if let action {
                GoldButton(title: action, action: onAction).frame(width: 220).padding(.top, 18)
            }
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 40)
        .padding(.horizontal, 24)
    }
}

struct ErrorBox: View {
    let text: String

    var body: some View {
        Text(T(text))
            .font(.sr(13))
            .foregroundStyle(Sr.sell)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .background(Sr.errorBackground, in: RoundedRectangle(cornerRadius: 12))
    }
}

struct SummaryLine: View {
    let label: String
    let value: String
    var bold = false

    var body: some View {
        HStack {
            Text(T(label)).font(.sr(bold ? 16 : 14)).foregroundStyle(Sr.text)
            Spacer()
            Text(value).font(.sr(bold ? 18 : 14, .bold)).foregroundStyle(Sr.black)
        }
    }
}

struct LiveDot: View {
    let active: Bool

    var body: some View {
        let color = active ? Color(hex: 0x147D4E) : Color(hex: 0xB42318)
        HStack(spacing: 6) {
            Circle().fill(color).frame(width: 7, height: 7)
            Text(T(active ? "LIVE" : "OFFLINE")).font(.sr(11, .semibold)).foregroundStyle(color)
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 4)
        .background(color.opacity(0.12), in: Capsule())
        .accessibilityElement(children: .combine)
    }
}

struct AppLogo: View {
    var size: CGFloat = 40

    var body: some View {
        Image("AppLogo")
            .resizable()
            .scaledToFill()
            .frame(width: size, height: size)
            .clipShape(Circle())
            .accessibilityLabel("Shree Rudra Bullion")
    }
}

/// Inner-screen top bar with a back button, like TopBar() on Android.
struct TopBar<Actions: View>: View {
    let title: String
    let onBack: (() -> Void)?
    @ViewBuilder var actions: Actions

    var body: some View {
        HStack(spacing: 4) {
            if let onBack {
                Button(action: onBack) {
                    Image(systemName: "chevron.left")
                        .font(.system(size: 18, weight: .semibold))
                        .foregroundStyle(Sr.black)
                        .frame(width: 44, height: 44)
                }
                .accessibilityLabel(T("Back"))
            } else {
                Spacer().frame(width: 12)
            }
            Text(T(title)).font(.sr(22, .semibold)).foregroundStyle(Sr.black).lineLimit(1)
            Spacer()
            actions
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 6)
        .background(Sr.surface)
    }
}

extension TopBar where Actions == EmptyView {
    init(title: String, onBack: (() -> Void)?) {
        self.init(title: title, onBack: onBack) { EmptyView() }
    }
}

struct Divider1: View {
    var body: some View { Rectangle().fill(Sr.line).frame(height: 1) }
}

/// Scrolling one-line ticker used for the admin's rate marquees.
struct Marquee: View {
    let text: String
    @State private var width: CGFloat = 0
    @State private var offset: CGFloat = 0

    var body: some View {
        GeometryReader { geometry in
            Text(text)
                .font(.sr(14, .semibold))
                .foregroundStyle(Sr.marqueeText)
                .fixedSize()
                .background(GeometryReader { inner in
                    Color.clear.onAppear { width = inner.size.width }
                })
                .offset(x: offset)
                .onAppear { start(container: geometry.size.width) }
                .onChange(of: text) { _, _ in start(container: geometry.size.width) }
        }
        .frame(height: 22)
        .clipped()
        .padding(.horizontal, 16)
        .padding(.vertical, 9)
        .background(Sr.night)
        .accessibilityElement()
        .accessibilityLabel(text)
    }

    private func start(container: CGFloat) {
        offset = container
        let distance = container + max(width, 200)
        withAnimation(.linear(duration: Double(distance / 40)).repeatForever(autoreverses: false)) {
            offset = -max(width, 200)
        }
    }
}

@MainActor
func hideKeyboard() {
    UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
}
