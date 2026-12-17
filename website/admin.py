from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from .models import (
    WebsiteSettings,
    LiveRateSettings,
    OurRatesSettings,
    PageHeader,
    AboutPage,
    Brand,    Testimonial,
    ContactEnquiry,
    AppSignupRequest,
    AppProfileUpdateRequest,
    BookingSettings,
    RateBooking,
    StoreLocation,
    HomeSlider,
)
from .booking_api import format_grams
from .push_notifications import customer_tokens, send_account_approved_notification, send_push_notification

# ============================================================
# WEBSITE SETTINGS (SINGLE INSTANCE)
# ============================================================


class SingletonAdminMixin:
    """Settings that exist once: open the settings form directly instead of a one-row list."""

    def changelist_view(self, request, extra_context=None):
        objects = list(self.get_queryset(request).values_list("pk", flat=True)[:2])
        if len(objects) == 1 and "_popup" not in request.GET:
            from django.shortcuts import redirect
            from django.urls import reverse
            opts = self.model._meta
            return redirect(reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[objects[0]]))
        return super().changelist_view(request, extra_context)


@admin.register(WebsiteSettings)
class WebsiteSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    fieldsets = (
        ("Basic", {"fields": ("site_name", "tagline", "logo", "footer_logo")}),
        ("Contact", {"fields": (
            "phone",
            ("footer_phone_1", "footer_phone_2"),
            ("footer_phone_3", "footer_phone_4"),
            "email",
            "address",
        )}),
        ("Booking & Help numbers", {"fields": (("booking_phone_1", "booking_phone_2"), ("help_phone_1", "help_phone_2"))}),
        ("Live Rates marquees", {"fields": ("rates_marquee_top", "rates_marquee_bottom")}),
        ("Live Rates API", {"fields": ("goldrates_cloud_api_url", "goldrates_cloud_api_key")}),
        ("Business timings", {"description": "Shown on the website, app and live-rate announcement strip.", "fields": (("weekday_label", "weekday_time"), ("sunday_label", "sunday_time"))}),
        ("Social & footer", {"fields": ("footer_text", "facebook", "instagram", "twitter", "youtube", "whatsapp_qr")}),
        ("Search appearance", {"fields": ("meta_keywords", "meta_description")}),
    )
    def has_add_permission(self, request):
        return not WebsiteSettings.objects.exists()


