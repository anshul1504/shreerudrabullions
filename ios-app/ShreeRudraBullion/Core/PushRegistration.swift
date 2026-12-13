import FirebaseMessaging
import Foundation
import UserNotifications

struct DeviceRequest: Encodable, Sendable {
    let token: String
    let platform: String
}

/// Same jobs as DeviceRegistration.kt and RateAlertSubscription.kt on Android:
/// tell the server which phone gets order/booking/account pushes, and join the
/// public rate-alert topic while notifications are allowed.
@MainActor
enum PushRegistration {
    static let rateAlertTopic = "bullion_rate_alerts"

    /// Links this phone to the signed-in account, or detaches it when signed out.
    static func syncDevice() {
        let token = SessionStore.shared.fcmToken
        guard !token.isEmpty else { return }
        Task {
            let _: MessageResponse? = try? await API.registerDevice(token)
        }
    }

    static func syncRateAlerts() {
        guard AppConfig.isFirebaseConfigured, !SessionStore.shared.fcmToken.isEmpty else { return }
        Task {
            let settings = await UNUserNotificationCenter.current().notificationSettings()
            let allowed = [.authorized, .provisional, .ephemeral].contains(settings.authorizationStatus)
            if allowed {
                try? await Messaging.messaging().subscribe(toTopic: rateAlertTopic)
            } else {
                try? await Messaging.messaging().unsubscribe(fromTopic: rateAlertTopic)
            }
        }
    }
}

/// Opens the right screen when a notification is tapped (AppNotifier.requestDestination on Android).
@MainActor
enum NotificationRouter {
    static func open(type: String?, orderId: Int?) {
        let router = Router.shared
        switch type {
        case "rate_alert":
            router.open(.rates)
        case "order_status":
            router.open(.account)
            router.requireLogin("Login to see your order.") {
                if let orderId { router.push(.order(id: orderId, placed: false)) } else { router.push(.orders) }
            }
        case "booking_status":
            router.open(.account)
            router.requireLogin("Login to see your bookings.") { router.push(.bookings) }
        case "account_approved":
            SessionStore.shared.setPendingSignup("")
            router.open(.account)
            router.requireLogin("Your account is approved. Please login.") {}
        default:
            break
        }
    }
}
