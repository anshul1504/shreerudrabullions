package com.shreerudra.bullion.data

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import com.razorpay.Checkout
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import org.json.JSONObject

/** The SDK collects payment details; only the server can mark the order paid. */
object RazorpayPayments {
    data class Outcome(val orderId: Int, val message: String)
    private val mutableOutcome = MutableStateFlow<Outcome?>(null)
    val outcome: StateFlow<Outcome?> = mutableOutcome
    private const val PREFS = "payment_checkout"

    fun open(context: Context, orderId: Int, payment: CheckoutPayment) {
        var candidate = context
        while (candidate is ContextWrapper && candidate !is Activity) candidate = candidate.baseContext
        val activity = candidate as? Activity ?: error("Payment screen is unavailable.")
        require(payment.key.isNotBlank() && payment.order_id.isNotBlank() && payment.amount > 0) { "Payment details are unavailable." }
        activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putInt("order", orderId).putString("provider_order", payment.order_id).commit()
        val checkout = Checkout()
        checkout.setKeyID(payment.key)
        val options = JSONObject().apply {
            put("order_id", payment.order_id)
            put("amount", payment.amount)
            put("currency", payment.currency)
            put("name", payment.name)
            put("description", payment.description)
            put("prefill", JSONObject(payment.prefill))
            put("theme", JSONObject().put("color", "#B8862F"))
        }
        checkout.open(activity, options)
    }

    fun pendingOrder(context: Context): Int = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getInt("order", 0)
    fun providerOrder(context: Context): String = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("provider_order", "").orEmpty()
    fun finish(context: Context, orderId: Int, message: String) {
        mutableOutcome.value = Outcome(orderId, message)
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().clear().apply()
    }
}