@admin.register(LiveRateSettings)
class LiveRateSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    change_form_template = "admin/website/liveratesettings/change_form.html"
    RATE_GROUPS = {
        "gold": (
            ("gold_rtgs", "Gold RTGS"),
            ("gold_999", "Gold 999"),
            ("gold_9950", "Gold 99.50"),
        ),
        "silver": (
            ("silver_rtgs", "Silver RTGS"),
            ("silver_peti_rtgs", "Silver Peti RTGS"),
            ("silver_peti_tukda", "Silver Peti Tukda"),
            ("silver_chorsa_99", "Silver Chorsa 99"),
            ("silver_kacchi_50_90", "Silver Kacchi (50-90T)"),
        ),
    }
    class LiveRateSettingsForm(forms.ModelForm):
        PRODUCT_LABELS = {
            "gold_rtgs": "Gold RTGS",
            "gold_999": "Gold 999",
            "gold_9950": "Gold 99.50",
            "silver_rtgs": "Silver RTGS",
            "silver_peti_rtgs": "Silver Peti RTGS",
            "silver_peti_tukda": "Silver Peti Tukda",
            "silver_chorsa_99": "Silver Chorsa 99",
            "silver_kacchi_50_90": "Silver Kacchi (50-90T)",
        }

        class Meta:
            model = LiveRateSettings
            fields = "__all__"

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for key, label in self.PRODUCT_LABELS.items():
                field_labels = {
                    f"{key}_buy_operator": f"{label} buy adjustment",
                    f"{key}_buy_value": f"{label} buy value",
                    f"{key}_sell_operator": f"{label} sell adjustment",
                    f"{key}_sell_value": f"{label} sell value",
                }
                for field_name, field_label in field_labels.items():
                    if field_name in self.fields:
                        self.fields[field_name].label = field_label
                        self.fields[field_name].help_text = ""
                visibility_labels = {
                    f"{key}_buy_is_visible": f"Show {label} Buy rate",
                    f"{key}_sell_is_visible": f"Show {label} Sell rate",
                }
                for field_name, field_label in visibility_labels.items():
                    if field_name in self.fields:
                        self.fields[field_name].label = field_label

    form = LiveRateSettingsForm
    list_display = ("__str__", "gold_rtgs_preview", "silver_rtgs_preview", "active_rows_preview")

    def get_fieldsets(self, request, obj=None):
        section = request.GET.get("section", "")
        if section == "api":
            return (
                ("GoldRates Cloud API", {
                    "description": "Configure the provider endpoint and API key used for live bullion rates.",
                    "fields": ("goldrates_cloud_api_url", "goldrates_cloud_api_key"),
                }),
            )
        if section == "visibility":
            return (
                ("Mobile App Pages", {
                    "description": "Show or hide Home and Products in the mobile app navigation.",
                    "fields": (
                        "app_home_page_is_visible",
                        "app_products_page_is_visible",
                    ),
                }),
                ("Visible Rate Rows", {
                    "description": "Choose which complete rate rows are displayed.",
                    "fields": (
                        "gold_rtgs_is_active",
                        "gold_999_is_active",
                        "gold_9950_is_active",
                        "silver_rtgs_is_active",
                        "silver_peti_rtgs_is_active",
                        "silver_peti_tukda_is_active",
                        "silver_chorsa_99_is_active",
                        "silver_kacchi_50_90_is_active",
                    ),
                }),
            ) + tuple(
                (f"{label}: Buy / Sell Visibility", {
                    "description": "Select Buy only, Sell only, both, or neither. Hidden rates are blank on the website and Android API. Use Visible Rate Rows above to hide the whole product.",
                    "fields": ((f"{key}_buy_is_visible", f"{key}_sell_is_visible"),),
                })
                for key, label in self.LiveRateSettingsForm.PRODUCT_LABELS.items()
            )
        rate_key = request.GET.get("rate", "")
        label = self.LiveRateSettingsForm.PRODUCT_LABELS.get(rate_key)
        if not label:
            return ()
        return (
            (f"{label} Adjustment", {
                "description": "Choose Addition (+) or Subtraction (-), enter the value, then save.",
                "fields": (
                    (f"{rate_key}_buy_is_visible", f"{rate_key}_sell_is_visible"),
                    (f"{rate_key}_buy_operator", f"{rate_key}_buy_value"),
                    (f"{rate_key}_sell_operator", f"{rate_key}_sell_value"),
                ),
            }),
        )

    def change_view(self, request, object_id, form_url="", extra_context=None):
        rate_key = request.GET.get("rate", "")
        section = request.GET.get("section", "")
        metal = request.GET.get("metal", "")
        valid_rates = {
            key: (group_key, label)
            for group_key, rates in self.RATE_GROUPS.items()
            for key, label in rates
        }
        if rate_key not in valid_rates and section not in {"api", "visibility"}:
            context = {
                **self.admin_site.each_context(request),
                "title": "Live Rate Adjustments",
                "opts": self.model._meta,
                "object_id": object_id,
                "change_url": reverse(
                    "admin:website_liveratesettings_change",
                    args=(object_id,),
                ),
                "selected_metal": metal if metal in self.RATE_GROUPS else "",
                "rate_groups": self.RATE_GROUPS,
            }
            return TemplateResponse(
                request,
                "admin/website/liveratesettings/rate_selector.html",
                context,
            )
        if section in {"api", "visibility"}:
            label = "Live Rates API Settings" if section == "api" else "Visible Rate Rows"
            selector_url = reverse(
                "admin:website_liveratesettings_change",
                args=(object_id,),
            )
        else:
            group_key, label = valid_rates[rate_key]
            selector_url = (
                reverse("admin:website_liveratesettings_change", args=(object_id,))
                + f"?metal={group_key}"
            )
        extra_context = {
            **(extra_context or {}),
            "title": label if section else f"{label} Adjustment",
            "rate_selector_url": selector_url,
        }
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.display(description="Gold RTGS")
    def gold_rtgs_preview(self, obj):
        return f"Buy {obj.gold_rtgs_buy_operator}{obj.gold_rtgs_buy_value:g} / Sell {obj.gold_rtgs_sell_operator}{obj.gold_rtgs_sell_value:g}"

    @admin.display(description="Silver RTGS")
    def silver_rtgs_preview(self, obj):
        return f"Buy {obj.silver_rtgs_buy_operator}{obj.silver_rtgs_buy_value:g} / Sell {obj.silver_rtgs_sell_operator}{obj.silver_rtgs_sell_value:g}"

    @admin.display(description="Active rows")
    def active_rows_preview(self, obj):
        keys = self.LiveRateSettingsForm.PRODUCT_LABELS
        return sum(1 for key in keys if getattr(obj, f"{key}_is_active", True))

    def has_add_permission(self, request):
        return not WebsiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(pk=WebsiteSettings.objects.first().pk) if WebsiteSettings.objects.exists() else super().get_queryset(request).none()



