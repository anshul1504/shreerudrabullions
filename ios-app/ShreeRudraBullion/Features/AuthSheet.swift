import SwiftUI

/// Login / create-account popup, shown whenever a guest does something that needs an account.
struct AuthSheet: View {
    let reason: String
    let onDone: () -> Void

    @State private var signup = false
    @State private var name = ""
    @State private var mobile = ""
    @State private var password = ""
    @State private var confirm = ""
    @State private var showPassword = false
    @State private var loading = false
    @State private var error = ""

    var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                AppLogo(size: 64).padding(.top, 24)
                Text(T(signup ? "Create Your Account" : "Welcome Back"))
                    .font(.sr(26, .semibold)).foregroundStyle(Sr.black).padding(.top, 10)
                Text(T(reason)).font(.sr(14)).foregroundStyle(Sr.text)
                    .multilineTextAlignment(.center).padding(.top, 4)

                HStack(spacing: 0) {
                    modeButton("Login", isSignup: false)
                    modeButton("Create account", isSignup: true)
                }
                .padding(4)
                .background(Sr.cream, in: Capsule())
                .padding(.top, 18)

                VStack(spacing: 10) {
                    if !error.isEmpty { ErrorBox(text: error) }
                    if signup { SrField(label: "Full name", text: $name, capitalization: .words) }
                    SrField(label: "Mobile number", text: $mobile, keyboard: .phonePad)
                        .onChange(of: mobile) { _, value in
                            let digits = String(value.filter(\.isNumber).prefix(10))
                            if digits != value { mobile = digits }
                        }
                    ZStack(alignment: .bottomTrailing) {
                        SrField(label: "Password", text: $password, secure: !showPassword, capitalization: .never)
                        Button { showPassword.toggle() } label: {
                            Image(systemName: showPassword ? "eye.slash" : "eye")
                                .foregroundStyle(Sr.text).frame(width: 44, height: 50)
                        }
                        .accessibilityLabel(T("Show password"))
                    }
                    if signup {
                        SrField(label: "Confirm password", text: $confirm, secure: !showPassword, capitalization: .never)
                    }
                }
                .padding(.top, 16)

                GoldButton(title: signup ? "Create Account" : "Login", loading: loading) { submit() }
                    .accessibilityIdentifier("auth-submit")
                    .padding(.top, 20)
                Text(T(signup ? "Your account is ready instantly. No approval needed." : "Forgot password? Contact the desk on WhatsApp."))
                    .font(.sr(12)).foregroundStyle(Sr.text).multilineTextAlignment(.center).padding(.top, 10)
            }
            .padding(.horizontal, 22)
            .padding(.bottom, 28)
        }
        .background(Sr.surface)
        .scrollDismissesKeyboard(.interactively)
    }

    private func modeButton(_ title: String, isSignup: Bool) -> some View {
        Button {
            signup = isSignup
            error = ""
        } label: {
            Text(T(title))
                .font(.sr(14, .bold))
                .foregroundStyle(signup == isSignup ? Sr.gold : Sr.text)
                .frame(maxWidth: .infinity, minHeight: 40)
                .background(signup == isSignup ? Sr.night : .clear, in: Capsule())
        }
        .buttonStyle(.plain)
    }

    private func submit() {
        error = ""
        let digits = mobile.indianMobileDigits
        if signup && name.trimmingCharacters(in: .whitespaces).count < 2 { error = "Enter your full name."; return }
        if digits.count != 10 { error = "Enter a valid 10 digit mobile number."; return }
        if password.isEmpty { error = "Enter your password."; return }
        if signup && password != confirm { error = "Passwords do not match."; return }
        loading = true
        hideKeyboard()
        Task {
            defer { loading = false }
            do {
                let login: LoginResponse
                if signup {
                    let result = try await API.signup(SignupRequest(
                        name: name.trimmingCharacters(in: .whitespaces), mobile: digits,
                        password: password, confirmPassword: confirm, fcmToken: SessionStore.shared.fcmToken))
                    if let access = result.access, let refresh = result.refresh, let user = result.user {
                        login = LoginResponse(access: access, refresh: refresh, user: user)
                    } else {
                        login = try await API.login(LoginRequest(mobile: digits, password: password))
                    }
                } else {
                    login = try await API.login(LoginRequest(mobile: digits, password: password))
                }
                SessionStore.shared.setSession(login)
                onDone()
            } catch {
                self.error = ErrorMessage.api(error, fallback: signup ? "Could not create the account." : "Invalid mobile number or password.")
            }
        }
    }
}
