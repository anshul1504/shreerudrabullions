package com.shreerudra.bullion.data

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import com.google.firebase.messaging.FirebaseMessaging

object RateAlertSubscription {
    private const val TOPIC = "bullion_rate_alerts"
    fun sync(context: Context) {
        val allowed = Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        if (allowed) FirebaseMessaging.getInstance().subscribeToTopic(TOPIC)
        else FirebaseMessaging.getInstance().unsubscribeFromTopic(TOPIC)
    }
}