@admin.register(OurRatesSettings)
class OurRatesSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    fieldsets = (
        ("Gold Our Rates Formula", {"fields": (
            "gold_buy_formula_operator",
            "gold_buy_formula_value",
            "gold_sell_formula_operator",
            "gold_sell_formula_value",
        )}),
        ("Silver Our Rates Formula", {"fields": (
            "silver_buy_formula_operator",
            "silver_buy_formula_value",
            "silver_sell_formula_operator",
            "silver_sell_formula_value",
        )}),
    )

    def has_add_permission(self, request):
        return not OurRatesSettings.objects.exists()


# ============================================================
# PAGE HEADER (ABOUT / CONTACT / TEAM / SHOP)
# ============================================================

@admin.register(PageHeader)
class PageHeaderAdmin(admin.ModelAdmin):
    list_display = ("page", "title", "is_active")
    list_filter = ("page", "is_active")
    search_fields = ("title", "subtitle")


# ============================================================
# ABOUT PAGE INLINE MODELS
# ============================================================

class BrandInline(admin.TabularInline):
    model = Brand
    extra = 1


class TestimonialInline(admin.TabularInline):
    model = Testimonial
    extra = 1
    show_change_link = True


@admin.register(AboutPage)
class AboutPageAdmin(admin.ModelAdmin):
    inlines = [BrandInline, TestimonialInline]

    fieldsets = (
        ("Header Section", {
            "fields": ("header_title", "header_subtitle", "header_background")
        }),
        ("Vision Section", {
            "fields": ("vision_title", "vision_text")
        }),
        ("Mission Section", {
            "fields": ("mission_title", "mission_text")
        }),
        ("Who We Are Section", {
            "fields": (
                "who_title",
                "who_subtitle",
                "who_description",
                "who_button_text",
                "who_button_url",
                "who_image_front",
                "who_image_back",
            )
        }),
    )


# ============================================================
# TEAM MEMBERS (SIDE MENU + INLINE BOTH)
# ============================================================


# ============================================================
# TESTIMONIALS (SIDE MENU + INLINE BOTH)
# ============================================================

@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "about_page")
    search_fields = ("name", "role")
    list_select_related = ("about_page",)


# ============================================================
# CONTACT ENQUIRIES
# ============================================================

@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "enquiry_type", "subject", "created_at")
    search_fields = ("name", "email", "phone", "subject", "message")
    list_filter = ("enquiry_type", "created_at")
    actions = ("delete_spam",)

    @admin.action(description="Delete spam enquiries (links, foreign script, spam words)")
    def delete_spam(self, request, queryset):
        # Runs over every enquiry, not only the ticked ones, so one click cleans the whole list.
        from .spam_guard import text_looks_like_spam

        spam_ids = [
            e.pk for e in ContactEnquiry.objects.only("pk", "name", "subject", "message")
            if text_looks_like_spam(e.name, e.subject, e.message)
        ]
        deleted, _ = ContactEnquiry.objects.filter(pk__in=spam_ids).delete()
        self.message_user(request, f"Deleted {deleted} spam enquiries.")


