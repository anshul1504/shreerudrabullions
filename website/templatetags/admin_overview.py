"""Permission-aware, read-only summary for the admin landing page."""
from django import template
from django.apps import apps
from django.contrib import admin
from django.urls import reverse

register = template.Library()


@register.simple_tag(takes_context=True)
def business_overview(context):
    request = context["request"]
    cards = []
    definitions = [
        ("Order", "Orders", "fas fa-shopping-bag", {"status": "placed"}, "awaiting confirmation"),
        ("RateBooking", "Rate bookings", "fas fa-chart-line", {"status": "pending"}, "awaiting confirmation"),
        ("AppSignupRequest", "App sign-ups", "fas fa-user-plus", {"status": "pending"}, "waiting for approval"),
        ("Product", "Products", "fas fa-gem", {"is_active": True, "is_in_stock": True}, "active and in stock"),
        ("ContactEnquiry", "Enquiries", "fas fa-inbox", None, "customer messages"),
    ]
    for name, label, icon, attention, caption in definitions:
        model = apps.get_model("website", name)
        model_admin = admin.site._registry.get(model)
        if model_admin is None or not model_admin.has_view_permission(request):
            continue
        queryset = model_admin.get_queryset(request)
        if attention:
            matching = queryset.filter(**attention)
            if name == "Product":
                matching = matching.exclude(stock_quantity=0)
            detail = f"{matching.count()} {caption}"
        else:
            detail = caption
        cards.append({
            "label": label, "icon": icon, "count": queryset.count(),
            "detail": detail,
            "url": reverse(f"admin:website_{model._meta.model_name}_changelist"),
        })
    order_model = apps.get_model("website", "Order")
    order_admin = admin.site._registry.get(order_model)
    orders = []
    if order_admin and order_admin.has_view_permission(request):
        for order in order_admin.get_queryset(request).order_by("-created_at")[:5]:
            orders.append({
                "number": order.number, "customer": order.name,
                "total": order.total, "status": order.get_status_display(),
                "url": reverse("admin:website_order_change", args=[order.pk]),
            })
    return {"cards": cards, "orders": orders}


# Admin sections, in the order the business uses them. Models not listed
# here still show up under "Other" so nothing is ever hidden by accident.
ADMIN_SECTIONS = (
    ("Sales", "fas fa-shopping-bag", "Orders, rate bookings and offers",
     ("Order", "RateBooking", "Coupon", "CustomerAddress")),
    ("Live rates", "fas fa-chart-line", "Rate margins, booking hours and notifications",
     ("LiveRateSettings", "BookingSettings", "RateAlertSettings", "RateAlertEvent", "OurRatesSettings", "DeviceToken")),
    ("Catalogue", "fas fa-gem", "Products, categories and shop charges",
     ("Product", "ProductCategory", "ProductSubCategory", "ShopSettings")),
    ("Customers", "fas fa-users", "Notifications, accounts, approvals and messages",
     ("PushBroadcast", "AppSignupRequest", "AppProfileUpdateRequest", "User", "Group", "ContactEnquiry")),
    ("Website & app content", "fas fa-desktop", "Phone numbers, banners and pages",
     ("WebsiteSettings", "HomeSlider", "AboutPage", "PageHeader", "StoreLocation",
      "CommunitySection", "Testimonial")),
)


@register.simple_tag
def admin_sections(app_list):
    """Regroup Django's per-app model list into business sections."""
    models = {}
    for app in app_list:
        for model in app.get("models", []):
            models[model.get("object_name")] = model
    sections = []
    for title, icon, caption, names in ADMIN_SECTIONS:
        items = [models.pop(name) for name in names if name in models]
        if items:
            sections.append({"title": title, "icon": icon, "caption": caption, "models": items})
    if models:
        sections.append({"title": "Other", "icon": "fas fa-ellipsis-h", "caption": "",
                         "models": list(models.values())})
    return sections
