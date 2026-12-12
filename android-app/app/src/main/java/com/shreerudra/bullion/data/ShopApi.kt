package com.shreerudra.bullion.data

import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path

/** Shop, booking and guest-friendly endpoints. Pass [SessionStore.authHeader] (null for guests). */
interface ShopApiService {
    @GET("home/")
    suspend fun home(@Header("Authorization") auth: String?): HomeInfo

    @POST("devices/")
    suspend fun registerDevice(@Header("Authorization") auth: String?, @Body request: DeviceRequest): MessageResponse

    @GET("about/")
    suspend fun about(@Header("Authorization") auth: String?): AboutInfo

    @GET("live-rates/")
    suspend fun liveRates(@Header("Authorization") auth: String?): LiveRatesResponse

    @GET("products/")
    suspend fun products(@Header("Authorization") auth: String?): ProductsResponse

    @GET("products/{slug}/")
    suspend fun product(@Header("Authorization") auth: String?, @Path("slug") slug: String): ProductDetail

    @GET("contact/")
    suspend fun contact(@Header("Authorization") auth: String?): ContactInfo

    @POST("chat/")
    suspend fun chat(@Header("Authorization") auth: String?, @Body request: ChatRequest): ChatReply

    @POST("auth/signup-request/")
    suspend fun signup(@Body request: SignupRequest): SignupResult

    @GET("bookings/settings/")
    suspend fun bookingSettings(): BookingSettings

    @POST("bookings/quote/")
    suspend fun quote(@Header("Authorization") auth: String, @Body request: QuoteRequest): BookingQuote

    @POST("bookings/")
    suspend fun book(@Header("Authorization") auth: String, @Body request: BookRequest): BookingCreated

    @GET("bookings/")
    suspend fun bookings(@Header("Authorization") auth: String): BookingList

    @POST("bookings/{id}/cancel/")
    suspend fun cancelBooking(@Header("Authorization") auth: String, @Path("id") id: Int): BookingCreated

    @POST("cart/price/")
    suspend fun priceCart(@Body request: CartRequest): PricedCart

    @POST("orders/")
    suspend fun placeOrder(@Header("Authorization") auth: String, @Body request: OrderRequest): OrderCreated

    @GET("orders/")
    suspend fun orders(@Header("Authorization") auth: String): OrderList

    @GET("orders/{id}/")
    suspend fun order(@Header("Authorization") auth: String, @Path("id") id: Int): Order

    @POST("orders/{id}/verify-payment/")
    suspend fun verifyPayment(@Header("Authorization") auth: String, @Path("id") id: Int, @Body request: PaymentVerification): OrderCreated

    @POST("orders/{id}/cancel/")
    suspend fun cancelOrder(@Header("Authorization") auth: String, @Path("id") id: Int): OrderCreated

    @GET("addresses/")
    suspend fun addresses(@Header("Authorization") auth: String): AddressList

    @DELETE("addresses/{id}/")
    suspend fun deleteAddress(@Header("Authorization") auth: String, @Path("id") id: Int): retrofit2.Response<Unit>
}

data class BookingSettings(
    val is_enabled: Boolean = true,
    val allow_buy: Boolean = true,
    val allow_sell: Boolean = true,
    val rate_lock_seconds: Int = 120,
    val gold: GramLimits = GramLimits(),
    val silver: GramLimits = GramLimits(),
    val closed_message: String = "",
)

data class GramLimits(val min_grams: String = "", val max_grams: String = "")

data class QuoteRequest(val rate_key: String, val side: String, val quantity_grams: String)

data class BookingQuote(
    val quote_token: String,
    val side: String,
    val rate_key: String,
    val rate_label: String,
    val unit: String,
    val quantity_grams: String,
    val rate: String,
    val amount: String,
    val expires_in: Int,
)

data class BookRequest(val quote_token: String, val note: String = "")

data class Booking(
    val id: Int,
    val side: String,
    val side_label: String,
    val rate_label: String,
    val unit: String,
    val quantity_grams: String,
    val rate: String,
    val amount: String,
    val status: String,
    val status_label: String,
    val admin_note: String = "",
    val created_at: String,
)