@admin.register(AppSignupRequest)
class AppSignupRequestAdmin(admin.ModelAdmin):
    list_display = ("name", "mobile", "status", "created_at", "reviewed_at")
    list_filter = ("status", "created_at", "reviewed_at")
    search_fields = ("name", "mobile", "email")
    readonly_fields = ("password_hash", "fcm_token", "created_at", "reviewed_at")
    actions = ("approve_requests", "reject_requests")
    fieldsets = (
        ("Customer", {"fields": ("name", "mobile", "profile_image", "message")}),
        ("Review", {"fields": ("status", "admin_note", "reviewed_at")}),
        ("Push Notification", {"fields": ("fcm_token",)}),
        ("System", {"fields": ("password_hash", "created_at")}),
    )

    @admin.action(description="Approve selected signup requests")
    def approve_requests(self, request, queryset):
        approved = 0
        for signup in queryset:
            if self._approve_signup(signup):
                approved += 1
        self.message_user(request, f"{approved} signup request(s) approved.")

    def save_model(self, request, obj, form, change):
        was_approved = False
        if change and obj.pk:
            was_approved = AppSignupRequest.objects.filter(
                pk=obj.pk,
                status=AppSignupRequest.STATUS_APPROVED,
            ).exists()

        if obj.status == AppSignupRequest.STATUS_APPROVED and not was_approved:
            self._approve_signup(obj)
            return
        super().save_model(request, obj, form, change)

    def _approve_signup(self, signup):
        if signup.status == AppSignupRequest.STATUS_APPROVED and signup.reviewed_at:
            return False

        user, created = User.objects.get_or_create(
            username=signup.mobile,
            defaults={
                "first_name": signup.name,
                "email": signup.email,
                "password": signup.password_hash,
                "is_active": True,
            },
        )
        if not created:
            user.first_name = signup.name
            user.email = signup.email
            user.password = signup.password_hash
            user.is_active = True
            user.save(update_fields=["first_name", "email", "password", "is_active"])
        signup.status = AppSignupRequest.STATUS_APPROVED
        signup.reviewed_at = signup.reviewed_at or timezone.now()
        signup.save()
        send_account_approved_notification(signup.fcm_token)
        return True

    @admin.action(description="Reject selected signup requests")
    def reject_requests(self, request, queryset):
        updated = queryset.update(
            status=AppSignupRequest.STATUS_REJECTED,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f"{updated} signup request(s) rejected.")


@admin.register(AppProfileUpdateRequest)
class AppProfileUpdateRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "mobile", "city", "status", "created_at", "reviewed_at")
    list_filter = ("status", "created_at", "reviewed_at")
    search_fields = ("user__username", "name", "mobile", "city")
    actions = ("approve_requests", "reject_requests")
    fieldsets = (
        ("Requested Details", {"fields": ("user", "name", "mobile", "city", "message")}),
        ("Review", {"fields": ("status", "admin_note", "reviewed_at")}),
    )

    @admin.action(description="Approve selected profile update requests")
    def approve_requests(self, request, queryset):
        count = 0
        for update in queryset:
            if self._approve_update(update):
                count += 1
        self.message_user(request, f"{count} profile update request(s) approved.")

    def save_model(self, request, obj, form, change):
        was_approved = False
        if change and obj.pk:
            was_approved = AppProfileUpdateRequest.objects.filter(
                pk=obj.pk,
                status=AppProfileUpdateRequest.STATUS_APPROVED,
            ).exists()
        if obj.status == AppProfileUpdateRequest.STATUS_APPROVED and not was_approved:
            self._approve_update(obj)
            return
        super().save_model(request, obj, form, change)

    def _approve_update(self, update):
        if update.status == AppProfileUpdateRequest.STATUS_APPROVED and update.reviewed_at:
            return False
        user = update.user
        old_mobile = user.username
        user.username = update.mobile
        user.first_name = update.name
        user.save(update_fields=["username", "first_name"])
        signup = AppSignupRequest.objects.filter(mobile=old_mobile).first()
        if signup:
            signup.name = update.name
            signup.mobile = update.mobile
            signup.city = update.city
            signup.save(update_fields=["name", "mobile", "city"])
        update.status = AppProfileUpdateRequest.STATUS_APPROVED
        update.reviewed_at = timezone.now()
        update.save(update_fields=["status", "reviewed_at"])
        return True

    @admin.action(description="Reject selected profile update requests")
    def reject_requests(self, request, queryset):
        updated = queryset.update(
            status=AppProfileUpdateRequest.STATUS_REJECTED,
            reviewed_at=timezone.now(),
        )
        self.message_user(request, f"{updated} profile update request(s) rejected.")


