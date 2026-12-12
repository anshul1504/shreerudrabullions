from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import api_views, booking_api, chat_api, shop_api

app_name = "website_api"

urlpatterns = [
    path("auth/signup-request/", api_views.AppSignupRequestView.as_view(), name="signup_request"),
    path("auth/signup-status/", api_views.AppSignupStatusView.as_view(), name="signup_status"),
    path("auth/login/", api_views.MobileLoginView.as_view(), name="login"),
    path("auth/forgot-password/", api_views.ForgotPasswordView.as_view(), name="forgot_password"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("devices/", api_views.DeviceTokenView.as_view(), name="devices"),
    path("profile/", api_views.ProfileView.as_view(), name="profile"),
    path("profile/update-request/", api_views.ProfileUpdateRequestView.as_view(), name="profile_update_request"),
    path("profile/delete-account/", api_views.DeleteAccountView.as_view(), name="delete_account"),
    path("home/", api_views.AppHomeAPIView.as_view(), name="home"),
    path("about/", api_views.AppAboutAPIView.as_view(), name="about"),
    path("live-rates/", api_views.LiveRatesAPIView.as_view(), name="live_rates"),
    path("categories/", api_views.CategoryListAPIView.as_view(), name="categories"),
    path("products/", api_views.ProductListAPIView.as_view(), name="products"),
    path("products/<slug:slug>/", api_views.ProductDetailAPIView.as_view(), name="product_detail"),
    path("contact/", api_views.ContactAPIView.as_view(), name="contact"),
    path("privacy-policy/", api_views.PrivacyPolicyAPIView.as_view(), name="privacy_policy"),
    path("chat/", chat_api.ChatAPIView.as_view(), name="chat"),
    path("shop/settings/", shop_api.ShopSettingsAPIView.as_view(), name="shop_settings"),
    path("cart/price/", shop_api.CartPriceAPIView.as_view(), name="cart_price"),
    path("orders/", shop_api.OrderListCreateAPIView.as_view(), name="orders"),
    path("orders/<int:pk>/", shop_api.OrderDetailAPIView.as_view(), name="order_detail"),
    path("orders/<int:pk>/cancel/", shop_api.OrderCancelAPIView.as_view(), name="order_cancel"),
    path("orders/<int:pk>/verify-payment/", shop_api.OrderVerifyPaymentAPIView.as_view(), name="order_verify_payment"),
    path("payments/razorpay/webhook/", shop_api.RazorpayWebhookAPIView.as_view(), name="razorpay_webhook"),
    path("addresses/", shop_api.AddressListCreateAPIView.as_view(), name="addresses"),
    path("addresses/<int:pk>/", shop_api.AddressDeleteAPIView.as_view(), name="address_delete"),
    path("bookings/", booking_api.BookingListCreateAPIView.as_view(), name="bookings"),
    path("bookings/settings/", booking_api.BookingSettingsAPIView.as_view(), name="booking_settings"),
    path("bookings/quote/", booking_api.BookingQuoteAPIView.as_view(), name="booking_quote"),
    path("bookings/<int:pk>/cancel/", booking_api.BookingCancelAPIView.as_view(), name="booking_cancel"),
]
