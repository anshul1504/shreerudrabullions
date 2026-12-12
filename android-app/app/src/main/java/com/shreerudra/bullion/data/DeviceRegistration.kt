package com.shreerudra.bullion.data

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/**
 * Tells the server which phone should receive order, booking and account notifications.
 * Signed in: the phone is linked to the account. Signed out: the link is removed.
 */
object DeviceRegistration {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    fun sync() {
        val token = SessionStore.fcmToken
        if (token.isBlank()) return
        val auth = SessionStore.authHeader
        scope.launch {
            runCatching { ApiClient.shop.registerDevice(auth, DeviceRequest(token)) }
        }
    }
}