# ============================================================
# STORE LOCATIONS
# ============================================================

@admin.register(StoreLocation)
class StoreLocationAdmin(admin.ModelAdmin):
    list_display = ("title", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "phone")


# ============================================================
# HOME SLIDER
# ============================================================

@admin.register(HomeSlider)
class HomeSliderAdmin(admin.ModelAdmin):
    list_display = ("id", "position", "is_active")
    list_editable = ("position", "is_active")
    ordering = ("position",)


from .models import CommunitySection, CommunityGallery


class CommunityGalleryInline(admin.TabularInline):
    model = CommunityGallery
    extra = 1
    fields = ("image", "title", "position", "is_active")
    ordering = ("position",)
    show_change_link = True


@admin.register(CommunitySection)
class CommunitySectionAdmin(admin.ModelAdmin):
    inlines = [CommunityGalleryInline]
    list_display = ("title", "is_active")


from .models import ProductCategory, ProductSubCategory

@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    search_fields = ("title", "slug")
    list_filter = ("is_active", "show_on_home")
    list_per_page = 25
    list_display = ("title", "is_active", "show_on_home", "position")
    list_editable = ("show_on_home", "position", "is_active")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(ProductSubCategory)
class ProductSubCategoryAdmin(admin.ModelAdmin):
    search_fields = ("title", "category__title")
    list_select_related = ("category",)
    list_display = ("title", "category", "is_active", "position")
    list_filter = ("category", "is_active")
    list_editable = ("is_active", "position")
    prepopulated_fields = {"slug": ("title",)}


from .models import Product
from .models import ProductImage

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_per_page = 25
    list_select_related = ("category", "subcategory")
    save_on_top = True
    fieldsets = (
        ("Product", {"fields": ("title", "slug", "category", "subcategory", "description")}),
        ("Pricing & stock", {"fields": (("price", "old_price"), ("stock_quantity", "is_in_stock"), "is_active")}),
        ("Metal & specifications", {"fields": (("metal_type", "purity"), "weight", "making_charges", "hallmark")}),
        ("Delivery", {"fields": ("shipping_details",)}),
    )
    list_display = ("title", "category", "subcategory", "metal_type", "purity", "price", "stock_quantity", "is_in_stock", "is_active")
    list_editable = ("price", "stock_quantity", "is_in_stock")
    search_fields = ("title", "slug")
    list_filter = ("category", "subcategory", "metal_type", "purity", "is_in_stock", "is_active")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [ProductImageInline]


# ============================================================
# LIVE-RATE BOOKINGS
# ============================================================

@admin.register(BookingSettings)
class BookingSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    list_display = ("__str__", "is_enabled", "allow_buy", "allow_sell")
    fieldsets = (
        ("Bookings", {"description": "Control all bookings or Buy and Sell separately. Closed status appears automatically in the app marquee. Set closed_message to your own message.", "fields": ("is_enabled", "allow_buy", "allow_sell", "rate_lock_seconds", "closed_message")}),
        ("Quantity limits (grams)", {"fields": (("min_gold_grams", "max_gold_grams"), ("min_silver_grams", "max_silver_grams"))}),
        ("Daily limit", {"fields": ("max_amount_per_day",)}),
    )

    def has_add_permission(self, request):
        return not BookingSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


def _notify_booking(booking):
    tokens = customer_tokens(booking.user)
    if not tokens:
        return
    action = "Buy" if booking.side == RateBooking.SIDE_BUY else "Sell"
    if booking.status == RateBooking.STATUS_CONFIRMED:
        title = "Booking confirmed"
        body = f"Your {action} booking for {format_grams(booking.quantity_grams)} g {booking.rate_label} is confirmed."
    else:
        title = "Booking not confirmed"
        body = f"Your {action} booking for {booking.rate_label} could not be confirmed."
        if booking.admin_note:
            body += f" {booking.admin_note}"
    for token in tokens:
        send_push_notification(token, title, body, {"type": "booking_status", "booking_id": booking.id})