data class BookingCreated(val message: String = "", val booking: Booking? = null)

data class BookingList(val bookings: List<Booking> = emptyList())

data class CartLine(val product: String, val quantity: Int)

data class CartRequest(
    val items: List<CartLine>,
    val coupon: String = "",
    val fulfilment: String? = null,
)

data class PricedItem(
    val product_id: Int,
    val slug: String,
    val title: String,
    val image: String = "",
    val unit_price: String,
    val quantity: Int,
    val available: Int,
    val in_stock: Boolean,
    val line_total: String,
)

data class Option(val key: String, val label: String)

data class PricedCart(
    val items: List<PricedItem> = emptyList(),
    val item_count: Int = 0,
    val subtotal: String = "0",
    val coupon: String = "",
    val coupon_error: String = "",
    val discount: String = "0",
    val gst_percent: String = "0",
    val gst_amount: String = "0",
    val shipping_fee: String = "0",
    val total: String = "0",
    val fulfilment: String = "delivery",
    val fulfilment_options: List<Option> = emptyList(),
    val payment_methods: List<Option> = emptyList(),
    val problems: List<String> = emptyList(),
    val shop_open: Boolean = true,
    val closed_message: String = "",
    val order_note: String = "",
)

data class AddressInput(
    val name: String,
    val phone: String,
    val line1: String = "",
    val line2: String = "",
    val city: String = "",
    val state: String = "Madhya Pradesh",
    val pincode: String = "",
)

data class Address(
    val id: Int,
    val name: String,
    val phone: String,
    val line1: String,
    val line2: String = "",
    val city: String,
    val state: String = "",
    val pincode: String,
)

data class AddressList(val addresses: List<Address> = emptyList())

data class OrderRequest(
    val items: List<CartLine>,
    val coupon: String,
    val fulfilment: String,
    val payment_method: String,
    val address: AddressInput? = null,
    val address_id: Int? = null,
    val save_address: Boolean = false,
    val note: String = "",
)

data class OrderItem(
    val product_slug: String = "",
    val title: String,
    val image: String = "",
    val unit_price: String,
    val quantity: Int,
    val line_total: String,
)

data class Order(
    val id: Int,
    val number: String,
    val status: String,
    val status_label: String,
    val fulfilment: String,
    val fulfilment_label: String,
    val payment_method_label: String,
    val needs_payment: Boolean = false,
    val payment: CheckoutPayment? = null,
    val payment_status: String,
    val payment_status_label: String,
    val subtotal: String,
    val discount: String,
    val coupon: String = "",
    val gst_percent: String,
    val gst_amount: String,
    val shipping_fee: String,
    val total: String,
    val name: String,
    val phone: String,
    val address: String = "",
    val admin_note: String = "",
    val tracking_info: String = "",
    val can_cancel: Boolean = false,
    val created_at: String,
    val item_count: Int = 0,
    val first_item: String = "",
    val items: List<OrderItem> = emptyList(),
)

data class OrderCreated(val message: String = "", val order: Order, val payment: CheckoutPayment? = null)

data class CheckoutPayment(
    val key: String, val order_id: String, val amount: Long, val currency: String = "INR",
    val name: String = "Shree Rudra Bullion", val description: String = "",
    val prefill: Map<String, String> = emptyMap(),
)
data class PaymentVerification(val razorpay_payment_id: String, val razorpay_signature: String)

data class OrderList(val orders: List<Order> = emptyList())

data class ChatRequest(val message: String)

data class ChatLink(val label: String, val url: String)

data class ChatReply(
    val reply: String,
    val suggestions: List<String> = emptyList(),
    val links: List<ChatLink> = emptyList(),
    val products: List<ProductItem> = emptyList(),
)

data class SignupResult(
    val id: Int = 0,
    val status: String = "",
    val message: String = "",
    val access: String? = null,
    val refresh: String? = null,
    val user: AppUser? = null,
)


data class DeviceRequest(val token: String, val platform: String = "android")
