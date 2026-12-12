from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    AboutPage,
    BookingSettings,
    AppSignupRequest,
    AppProfileUpdateRequest,
    ContactEnquiry,
    HomeSlider,
    Product,
    ProductCategory,
    WebsiteSettings,
)
from .views import (
    _fetch_market_bullion_rates,
    get_bullion_rate_rows,
    get_market_base_rates,
    get_market_summary,
    get_our_rate_rows,
)


def _absolute_image_url(request, image):
    if not image:
        return ""
    try:
        return request.build_absolute_uri(image.url)
    except ValueError:
        return ""


class SignupRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    mobile = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(min_length=6, max_length=128, write_only=True)
    confirm_password = serializers.CharField(min_length=6, max_length=128, write_only=True)
    message = serializers.CharField(required=False, allow_blank=True)
    fcm_token = serializers.CharField(required=False, allow_blank=True)

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Enter your full name.")
        return value

    def validate_mobile(self, value):
        mobile = "".join(ch for ch in value if ch.isdigit())
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        if len(mobile) != 10 or mobile[0] not in "6789":
            raise serializers.ValidationError("Enter a valid 10 digit Indian mobile number.")
        if User.objects.filter(username=mobile).exists():
            raise serializers.ValidationError("An account with this mobile number already exists. Please login.")
        return mobile

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Password and confirm password must match."})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs


class AppSignupRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignupRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        password_hash = make_password(data["password"])
        # Accounts are active immediately; the signup record is kept so admin can see who joined.
        user = User.objects.create(
            username=data["mobile"],
            first_name=data["name"],
            email=data.get("email", ""),
            password=password_hash,
            is_active=True,
        )
        signup, _ = AppSignupRequest.objects.update_or_create(
            mobile=data["mobile"],
            defaults={
                "name": data["name"],
                "email": data.get("email", ""),
                "fcm_token": data.get("fcm_token", ""),
                "password_hash": password_hash,
                "message": data.get("message", ""),
                "status": AppSignupRequest.STATUS_APPROVED,
                "reviewed_at": timezone.now(),
            },
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "id": signup.id,
                "status": signup.status,
                "message": "Your account has been created. You can now sign in with your mobile number and password.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {"id": user.id, "name": user.first_name, "mobile": user.username},
            },
            status=status.HTTP_201_CREATED,
        )


class AppSignupStatusView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        mobile = "".join(ch for ch in str(request.query_params.get("mobile", "")) if ch.isdigit())
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        if len(mobile) != 10:
            return Response({"detail": "Enter a valid mobile number."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            signup = AppSignupRequest.objects.get(mobile=mobile)
        except AppSignupRequest.DoesNotExist:
            if User.objects.filter(username=mobile, is_active=True).exists():
                return Response(
                    {
                        "mobile": mobile,
                        "status": AppSignupRequest.STATUS_APPROVED,
                        "message": "Your account is approved. Please login.",
                    }
                )
            return Response({"detail": "Signup request not found."}, status=status.HTTP_404_NOT_FOUND)
        messages = {
            AppSignupRequest.STATUS_PENDING: "Your request is currently under review. Our team will get back to you within 24-48 hours.",
            AppSignupRequest.STATUS_APPROVED: "Your account has been approved. You can now log in with your mobile number and password.",
            AppSignupRequest.STATUS_REJECTED: "Your request was rejected. Please contact support.",
        }
        return Response(
            {
                "mobile": mobile,
                "status": signup.status,
                "message": messages.get(signup.status, "Signup request status updated."),
            }
        )


class MobileLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        mobile = "".join(ch for ch in str(request.data.get("mobile", "")) if ch.isdigit())
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        password = request.data.get("password", "")
        user = authenticate(request, username=mobile, password=password)
        if not user:
            return Response(
                {"detail": "Invalid mobile number or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Your account is not active yet."},
                status=status.HTTP_403_FORBIDDEN,
            )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "name": user.get_full_name() or user.first_name or user.username,
                    "mobile": user.username,
                },
            }
        )


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # A mobile number and a new password do not prove account ownership.
        # Keep the endpoint compatible with installed clients, without mutating
        # credentials or revealing whether the supplied account exists.
        return Response(
            {"detail": "Please contact the Shree Rudra desk to verify your identity and recover your account."},
            status=status.HTTP_400_BAD_REQUEST,
        )