@admin.register(RateBooking)
class RateBookingAdmin(admin.ModelAdmin):
    list_per_page = 25
    list_select_related = ("user",)
    date_hierarchy = "created_at"
    save_on_top = True
    list_display = ("id", "customer", "side", "rate_label", "quantity_grams", "rate", "amount", "status", "created_at")
    list_filter = ("status", "side", "metal", "created_at")
    search_fields = ("user__username", "user__first_name", "rate_label")
    readonly_fields = (
        "user", "side", "rate_key", "rate_label", "metal", "unit", "unit_grams", "quantity_grams",
        "rate", "amount", "customer_note", "rate_quoted_at", "created_at", "reviewed_at",
    )
    actions = ("confirm_bookings", "reject_bookings")
    fieldsets = (
        ("Customer", {"fields": ("user", "customer_note")}),
        ("Booking", {"fields": ("side", "rate_label", "rate_key", "metal", "unit", "unit_grams", "quantity_grams", "rate", "amount", "rate_quoted_at")}),
        ("Review", {"fields": ("status", "admin_note", "created_at", "reviewed_at")}),
    )

    def has_add_permission(self, request):
        return False

    @admin.display(description="Customer", ordering="user__username")
    def customer(self, obj):
        return f"{obj.user.first_name or obj.user.username} ({obj.user.username})"

    def _set_status(self, request, queryset, new_status):
        count = 0
        for booking in queryset.filter(status=RateBooking.STATUS_PENDING):
            booking.status = new_status
            booking.reviewed_at = timezone.now()
            booking.save(update_fields=["status", "reviewed_at"])
            _notify_booking(booking)
            count += 1
        return count

    @admin.action(description="Confirm selected pending bookings")
    def confirm_bookings(self, request, queryset):
        count = self._set_status(request, queryset, RateBooking.STATUS_CONFIRMED)
        self.message_user(request, f"{count} booking(s) confirmed.")

    @admin.action(description="Reject selected pending bookings")
    def reject_bookings(self, request, queryset):
        count = self._set_status(request, queryset, RateBooking.STATUS_REJECTED)
        self.message_user(request, f"{count} booking(s) rejected.")

    def save_model(self, request, obj, form, change):
        previous = RateBooking.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        if previous == RateBooking.STATUS_PENDING and obj.status in (RateBooking.STATUS_CONFIRMED, RateBooking.STATUS_REJECTED):
            obj.reviewed_at = timezone.now()
            super().save_model(request, obj, form, change)
            _notify_booking(obj)
            return
        super().save_model(request, obj, form, change)


# ============================================================
# ONLINE SHOP
# ============================================================

from .models import Coupon, CustomerAddress, Order, OrderItem, ShopSettings  # noqa: E402


@admin.register(ShopSettings)
class ShopSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    fieldsets = (
        ("Shop", {"fields": ("is_enabled", "closed_message", "order_note")}),
        ("Delivery", {"fields": ("delivery_enabled", "pickup_enabled", "shipping_fee", "free_shipping_above")}),
        ("Payment", {"fields": ("cod_enabled", "max_cod_amount", "pay_at_store_enabled", "online_payment_enabled")}),
        ("Tax", {"fields": ("gst_percent",)}),
    )

    def has_add_permission(self, request):
        return not ShopSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "value", "min_order_amount", "used_count", "usage_limit", "valid_until", "is_active")
    list_filter = ("is_active", "discount_type")
    search_fields = ("code",)
    readonly_fields = ("used_count",)


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "city", "pincode", "user")
    search_fields = ("name", "phone", "user__username", "city", "pincode")


ORDER_STATUS_MESSAGES = {
    Order.STATUS_CONFIRMED: "Your order {number} is confirmed.",
    Order.STATUS_PACKED: "Your order {number} is packed.",
    Order.STATUS_SHIPPED: "Your order {number} has been shipped.",
    Order.STATUS_READY: "Your order {number} is ready for pickup at the store.",
    Order.STATUS_DELIVERED: "Your order {number} has been delivered. Thank you!",
    Order.STATUS_CANCELLED: "Your order {number} has been cancelled.",
}


