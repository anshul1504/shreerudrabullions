package com.shreerudra.bullion.data

import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class ShreeRudraMessagingService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        SessionStore.init(applicationContext)
        SessionStore.updateFcmToken(token)
        DeviceRegistration.sync()
        RateAlertSubscription.sync(applicationContext)
    }

    override fun onMessageReceived(message: RemoteMessage) {
        AppNotifier.init(applicationContext)
        if (message.data["type"] == "account_approved") {
            AppNotifier.showApproved()
        } else if (message.data["type"] == "rate_alert") {
            AppNotifier.showRateAlert(
                message.data["event_id"].orEmpty(),
                message.notification?.title ?: "Bullion rate alert",
                message.notification?.body ?: "Gold or Silver has moved. Open Live Rates for details.",
            )
        } else {
            AppNotifier.showCustomerUpdate(message.messageId,
                message.notification?.title ?: message.data["title"] ?: "Shree Rudra update",
                message.notification?.body ?: message.data["body"].orEmpty(), message.data)
        }
    }
}
