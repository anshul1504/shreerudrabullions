package com.shreerudra.bullion.data

import android.app.PendingIntent
import android.content.Intent
import com.shreerudra.bullion.MainActivity
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.shreerudra.bullion.R

object AppNotifier {
    private const val CHANNEL_ID = "account_status"
    private const val CUSTOMER_CHANNEL_ID = "customer_updates"
    private val destinationRequested = MutableStateFlow<String?>(null)
    val openDestination: StateFlow<String?> = destinationRequested
    fun requestDestination(type: String?, orderId: String?) {
        val id = orderId?.toIntOrNull()?.takeIf { it > 0 }
        destinationRequested.value = when (type) {
            "order_status", "payment_status" -> if (id != null) "order/$id?placed=false" else "orders"
            "booking_status" -> "bookings"
            "profile_status", "account_status", "account_approved" -> "account"
            else -> return
        }
    }
    fun consumeDestination() { destinationRequested.value = null }
    private const val RATE_CHANNEL_ID = "rate_alerts"
    private val ratesRequested = MutableStateFlow(false)
    val openRates: StateFlow<Boolean> = ratesRequested
    fun requestRates() { ratesRequested.value = true }
    fun consumeRatesRequest() { ratesRequested.value = false }
    private var appContext: Context? = null

    fun init(context: Context) {
        appContext = context.applicationContext
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Account status",
                NotificationManager.IMPORTANCE_HIGH,
            )
            val manager = context.getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(channel)
            manager.createNotificationChannel(NotificationChannel(CUSTOMER_CHANNEL_ID, "Orders, bookings and account updates", NotificationManager.IMPORTANCE_HIGH))
            manager.createNotificationChannel(NotificationChannel(RATE_CHANNEL_ID, "Gold & silver rate alerts", NotificationManager.IMPORTANCE_HIGH).apply {
                description = "Main Gold/Silver sell-rate movements of ₹300 or more (admin configurable)."
            })
        }
    }

    fun showApproved() {
        val context = appContext ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            return
        }
        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.app_icon)
            .setContentTitle("Account approved")
            .setContentText("Your account has been approved. You can now log in.")
            .setStyle(NotificationCompat.BigTextStyle().bigText("Your account has been approved. You can now log in with your mobile number and password."))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()
        NotificationManagerCompat.from(context).notify(1001, notification)
    }

    fun showRateAlert(eventId: String, title: String, body: String) {
        val context = appContext ?: return
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val preferences = context.getSharedPreferences("received_rate_alerts", Context.MODE_PRIVATE)
        val recent = preferences.getString("recent", "").orEmpty().split(',').filter { it.isNotBlank() }
        if (eventId.isNotBlank() && eventId in recent) return
        val notificationId = 2000 + (eventId.hashCode() and 0x3fffffff)
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra("type", "rate_alert")
        }
        val pending = PendingIntent.getActivity(context, notificationId, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification = NotificationCompat.Builder(context, RATE_CHANNEL_ID)
            .setSmallIcon(R.drawable.app_icon).setContentTitle(title).setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body)).setContentIntent(pending)
            .setPriority(NotificationCompat.PRIORITY_HIGH).setAutoCancel(true).setOnlyAlertOnce(true).build()
        NotificationManagerCompat.from(context).notify(notificationId, notification)
        if (eventId.isNotBlank()) preferences.edit().putString("recent", (recent + eventId).takeLast(100).joinToString(",")).apply()
    }

    fun showCustomerUpdate(messageId: String?, title: String, body: String, data: Map<String, String>) {
        val context = appContext ?: return
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val notificationId = messageId?.hashCode() ?: System.currentTimeMillis().toInt()
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            putExtra("type", data["type"])
            putExtra("order_id", data["order_id"])
        }
        val pendingIntent = PendingIntent.getActivity(context, notificationId, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification = NotificationCompat.Builder(context, CUSTOMER_CHANNEL_ID)
            .setSmallIcon(R.drawable.app_icon).setContentTitle(title).setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setContentIntent(pendingIntent).setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true).build()
        NotificationManagerCompat.from(context).notify(notificationId, notification)
    }

}