def notify_order_status(order):
    message = ORDER_STATUS_MESSAGES.get(order.status)
    if not message:
        return
    body = message.format(number=order.number)
    if order.status == Order.STATUS_SHIPPED and order.tracking_info:
        body += f" {order.tracking_info}"
    if order.admin_note:
        body += f" {order.admin_note}"
    for token in customer_tokens(order.user):
        send_push_notification(token, f"Order {order.get_status_display()}", body,
                               {"type": "order_status", "order_id": order.id})


def notify_order_placed(order):
    for token in customer_tokens(order.user):
        send_push_notification(token, "Order placed", f"We received your order {order.number}. We will confirm it shortly.",
                               {"type": "order_status", "order_id": order.id})


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "title", "unit_price", "quantity", "line_total")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_per_page = 25
    list_select_related = ("user",)
    save_on_top = True
    list_display = ("number", "name", "phone", "total", "payment_method", "payment_status", "fulfilment", "status", "created_at")
    list_filter = ("status", "payment_status", "payment_method", "fulfilment", "created_at")
    search_fields = ("number", "name", "phone", "user__username")
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]
    readonly_fields = (
        "number", "user", "fulfilment", "payment_method", "subtotal", "discount", "coupon_code", "gst_percent",
        "gst_amount", "shipping_fee", "total", "customer_note", "razorpay_order_id", "razorpay_payment_id",
        "created_at", "updated_at",
    )
    fieldsets = (
        ("Order", {"fields": ("number", "user", "status", "fulfilment", "created_at", "updated_at")}),
        ("Customer", {"fields": ("name", "phone", "line1", "line2", "city", "state", "pincode", "customer_note")}),
        ("Amounts", {"fields": ("subtotal", "discount", "coupon_code", "gst_percent", "gst_amount", "shipping_fee", "total")}),
        ("Payment", {"fields": ("payment_method", "payment_status", "razorpay_order_id", "razorpay_payment_id")}),
        ("Updates for the customer", {"fields": ("tracking_info", "admin_note")}),
    )
    actions = ("mark_confirmed", "mark_packed", "mark_shipped", "mark_ready", "mark_delivered", "mark_paid")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        previous = Order.objects.filter(pk=obj.pk).values_list("status", flat=True).first() if change else None
        super().save_model(request, obj, form, change)
        if previous and previous != obj.status:
            if obj.status == Order.STATUS_CANCELLED:
                from .shop_api import restore_stock
                restore_stock(obj)
            notify_order_status(obj)

    def _move(self, request, queryset, new_status):
        count = 0
        for order in queryset.exclude(status__in=[Order.STATUS_CANCELLED, new_status]):
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])
            notify_order_status(order)
            count += 1
        self.message_user(request, f"{count} order(s) updated.")

    @admin.action(description="Mark as Confirmed")
    def mark_confirmed(self, request, queryset):
        self._move(request, queryset, Order.STATUS_CONFIRMED)

    @admin.action(description="Mark as Packed")
    def mark_packed(self, request, queryset):
        self._move(request, queryset, Order.STATUS_PACKED)

    @admin.action(description="Mark as Shipped")
    def mark_shipped(self, request, queryset):
        self._move(request, queryset, Order.STATUS_SHIPPED)

    @admin.action(description="Mark as Ready for pickup")
    def mark_ready(self, request, queryset):
        self._move(request, queryset, Order.STATUS_READY)

    @admin.action(description="Mark as Delivered")
    def mark_delivered(self, request, queryset):
        self._move(request, queryset, Order.STATUS_DELIVERED)

    @admin.action(description="Mark payment as Paid (cash/at store)")
    def mark_paid(self, request, queryset):
        count = 0
        for order in queryset.exclude(payment_status=Order.PAYMENT_PAID):
            order.payment_status = Order.PAYMENT_PAID
            order.save(update_fields=["payment_status", "updated_at"])
            count += 1
        self.message_user(request, f"{count} order(s) marked paid.")


from .models import RateAlertSettings, RateAlertState, RateAlertEvent


