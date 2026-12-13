import SwiftUI

/// Full-screen block shown when the server says this build is no longer supported.
struct UpdateRequiredView: View {
    let required: UpdateGate.Required
    @Environment(\.openURL) private var openURL

    private var message: String {
        required.message.isEmpty
            ? "नया अपडेट उपलब्ध है। ऐप चलाने के लिए कृपया ऐप अपडेट करें।\nA new version is available. Please update the app to continue."
            : required.message
    }

    var body: some View {
        ZStack {
            Sr.night.ignoresSafeArea()
            VStack(spacing: 0) {
                AppLogo(size: 110)
                Text("Update required")
                    .font(.sr(28, .semibold))
                    .foregroundStyle(Sr.gold)
                    .padding(.top, 28)
                Text("अपडेट ज़रूरी है")
                    .font(.sr(16, .bold))
                    .foregroundStyle(.white.opacity(0.85))
                Text(message)
                    .font(.sr(15))
                    .foregroundStyle(.white.opacity(0.75))
                    .multilineTextAlignment(.center)
                    .padding(.top, 16)
                Button {
                    openURL(required.storeURL)
                } label: {
                    Text("Update now · अभी अपडेट करें")
                        .font(.sr(16, .bold))
                        .foregroundStyle(Sr.night)
                        .frame(maxWidth: .infinity, minHeight: 54)
                        .background(Sr.gold, in: RoundedRectangle(cornerRadius: 14))
                }
                .buttonStyle(.plain)
                .padding(.top, 32)
                .accessibilityIdentifier("update-now")
            }
            .padding(.horizontal, 32)
        }
        .preferredColorScheme(.dark)
    }
}
