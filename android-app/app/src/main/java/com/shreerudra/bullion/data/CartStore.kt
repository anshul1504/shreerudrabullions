package com.shreerudra.bullion.data

import android.content.Context
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Cart kept on the device as product slugs and quantities. Prices always come from the server. */
object CartStore {
    private const val PREFS = "shop_cart"
    private const val KEY_ITEMS = "items"
    private const val KEY_COUPON = "coupon"
    const val MAX_QTY = 10

    private val gson = Gson()
    private var appContext: Context? = null
    private val _items = MutableStateFlow<List<CartLine>>(emptyList())
    val items: StateFlow<List<CartLine>> = _items

    var coupon: String = ""
        set(value) {
            field = value.trim().uppercase()
            prefs()?.edit()?.putString(KEY_COUPON, field)?.apply()
        }

    val count: Int get() = _items.value.sumOf { it.quantity }

    fun init(context: Context) {
        appContext = context.applicationContext
        val json = prefs()?.getString(KEY_ITEMS, "[]") ?: "[]"
        _items.value = runCatching {
            gson.fromJson<List<CartLine>>(json, object : TypeToken<List<CartLine>>() {}.type)
        }.getOrNull().orEmpty()
        coupon = prefs()?.getString(KEY_COUPON, "") ?: ""
    }

    fun add(slug: String, quantity: Int = 1) {
        val current = _items.value.toMutableList()
        val index = current.indexOfFirst { it.product == slug }
        if (index >= 0) {
            current[index] = current[index].copy(quantity = (current[index].quantity + quantity).coerceAtMost(MAX_QTY))
        } else {
            current += CartLine(slug, quantity.coerceIn(1, MAX_QTY))
        }
        save(current)
    }

    fun set(slug: String, quantity: Int) {
        save(
            _items.value.mapNotNull {
                when {
                    it.product != slug -> it
                    quantity <= 0 -> null
                    else -> it.copy(quantity = quantity.coerceAtMost(MAX_QTY))
                }
            }
        )
    }

    fun clear() {
        save(emptyList())
        coupon = ""
    }

    private fun save(list: List<CartLine>) {
        _items.value = list
        prefs()?.edit()?.putString(KEY_ITEMS, gson.toJson(list))?.apply()
    }

    private fun prefs() = appContext?.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
}