@admin.register(RateAlertSettings)
class RateAlertSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    list_display = ("__str__", "threshold", "is_enabled", "gold_enabled", "silver_enabled")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["threshold"].label = "Alert on price change (₹)"
        form.base_fields["threshold"].help_text = "For example, 500 sends an alert when Gold or Silver moves up or down by ₹500 from its previous alert. Minimum ₹1. Changes apply automatically to the running alert worker."
        return form

    fieldsets = (
        ("Price movement alerts", {"description": "Alerts compare main sell rates with the previous alert. Gold uses 10 grams; Silver uses 1 kilogram. Requires the watch_rate_alerts server worker and Firebase credentials.", "fields": ("is_enabled", "threshold", "gold_enabled", "silver_enabled")}),
    )

    def has_add_permission(self, request):
        return not RateAlertSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RateAlertEvent)
class RateAlertEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "label", "previous_rate", "current_rate", "change", "status", "attempts", "sent_at")
    list_filter = ("status", "rate_key")
    search_fields = ("label",)
    list_per_page = 25
    readonly_fields = tuple(field.name for field in RateAlertEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


from .models import DeviceToken
from .push_notifications import notify_admins


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = ("app", "user", "platform", "updated_at")
    list_filter = ("app", "platform")
    search_fields = ("user__username", "user__first_name")
    list_per_page = 50
    readonly_fields = ("token", "user", "app", "platform", "created_at", "updated_at")
    actions = ("send_test",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.action(description="Send a test notification to selected devices")
    def send_test(self, request, queryset):
        sent = 0
        for device in queryset:
            channel = "admin_alerts" if device.app == DeviceToken.APP_ADMIN else "customer_updates"
            sent += bool(send_push_notification(device.token, "Test notification",
                "Notifications from Shree Rudra Bullion are working.", {"type": "test"}, channel=channel))
        self.message_user(request, f"Sent {sent} of {queryset.count()} test notifications.",
                          messages.SUCCESS if sent else messages.WARNING)


from .models import AppUpdateSettings


@admin.register(AppUpdateSettings)
class AppUpdateSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    fieldsets = (
        ("Mandatory update", {
            "description": "Customers on an older Android app see this message and cannot use the app until they update. "
                           "Raise a minimum only after that version is live on the Play Store / App Store.",
            "fields": ("min_android_version_code", "play_store_url", "min_ios_build", "app_store_url", "message"),
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from .app_version import clear_cache
        clear_cache()

    def has_add_permission(self, request):
        return not AppUpdateSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


from django.utils import timezone as _tz  # noqa: E402

from .models import PushBroadcast  # noqa: E402
from .push_notifications import send_broadcast  # noqa: E402


@admin.register(PushBroadcast)
class PushBroadcastAdmin(admin.ModelAdmin):
    """Write a title and message, press Save, and it goes to customer phones."""
    list_display = ("title", "audience", "customer", "delivered", "devices", "sent_by", "sent_at")
    list_filter = ("audience", "sent_at")
    search_fields = ("title", "message")
    autocomplete_fields = ("customer",)
    fields = ("title", "message", "audience", "customer", "open_screen")

    def get_readonly_fields(self, request, obj=None):
        # A sent notification is a record of what went out; it can't be edited.
        if obj and obj.sent_at:
            return ("title", "message", "audience", "customer", "open_screen", "devices", "delivered", "sent_by", "sent_at")
        return ()

    def get_fields(self, request, obj=None):
        if obj and obj.sent_at:
            return self.get_readonly_fields(request, obj)
        return self.fields

    def has_change_permission(self, request, obj=None):
        return obj is None or not obj.sent_at

    def save_model(self, request, obj, form, change):
        obj.sent_by = request.user
        super().save_model(request, obj, form, change)
        devices, delivered = send_broadcast(obj)
        obj.devices, obj.delivered, obj.sent_at = devices, delivered, _tz.now()
        obj.save(update_fields=["devices", "delivered", "sent_at"])
        if delivered:
            self.message_user(request, f"Notification sent to {delivered} of {devices} phones.", messages.SUCCESS)
        elif devices:
            self.message_user(request, f"Could not deliver to any of {devices} phones. Check Firebase settings.", messages.WARNING)
        else:
            self.message_user(request, "No phones found for this audience.", messages.WARNING)