def _home_product_data(request, product):
    photo = next(iter(product.images.all()), None)
    return {
        "id": product.id, "title": product.title, "slug": product.slug,
        "category": product.category.title if product.category else "",
        "metal_type": product.metal_type, "price": str(product.price),
        "is_in_stock": product.is_in_stock and product.stock_quantity != 0,
        "old_price": str(product.old_price) if product.old_price else "",
        "image": _absolute_image_url(request, photo.image if photo else None),
    }


def _home_product_sections(request, catalogue, categories):
    sections = []
    metal_sets = []

    def add(key, title, subtitle, products, metal="", query=""):
        items = list(products[:6])
        if items:
            sections.append({"key": key, "title": title, "subtitle": subtitle,
                             "metal": metal, "query": query,
                             "products": [_home_product_data(request, p) for p in items]})
        return {p.pk for p in items}

    add("new_arrivals", "New Arrivals", "Fresh from our collection", catalogue)
    for metal, title in (("gold", "Gold Collection"), ("silver", "Silver Collection")):
        ids = add(metal, title, "Explore by metal", catalogue.filter(metal_type=metal), metal=metal)
        if ids:
            metal_sets.append(ids)
    for category in categories[:4]:
        items = list(catalogue.filter(category=category)[:6])
        # Avoid repeating an identical metal collection under a category heading.
        if items and {p.pk for p in items} not in metal_sets:
            add("category_" + category.slug, category.title, "Shop the collection", items, query=category.title)
    return sections


class AppHomeAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        site = WebsiteSettings.objects.first()
        sliders = HomeSlider.objects.filter(is_active=True).order_by("position")
        all_categories = ProductCategory.objects.filter(is_active=True).order_by("position")
        catalogue = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images").order_by("-created_at", "-id")
        products = catalogue[:12]
        about = AboutPage.objects.prefetch_related("testimonials").first()
        return Response(
            {
                "site_name": site.site_name if site else "Shree Rudra Bullion",
                "tagline": site.tagline if site else "",
                "logo": _absolute_image_url(request, site.logo if site else None),
                "phone": site.phone if site else "",
                "booking_phone_numbers": site.booking_phone_numbers if site else [],
                "help_phone_numbers": site.help_phone_numbers if site else [],
                "address": site.address if site else "",
                "footer_text": site.footer_text if site else "",
                "weekday_label": site.weekday_label if site else "",
                "weekday_time": site.weekday_time if site else "",
                "sunday_label": site.sunday_label if site else "",
                "sunday_time": site.sunday_time if site else "",
                "app_home_page_is_visible": site.app_home_page_is_visible if site else True,
                "app_products_page_is_visible": site.app_products_page_is_visible if site else True,
                "sliders": [
                    {
                        "title": slide.title,
                        "image": _absolute_image_url(request, slide.image),
                        "link": slide.link,
                    }
                    for slide in sliders
                ],
                "categories": [
                    {
                        "id": category.id,
                        "title": category.title,
                        "subtitle": category.subtitle,
                        "slug": category.slug,
                        "image": _absolute_image_url(request, category.banner_image),
                    }
                    for category in all_categories
                ],
                "products": [_home_product_data(request, product) for product in products],
                "product_sections": _home_product_sections(request, catalogue, all_categories),
                "testimonials": [
                    {
                        "name": testimonial.name,
                        "role": testimonial.role,
                        "message": testimonial.message,
                        "photo": _absolute_image_url(request, testimonial.photo),
                    }
                    for testimonial in about.testimonials.all()
                ] if about else [],
            }
        )


class AppAboutAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        about = AboutPage.objects.prefetch_related("testimonials", "brands").first()
        if not about:
            return Response(
                {
                    "header_title": "About Us",
                    "header_subtitle": "",
                    "header_background": "",
                    "vision_title": "",
                    "vision_text": "",
                    "mission_title": "",
                    "mission_text": "",
                    "who_title": "",
                    "who_subtitle": "",
                    "who_description": "",
                    "who_button_text": "",
                    "who_button_url": "",
                    "who_image": "",
                    "brands": [],
                    "testimonials": [],
                }
            )
        return Response(
            {
                "header_title": about.header_title,
                "header_subtitle": about.header_subtitle,
                "header_background": _absolute_image_url(request, about.header_background),
                "vision_title": about.vision_title,
                "vision_text": about.vision_text,
                "mission_title": about.mission_title,
                "mission_text": about.mission_text,
                "who_title": about.who_title,
                "who_subtitle": about.who_subtitle,
                "who_description": about.who_description,
                "who_button_text": about.who_button_text,
                "who_button_url": about.who_button_url,
                "who_image": _absolute_image_url(request, about.who_image_back),
                "brands": [
                    {
                        "name": brand.name,
                        "logo": _absolute_image_url(request, brand.logo),
                    }
                    for brand in about.brands.all()
                ],
                "testimonials": [
                    {
                        "name": testimonial.name,
                        "role": testimonial.role,
                        "message": testimonial.message,
                        "photo": _absolute_image_url(request, testimonial.photo),
                    }
                    for testimonial in about.testimonials.all()
                ],
            }
        )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        signup = AppSignupRequest.objects.filter(mobile=user.username).first()
        return Response(
            {
                "id": user.id,
                "name": user.get_full_name() or user.first_name or user.username,
                "mobile": user.username,
                "profile_image": _absolute_image_url(request, signup.profile_image if signup else None),
            }
        )

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        signup = AppSignupRequest.objects.filter(mobile=request.user.username).first()
        if not signup:
            return Response({"detail": "Profile record not found."}, status=status.HTTP_404_NOT_FOUND)
        image = request.FILES.get("profile_image")
        if not image:
            return Response({"detail": "Profile image is required."}, status=status.HTTP_400_BAD_REQUEST)
        signup.profile_image = image
        signup.save(update_fields=["profile_image"])
        return Response({"message": "Profile image updated.", "profile_image": _absolute_image_url(request, signup.profile_image)})


class ProfileUpdateRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        name = str(request.data.get("name", "")).strip()
        mobile = "".join(ch for ch in str(request.data.get("mobile", "")) if ch.isdigit())
        if mobile.startswith("91") and len(mobile) == 12:
            mobile = mobile[2:]
        city = str(request.data.get("city", "")).strip()
        message = str(request.data.get("message", "")).strip()
        if len(name) < 3:
            return Response({"detail": "Enter your full name."}, status=status.HTTP_400_BAD_REQUEST)
        if len(mobile) != 10 or mobile[0] not in "6789":
            return Response({"detail": "Enter a valid 10 digit mobile number."}, status=status.HTTP_400_BAD_REQUEST)
        AppProfileUpdateRequest.objects.create(
            user=request.user,
            name=name,
            mobile=mobile,
            city=city,
            message=message,
        )
        return Response({"message": "Your profile changes have been submitted for admin approval."}, status=status.HTTP_201_CREATED)


class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        password = str(request.data.get("current_password", ""))
        reason = str(request.data.get("reason", "")).strip()
        user = authenticate(request, username=request.user.username, password=password)
        if not user:
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)

        ContactEnquiry.objects.create(
            name=request.user.get_full_name() or request.user.first_name or request.user.username,
            email=request.user.email or "app-delete@local.invalid",
            phone=request.user.username,
            enquiry_type="bulk_order",
            subject="App account deletion request",
            message=reason or "User requested permanent account deletion from the Android app.",
        )
        AppSignupRequest.objects.filter(mobile=request.user.username).delete()
        request.user.delete()
        return Response({"message": "Your account has been deleted permanently."})


class LiveRatesAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        booking = BookingSettings.load()
        buy_open = booking.is_enabled and booking.allow_buy
        sell_open = booking.is_enabled and booking.allow_sell
        if not buy_open and not sell_open:
            booking_notice = "Buy / Sell is currently closed. " + booking.closed_message
        elif not buy_open:
            booking_notice = "Buy bookings are currently closed. Sell bookings are open."
        elif not sell_open:
            booking_notice = "Sell bookings are currently closed. Buy bookings are open."
        else:
            booking_notice = ""
        site = WebsiteSettings.objects.first()
        market = _fetch_market_bullion_rates()
        rate_rows, rate_source, rate_updated = get_bullion_rate_rows(site, market)
        return Response(
            {
                "market_open": market.get("market_open", False),
                "marquee_top": site.rates_marquee_top if site else "",
                "marquee_bottom": "     •     ".join(filter(None, [booking_notice, site.rates_marquee_bottom if site else ""])),
                "buy_booking_open": buy_open,
                "booking_phone_numbers": site.booking_phone_numbers if site else [],
                "help_phone_numbers": site.help_phone_numbers if site else [],
                "sell_booking_open": sell_open,
                "booking_notice": booking_notice,
                "rate_source": rate_source,
                "rate_updated": rate_updated,
                "market_summary": get_market_summary(market),
                "market_base_rates": get_market_base_rates(market),
                "rows": get_our_rate_rows(rate_rows, settings_obj=True),
            },
            headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
        )


class ProductListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        products = Product.objects.filter(is_active=True).select_related("category", "subcategory").order_by("-created_at", "-id")
        data = []
        for product in products:
            data.append(
                {
                    "id": product.id,
                    "title": product.title,
                    "slug": product.slug,
                    "category": product.category.title if product.category else "",
                    "subcategory": product.subcategory.title if product.subcategory else "",
                    "metal_type": product.metal_type,
                    "purity": product.purity,
                    "price": str(product.price),
                    "old_price": str(product.old_price) if product.old_price else "",
                    "weight": str(product.weight) if product.weight else "",
                    "is_in_stock": product.is_in_stock and product.stock_quantity != 0,
                    "image": _absolute_image_url(request, product.images.first().image if product.images.exists() else None),
                }
            )
        return Response({"products": data})


class ProductDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            product = Product.objects.select_related("category", "subcategory").get(slug=slug, is_active=True)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "id": product.id,
                "title": product.title,
                "slug": product.slug,
                "category": product.category.title if product.category else "",
                "subcategory": product.subcategory.title if product.subcategory else "",
                "metal_type": product.metal_type,
                "purity": product.purity,
                "price": str(product.price),
                "old_price": str(product.old_price) if product.old_price else "",
                "weight": str(product.weight) if product.weight else "",
                "weight_grams": str(product.weight_grams) if product.weight_grams is not None else "",
                "max_quantity": product.max_order_quantity,
                "making_charges": str(product.making_charges) if product.making_charges else "",
                "hallmark": product.hallmark,
                "description": product.description,
                "shipping_details": product.shipping_details,
                "is_in_stock": product.is_in_stock and product.stock_quantity != 0,
                "images": [
                    _absolute_image_url(request, image.image)
                    for image in product.images.all()
                ],
            }
        )


class CategoryListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        categories = ProductCategory.objects.filter(is_active=True).order_by("position")
        return Response(
            {
                "categories": [
                    {
                        "id": category.id,
                        "title": category.title,
                        "subtitle": category.subtitle,
                        "slug": category.slug,
                        "image": _absolute_image_url(request, category.banner_image),
                    }
                    for category in categories
                ]
            }
        )


class ContactAPIView(APIView):
    def get_permissions(self):
        # Contact details are public; sending an enquiry needs an account.
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        site = WebsiteSettings.objects.first()
        return Response(
            {
                "phone": site.phone if site else "",
                "booking_phone_numbers": site.booking_phone_numbers if site else [],
                "help_phone_numbers": site.help_phone_numbers if site else [],
                "email": site.email if site else "",
                "address": site.address if site else "",
                "footer_phone_numbers": [
                    number
                    for number in [
                        site.footer_phone_1 if site else "",
                        site.footer_phone_2 if site else "",
                        site.footer_phone_3 if site else "",
                        site.footer_phone_4 if site else "",
                    ]
                    if number
                ],
            }
        )

    def post(self, request):
        ContactEnquiry.objects.create(
            name=request.data.get("name") or request.user.first_name or request.user.username,
            email=request.data.get("email", ""),
            phone=request.data.get("phone") or request.user.username,
            enquiry_type=request.data.get("enquiry_type", "gold_bullion"),
            subject=request.data.get("subject", "App enquiry"),
            message=request.data.get("message", ""),
        )
        return Response({"message": "Your enquiry has been submitted."}, status=status.HTTP_201_CREATED)


class PrivacyPolicyAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "title": "Privacy Policy",
                "effective_date": "May 5, 2026",
                "content": "Shree Rudra Bullion & Jewels is committed to protecting your privacy and handling personal information responsibly. Please contact us for privacy-related questions or requests.",
            }
        )


class DeviceTokenView(APIView):
    """Remember which phone gets push notifications. Signed-out calls detach the phone from its user."""
    permission_classes = [AllowAny]

    def post(self, request):
        from .models import DeviceToken
        token = str(request.data.get("token", "")).strip()
        if not token or len(token) > 512:
            return Response({"detail": "A device token is required."}, status=status.HTTP_400_BAD_REQUEST)
        platform = str(request.data.get("platform", "android"))[:10] or "android"
        user = request.user if request.user.is_authenticated else None
        DeviceToken.objects.update_or_create(token=token, defaults={"user": user, "platform": platform, "app": DeviceToken.APP_CUSTOMER})
        return Response({"message": "Device registered."})
