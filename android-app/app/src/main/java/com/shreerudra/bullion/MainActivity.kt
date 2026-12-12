package com.shreerudra.bullion

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.content.Intent
import com.shreerudra.bullion.data.RateAlertSubscription
import android.os.Bundle
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch
import com.razorpay.PaymentData
import com.razorpay.PaymentResultWithDataListener
import com.shreerudra.bullion.data.ApiClient
import com.shreerudra.bullion.data.PaymentVerification
import com.shreerudra.bullion.data.RazorpayPayments
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.core.app.ActivityCompat
import com.google.firebase.messaging.FirebaseMessaging
import com.shreerudra.bullion.data.AppNotifier
import com.shreerudra.bullion.data.ApprovalStatusWorker
import com.shreerudra.bullion.data.SessionStore
import com.shreerudra.bullion.data.CartStore
import com.shreerudra.bullion.ui.shop.ShopApp
import com.shreerudra.bullion.ui.shop.RudraTheme

class MainActivity : ComponentActivity(), PaymentResultWithDataListener {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        SessionStore.init(applicationContext)
        CartStore.init(applicationContext)
        AppNotifier.init(applicationContext)
        handleNotificationIntent(intent)
        RateAlertSubscription.sync(applicationContext)
        requestNotificationPermission()
        refreshFcmToken()
        ApprovalStatusWorker.schedule(applicationContext)
        setContent {
            RudraTheme { ShopApp() }
        }
    }

    override fun onPaymentSuccess(paymentId: String?, data: PaymentData?) {
        val orderId = RazorpayPayments.pendingOrder(this)
        if (orderId == 0) return
        if (paymentId.isNullOrBlank() || data?.signature.isNullOrBlank() || data?.orderId != RazorpayPayments.providerOrder(this)) {
            RazorpayPayments.finish(this, orderId, "Payment confirmation is pending. Check this order or contact our desk.")
            return
        }
        lifecycleScope.launch {
            val message = runCatching {
                ApiClient.shop.verifyPayment(SessionStore.authorization, orderId, PaymentVerification(paymentId, data!!.signature))
            }.fold(
                onSuccess = { "Payment verified by the server." },
                onFailure = { "Payment confirmation is pending. Refresh this order shortly; avoid paying again if money was debited." },
            )
            RazorpayPayments.finish(this@MainActivity, orderId, message)
        }
    }

    override fun onPaymentError(code: Int, response: String?, data: PaymentData?) {
        val orderId = RazorpayPayments.pendingOrder(this)
        if (orderId != 0) RazorpayPayments.finish(this, orderId, "Checkout was not completed. Check the order before retrying payment.")
    }

    private fun handleNotificationIntent(source: Intent?) {
        if (source?.getStringExtra("type") == "rate_alert") AppNotifier.requestRates()
        else AppNotifier.requestDestination(source?.getStringExtra("type"), source?.getStringExtra("order_id"))
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleNotificationIntent(intent)
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 10) RateAlertSubscription.sync(applicationContext)
    }

    private fun requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ActivityCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 10)
        }
    }

    private fun refreshFcmToken() {
        FirebaseMessaging.getInstance().token.addOnSuccessListener { token ->
            if (token.isNotBlank()) {
                SessionStore.updateFcmToken(token)
                com.shreerudra.bullion.data.DeviceRegistration.sync()
            }
        }
    }
}
