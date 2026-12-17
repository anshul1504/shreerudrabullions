from django.utils import timezone
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator

class WebsiteSettings(models.Model):
    booking_phone_1 = models.CharField("Booking phone 1", max_length=20, blank=True, default="9977926475")
    booking_phone_2 = models.CharField("Booking phone 2", max_length=20, blank=True, default="8453034567")
    help_phone_1 = models.CharField("Help phone 1", max_length=20, blank=True, default="8485960005")
    help_phone_2 = models.CharField("Help phone 2", max_length=20, blank=True, default="9644211199")

    @property
    def booking_phone_numbers(self):
        return [p.strip() for p in (self.booking_phone_1, self.booking_phone_2) if p.strip()]

    @property
    def help_phone_numbers(self):
        return [p.strip() for p in (self.help_phone_1, self.help_phone_2) if p.strip()]

    rates_marquee_top = models.TextField(
        "Top marquee text", blank=True,
        default="Welcome to Shree Rudra Bullion • Contact our desk for business timings and trade enquiries.",
        help_text="Shown above the live-rate table. Leave blank to hide this line.",
    )
    rates_marquee_bottom = models.TextField(
        "Bottom marquee text", blank=True,
        default="Rates are indicative and subject to desk confirmation • Contact us to confirm your booking.",
        help_text="Shown below Gold and Silver futures. Leave blank to hide this line.",
    )

    RATE_SOURCE_CHOICES = (
        ("api", "API Live Rates"),
        ("manual", "Manual Admin Rates"),
        ("hybrid", "Hybrid (API + Admin Tuning)"),
    )
    RATE_FORMULA_CHOICES = (
        ("+", "Addition (+)"),
        ("-", "Subtraction (-)"),
        ("*", "Multiply (*)"),
        ("/", "Divide (/)"),
        ("%", "Percentage Markup (%)"),
    )
    RATE_ADJUSTMENT_CHOICES = (
        ("+", "Addition (+)"),
        ("-", "Subtraction (-)"),
    )
    site_name = models.CharField(max_length=200, default="Shree Rudra Bullion")
    tagline = models.CharField(max_length=255, blank=True)

    logo = models.ImageField(upload_to="site/", blank=True, null=True)
    footer_logo = models.ImageField(upload_to="site/", blank=True, null=True)

    phone = models.CharField(max_length=20, blank=True)
    footer_phone_1 = models.CharField("Footer phone 1", max_length=20, blank=True)
    footer_phone_2 = models.CharField("Footer phone 2", max_length=20, blank=True)
    footer_phone_3 = models.CharField("Footer phone 3", max_length=20, blank=True)
    footer_phone_4 = models.CharField("Footer phone 4", max_length=20, blank=True)
    email = models.EmailField(blank=True)

    address = models.TextField(blank=True)

    # 🔥 NEW: WhatsApp QR Image
    whatsapp_qr = models.ImageField(
        upload_to="site/qr/",
        blank=True,
        null=True,
        help_text="Upload WhatsApp QR Code (PNG/JPG)"
    )

    # 🔥 OFFICE TIMINGS (NEW)
    weekday_label = models.CharField(
        max_length=100,
        default="Monday - Saturday"
    )
    weekday_time = models.CharField(
        max_length=100,
        default="11am - 7pm ET"
    )

    sunday_label = models.CharField(
        max_length=100,
        default="Sunday"
    )
    sunday_time = models.CharField(
        max_length=100,
        default="11am - 6pm ET"
    )

    footer_text = models.TextField(blank=True)

    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    youtube = models.URLField(blank=True)

    meta_keywords = models.CharField(max_length=255, blank=True)
    meta_description = models.CharField(max_length=255, blank=True)
    gold_rate = models.CharField(max_length=100, blank=True, default="")
    silver_rate = models.CharField(max_length=100, blank=True, default="")
    gold_buy_rate = models.CharField(max_length=100, blank=True, default="")
    gold_sell_rate = models.CharField(max_length=100, blank=True, default="")
    silver_buy_rate = models.CharField(max_length=100, blank=True, default="")
    silver_sell_rate = models.CharField(max_length=100, blank=True, default="")
    our_gold_rate = models.CharField(max_length=100, blank=True, default="")
    our_silver_rate = models.CharField(max_length=100, blank=True, default="")
    our_gold_buy_rate = models.CharField(max_length=100, blank=True, default="")
    our_gold_sell_rate = models.CharField(max_length=100, blank=True, default="")
    our_silver_buy_rate = models.CharField(max_length=100, blank=True, default="")
    our_silver_sell_rate = models.CharField(max_length=100, blank=True, default="")
    rate_last_updated = models.CharField(max_length=100, blank=True, default="")
    rate_source_mode = models.CharField(
        max_length=20,
        choices=RATE_SOURCE_CHOICES,
        default="api",
        help_text="Choose whether live rates come from API or manual admin values.",
    )
    goldrates_cloud_api_url = models.URLField(
        "GoldRates Cloud API URL",
        blank=True,
        default="",
        help_text="GoldRates Cloud live-rate endpoint. Leave blank to use the server default.",
    )
    goldrates_cloud_api_key = models.CharField(
        "GoldRates Cloud API key",
        max_length=100,
        blank=True,
        default="",
        help_text="Update this key from admin when GoldRates Cloud provides a new API key.",
    )
    gold_buy_formula_operator = models.CharField(
        "Gold buy formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
        help_text="Formula applied to the displayed 10 gm Gold market rate for dealer buy.",
    )
    gold_buy_formula_value = models.FloatField(
        "Gold buy formula value",
        default=0.0,
        help_text="Value used by the Gold dealer buy formula.",
    )
    gold_formula_operator = models.CharField(
        "Gold sell formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
        help_text="Formula applied to the displayed 10 gm Gold market rate for dealer sell.",
    )
    gold_formula_value = models.FloatField(
        "Gold sell formula value",
        default=0.0,
        help_text="Value used by the Gold dealer sell formula.",
    )
    silver_buy_formula_operator = models.CharField(
        "Silver buy formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
        help_text="Formula applied to the displayed 10 gm Silver market rate for dealer buy.",
    )
    silver_buy_formula_value = models.FloatField(
        "Silver buy formula value",
        default=0.0,
        help_text="Value used by the Silver dealer buy formula.",
    )
    silver_formula_operator = models.CharField(
        "Silver sell formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
        help_text="Formula applied to the displayed 10 gm Silver market rate for dealer sell.",
    )
    silver_formula_value = models.FloatField(
        "Silver sell formula value",
        default=0.0,
        help_text="Value used by the Silver dealer sell formula.",
    )
    gold_display_multiplier = models.FloatField(default=1.0, help_text="Convert API gold gram price to display unit. Use 1 for gram rate.")
    silver_display_multiplier = models.FloatField(default=1.0, help_text="Convert API silver gram price to display unit. Use 1 for gram rate.")
    spread_pct = models.FloatField(default=0.5, help_text="Legacy/common spread percent (used if metal-specific spreads are empty).")
    gold_spread_pct = models.FloatField(default=0.16, help_text="Hybrid mode: gold buy/sell spread percent.")
    silver_spread_pct = models.FloatField(default=0.59, help_text="Hybrid mode: silver buy/sell spread percent.")
    factor_gold995 = models.FloatField(default=1.0)
    factor_silver_chorsa = models.FloatField(default=1.0)
    factor_silver_kacchi = models.FloatField(default=1.0)
    factor_gold999_gst_buy = models.FloatField(default=1.01)
    factor_gold999_gst_sell = models.FloatField(default=1.016)
    factor_gold_future_buy = models.FloatField(default=0.99)
    factor_gold_future_sell = models.FloatField(default=0.995)
    factor_silver_future_buy = models.FloatField(default=1.06)
    factor_silver_future_sell = models.FloatField(default=1.06)
    use_exact_table_rates = models.BooleanField(default=False, help_text="If enabled, table rows use exact admin values below.")
    row_gold995_buy = models.CharField(max_length=100, blank=True, default="")
    row_gold995_sell = models.CharField(max_length=100, blank=True, default="")
    row_gold995_low = models.CharField(max_length=100, blank=True, default="")
    row_gold995_high = models.CharField(max_length=100, blank=True, default="")
    row_silver_chorsa_buy = models.CharField(max_length=100, blank=True, default="")
    row_silver_chorsa_sell = models.CharField(max_length=100, blank=True, default="")
    row_silver_chorsa_low = models.CharField(max_length=100, blank=True, default="")
    row_silver_chorsa_high = models.CharField(max_length=100, blank=True, default="")
    row_silver_kacchi_buy = models.CharField(max_length=100, blank=True, default="")
    row_silver_kacchi_sell = models.CharField(max_length=100, blank=True, default="")
    row_silver_kacchi_low = models.CharField(max_length=100, blank=True, default="")
    row_silver_kacchi_high = models.CharField(max_length=100, blank=True, default="")
    row_gold999gst_buy = models.CharField(max_length=100, blank=True, default="")
    row_gold999gst_sell = models.CharField(max_length=100, blank=True, default="")
    row_gold999gst_low = models.CharField(max_length=100, blank=True, default="")
    row_gold999gst_high = models.CharField(max_length=100, blank=True, default="")
    row_goldfuture_buy = models.CharField(max_length=100, blank=True, default="")
    row_goldfuture_sell = models.CharField(max_length=100, blank=True, default="")
    row_goldfuture_low = models.CharField(max_length=100, blank=True, default="")
    row_goldfuture_high = models.CharField(max_length=100, blank=True, default="")
    row_silverfuture_buy = models.CharField(max_length=100, blank=True, default="")
    row_silverfuture_sell = models.CharField(max_length=100, blank=True, default="")
    row_silverfuture_low = models.CharField(max_length=100, blank=True, default="")
    row_silverfuture_high = models.CharField(max_length=100, blank=True, default="")
    gold_rtgs_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_rtgs_buy_value = models.FloatField(default=0.0)
    gold_rtgs_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_rtgs_sell_value = models.FloatField(default=0.0)
    silver_rtgs_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_rtgs_buy_value = models.FloatField(default=0.0)
    silver_rtgs_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_rtgs_sell_value = models.FloatField(default=0.0)
    silver_peti_rtgs_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_peti_rtgs_buy_value = models.FloatField(default=0.0)
    silver_peti_rtgs_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_peti_rtgs_sell_value = models.FloatField(default=0.0)
    gold_999_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_999_buy_value = models.FloatField(default=0.0)
    gold_999_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_999_sell_value = models.FloatField(default=0.0)
    gold_9950_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_9950_buy_value = models.FloatField(default=0.0)
    gold_9950_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    gold_9950_sell_value = models.FloatField(default=0.0)
    silver_peti_tukda_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_peti_tukda_buy_value = models.FloatField(default=0.0)
    silver_peti_tukda_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_peti_tukda_sell_value = models.FloatField(default=0.0)
    silver_chorsa_99_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_chorsa_99_buy_value = models.FloatField(default=0.0)
    silver_chorsa_99_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_chorsa_99_sell_value = models.FloatField(default=0.0)
    silver_kacchi_50_90_buy_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_kacchi_50_90_buy_value = models.FloatField(default=0.0)
    silver_kacchi_50_90_sell_operator = models.CharField(max_length=1, choices=RATE_ADJUSTMENT_CHOICES, default="+")
    silver_kacchi_50_90_sell_value = models.FloatField(default=0.0)
    app_home_page_is_visible = models.BooleanField("Show Home page in mobile app", default=True)
    app_products_page_is_visible = models.BooleanField("Show Products page in mobile app", default=True)
    gold_rtgs_is_active = models.BooleanField(default=True)
    silver_rtgs_is_active = models.BooleanField(default=True)
    silver_peti_rtgs_is_active = models.BooleanField(default=True)
    gold_999_is_active = models.BooleanField(default=True)
    gold_9950_is_active = models.BooleanField(default=True)
    silver_peti_tukda_is_active = models.BooleanField(default=True)
    silver_chorsa_99_is_active = models.BooleanField(default=True)
    silver_kacchi_50_90_is_active = models.BooleanField(default=True)
    gold_rtgs_buy_is_visible = models.BooleanField(default=True)
    gold_rtgs_sell_is_visible = models.BooleanField(default=True)
    silver_rtgs_buy_is_visible = models.BooleanField(default=True)
    silver_rtgs_sell_is_visible = models.BooleanField(default=True)
    silver_peti_rtgs_buy_is_visible = models.BooleanField(default=True)
    silver_peti_rtgs_sell_is_visible = models.BooleanField(default=True)
    gold_999_buy_is_visible = models.BooleanField(default=True)
    gold_999_sell_is_visible = models.BooleanField(default=True)
    gold_9950_buy_is_visible = models.BooleanField(default=True)
    gold_9950_sell_is_visible = models.BooleanField(default=True)
    silver_peti_tukda_buy_is_visible = models.BooleanField(default=True)
    silver_peti_tukda_sell_is_visible = models.BooleanField(default=True)
    silver_chorsa_99_buy_is_visible = models.BooleanField(default=True)
    silver_chorsa_99_sell_is_visible = models.BooleanField(default=True)
    silver_kacchi_50_90_buy_is_visible = models.BooleanField(default=True)
    silver_kacchi_50_90_sell_is_visible = models.BooleanField(default=True)

    def __str__(self):
        return "Website Settings"

    class Meta:
        verbose_name_plural = "Website Settings"


class LiveRateSettings(WebsiteSettings):
    class Meta:
        proxy = True
        verbose_name = "Live Rate Adjustment"
        verbose_name_plural = "Live Rate Adjustments"


class OurRatesSettings(models.Model):
    RATE_FORMULA_CHOICES = WebsiteSettings.RATE_FORMULA_CHOICES

    gold_buy_formula_operator = models.CharField(
        "Gold buy formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
    )
    gold_buy_formula_value = models.FloatField("Gold buy formula value", default=0.0)
    gold_sell_formula_operator = models.CharField(
        "Gold sell formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
    )
    gold_sell_formula_value = models.FloatField("Gold sell formula value", default=0.0)
    silver_buy_formula_operator = models.CharField(
        "Silver buy formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
    )
    silver_buy_formula_value = models.FloatField("Silver buy formula value", default=0.0)
    silver_sell_formula_operator = models.CharField(
        "Silver sell formula",
        max_length=1,
        choices=RATE_FORMULA_CHOICES,
        default="+",
    )
    silver_sell_formula_value = models.FloatField("Silver sell formula value", default=0.0)

    def __str__(self):
        return "Our Rates Settings"

    class Meta:
        verbose_name = "Our Rates Settings"
        verbose_name_plural = "Our Rates Settings"

from django.db import models

class PageHeader(models.Model):
    PAGE_CHOICES = (
        ('about', 'About Page'),
        ('contact', 'Contact Page'),
        ('shop', 'Products Page'),
        ('bullion_rates', 'Live Rates Page'),
    )

    page = models.CharField(max_length=50, choices=PAGE_CHOICES, unique=True)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200, blank=True)
    background_image = models.ImageField(upload_to='page_headers/')

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.page} Header"

from django.db import models


class AboutPage(models.Model):
    # PAGE HEADER
    header_title = models.CharField(max_length=200)
    header_subtitle = models.CharField(max_length=200)
    header_background = models.ImageField(upload_to="about/header/")

    # VISION
    vision_title = models.CharField(max_length=100, default="Our Vision")
    vision_text = models.TextField()

    # MISSION
    mission_title = models.CharField(max_length=100, default="Our Mission")
    mission_text = models.TextField()

    # WHO WE ARE
    who_title = models.CharField(max_length=100)
    who_subtitle = models.CharField(max_length=200)
    who_description = models.TextField()
    who_button_text = models.CharField(max_length=50)
    who_button_url = models.URLField()
    who_image_front = models.ImageField(upload_to="about/who/")
    who_image_back = models.ImageField(upload_to="about/who/")

    def __str__(self):
        return "About Page Content"

    class Meta:
        verbose_name = "About Page"
        verbose_name_plural = "About Page"


class Brand(models.Model):
    about_page = models.ForeignKey(AboutPage, on_delete=models.CASCADE, related_name="brands")
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to="brands/")

    def __str__(self):
        return self.name


class Testimonial(models.Model):
    about_page = models.ForeignKey(AboutPage, on_delete=models.CASCADE, related_name="testimonials")
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    message = models.TextField()
    photo = models.ImageField(upload_to="testimonials/")

    def __str__(self):
        return self.name


class ContactEnquiry(models.Model):
    ENQUIRY_TYPE_CHOICES = (
        ("jewellery", "Jewellery"),
        ("gold_bullion", "Gold Bullion"),
        ("silver_bullion", "Silver Bullion"),
        ("bulk_order", "Bulk Order"),
    )

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    enquiry_type = models.CharField(
        max_length=20,
        choices=ENQUIRY_TYPE_CHOICES,
        default="jewellery"
    )
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Contact enquiry"
        verbose_name_plural = "Contact enquiries"

    def __str__(self):
        return f"{self.name} - {self.email}"


class AppSignupRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    )

    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True)
    profile_image = models.ImageField(upload_to="app_profiles/", blank=True, null=True)
    fcm_token = models.TextField(blank=True)
    password_hash = models.CharField(max_length=128)
    city = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    admin_note = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "App Signup Request"
        verbose_name_plural = "App Signup Requests"

    def __str__(self):
        return f"{self.name} - {self.mobile}"


class AppProfileUpdateRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    )

    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="app_profile_update_requests")
    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=20)
    city = models.CharField(max_length=100, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "App Profile Update Request"
        verbose_name_plural = "App Profile Update Requests"

    def __str__(self):
        return f"{self.user.username} - {self.status}"


class StoreLocation(models.Model):
    title = models.CharField(max_length=200)
    address = models.TextField()
    phone = models.CharField(max_length=20, blank=True)

    weekday_timing = models.CharField(
        max_length=100,
        help_text="Example: Monday - Saturday 11am to 7pm"
    )

    weekend_timing = models.CharField(
        max_length=100,
        blank=True,
        help_text="Example: Sunday 11am to 6pm / Closed"
    )

    image = models.ImageField(upload_to="stores/")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Store Location"
        verbose_name_plural = "Store Locations"


# models.py

class HomeSlider(models.Model):
    title = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional (future use)"
    )
    image = models.ImageField(upload_to="home/slider/")
    link = models.URLField(
        blank=True,
        help_text="Image click URL (optional)"
    )
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["position"]
        verbose_name = "Home Slider"
        verbose_name_plural = "Home Sliders"

    def __str__(self):
        return f"Slider {self.position}"

# COMMUNITY SERVICE SECTION (HOME PAGE)

class CommunitySection(models.Model):
    title = models.CharField(
        max_length=200,
        default="Working for the Community"
    )
    subtitle = models.TextField(
        blank=True,
        help_text="Short description about social / community work"
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Community Section"
        verbose_name_plural = "Community Section"


class CommunityGallery(models.Model):
    section = models.ForeignKey(
        CommunitySection,
        on_delete=models.CASCADE,
        related_name="images"
    )
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to="community/")
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title or "Community Image"

    class Meta:
        ordering = ["position"]
        verbose_name = "Community Image"
        verbose_name_plural = "Community Images"


# PRODUCT CATEGORY

class ProductCategory(models.Model):
    title = models.CharField(max_length=100)
    subtitle = models.CharField(max_length=200, blank=True)
    banner_image = models.ImageField(upload_to="categories/banners/")
    slug = models.SlugField(unique=True)

    is_active = models.BooleanField(default=True)

    # 🔥 NEW FIELD (THIS IS THE KEY)
    show_on_home = models.BooleanField(
        default=False,
        help_text="Show this category on Home → Recent Arrivals"
    )

    position = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["position"]
        verbose_name = "Product category"
        verbose_name_plural = "Product categories"


class ProductSubCategory(models.Model):
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.CASCADE,
        related_name="subcategories"
    )
    title = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "title"]
        verbose_name = "Product sub-category"
        verbose_name_plural = "Product sub-categories"

    def __str__(self):
        return f"{self.category.title} - {self.title}"


class Product(models.Model):
    METAL_CHOICES = (
        ("gold", "Gold"),
        ("silver", "Silver"),
        ("diamond", "Diamond"),
        ("platinum", "Platinum"),
        ("other", "Other"),
    )

    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.CASCADE,
        related_name="products"
    )
    subcategory = models.ForeignKey(
        ProductSubCategory,
        on_delete=models.SET_NULL,
        related_name="products",
        blank=True,
        null=True
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)

    price = models.DecimalField(max_digits=10, decimal_places=2)
    old_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True
    )

    weight = models.DecimalField(
        max_digits=9,
        decimal_places=5,
        blank=True,
        null=True,
        help_text="Weight in KG (e.g. 0.0042 for 4.2 grams)"
    )

    is_in_stock = models.BooleanField(default=True)
    stock_quantity = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Pieces available to order online. Leave empty for no limit.",
    )
    metal_type = models.CharField(max_length=20, choices=METAL_CHOICES, default="gold")
    purity = models.CharField(max_length=30, blank=True, help_text="e.g. 22K, 24K, 999")
    making_charges = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    hallmark = models.CharField(max_length=100, blank=True, help_text="e.g. BIS Hallmarked")

    description = models.TextField(blank=True)
    shipping_details = models.TextField(
        default="Shipping available all over India",
        blank=True
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def weight_grams(self):
        # Product.weight is stored in kilograms; display units must be explicit.
        return self.weight * 1000 if self.weight is not None else None

    @property
    def is_orderable(self):
        return self.is_active and self.is_in_stock and self.stock_quantity != 0

    @property
    def max_order_quantity(self):
        if not self.is_orderable:
            return 0
        return min(self.stock_quantity, 10) if self.stock_quantity is not None else 10

    def __str__(self):
        return self.title


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"
    )
    image = models.ImageField(upload_to="products/gallery/")
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position"]

    def __str__(self):
        return f"{self.product.title} Image"


class BookingSettings(models.Model):
    """Admin controls for live-rate Buy/Sell bookings (single row)."""

    is_enabled = models.BooleanField(default=True, help_text="Turn bookings on or off in the apps and website.")
    allow_buy = models.BooleanField(default=True, help_text="Customers can book to buy.")
    allow_sell = models.BooleanField(default=True, help_text="Customers can book to sell.")
    rate_lock_seconds = models.PositiveIntegerField(
        default=120,
        help_text="How long the rate shown to the customer stays valid before they must refresh.",
    )
    min_gold_grams = models.DecimalField(max_digits=10, decimal_places=3, default=1)
    max_gold_grams = models.DecimalField(max_digits=10, decimal_places=3, default=1000)
    min_silver_grams = models.DecimalField(max_digits=12, decimal_places=3, default=100)
    max_silver_grams = models.DecimalField(max_digits=12, decimal_places=3, default=100000)
    max_amount_per_day = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        help_text="Maximum total booking value per customer per day. 0 means no limit.",
    )
    closed_message = models.CharField(
        max_length=200,
        default="Bookings are closed right now. Please try again during market hours.",
    )

    class Meta:
        verbose_name = "Booking Settings"
        verbose_name_plural = "Booking Settings"

    def __str__(self):
        return "Booking Settings"

    @classmethod
    def load(cls):
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings


class RateBooking(models.Model):
    SIDE_BUY = "buy"
    SIDE_SELL = "sell"
    SIDE_CHOICES = (
        (SIDE_BUY, "Customer buys"),
        (SIDE_SELL, "Customer sells"),
    )

    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_REJECTED = "rejected"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_CANCELLED, "Cancelled"),
    )

    quote_fingerprint = models.CharField(max_length=64, unique=True, null=True, blank=True, editable=False)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="rate_bookings")
    side = models.CharField(max_length=4, choices=SIDE_CHOICES)
    rate_key = models.CharField(max_length=50)
    rate_label = models.CharField(max_length=100)
    metal = models.CharField(max_length=20)
    unit = models.CharField(max_length=20, help_text="Unit the rate is quoted in, e.g. 10 GM or 1 KG.")
    unit_grams = models.DecimalField(max_digits=10, decimal_places=3)
    quantity_grams = models.DecimalField(max_digits=12, decimal_places=3)
    rate = models.DecimalField(max_digits=14, decimal_places=2, help_text="Locked rate per unit.")
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    customer_note = models.TextField(blank=True)
    admin_note = models.TextField(blank=True)
    rate_quoted_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Rate Booking"
        verbose_name_plural = "Rate Bookings"

    def __str__(self):
        return f"#{self.pk} {self.get_side_display()} {self.rate_label} {self.quantity_grams} g"


class ShopSettings(models.Model):
    """Admin controls for the online shop (single row)."""

    is_enabled = models.BooleanField(default=True, help_text="Turn online ordering on or off in the apps and website.")
    cod_enabled = models.BooleanField("Cash on delivery", default=True)
    pay_at_store_enabled = models.BooleanField("Pay at store (pickup)", default=True)
    online_payment_enabled = models.BooleanField(
        "Online payment (Razorpay)",
        default=True,
        help_text="Works only when Razorpay keys are set on the server.",
    )
    delivery_enabled = models.BooleanField(default=True)
    pickup_enabled = models.BooleanField("Store pickup", default=True)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=3, help_text="GST added to the product total.")
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    free_shipping_above = models.DecimalField(
        max_digits=12, decimal_places=2, default=0, help_text="Orders at or above this amount ship free. 0 means always charge."
    )
    max_cod_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=50000, help_text="Cash on delivery is hidden above this order total. 0 means no limit."
    )
    closed_message = models.CharField(max_length=200, default="Online orders are paused right now. Please contact the desk.")
    order_note = models.CharField(
        max_length=255,
        blank=True,
        default="Prices are confirmed by the desk at the current live rate before dispatch.",
    )

    class Meta:
        verbose_name = "Shop Settings"
        verbose_name_plural = "Shop Settings"

    def __str__(self):
        return "Shop Settings"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj


class Coupon(models.Model):
    TYPE_PERCENT = "percent"
    TYPE_FLAT = "flat"
    TYPE_CHOICES = ((TYPE_PERCENT, "Percent off"), (TYPE_FLAT, "Flat amount off"))

    code = models.CharField(max_length=30, unique=True, help_text="Customers type this code. Not case-sensitive.")
    discount_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_PERCENT)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_discount = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="0 means no cap.")
    valid_from = models.DateTimeField(blank=True, null=True)
    valid_until = models.DateTimeField(blank=True, null=True)
    usage_limit = models.PositiveIntegerField(default=0, help_text="Total uses allowed. 0 means unlimited.")
    used_count = models.PositiveIntegerField(default=0, editable=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code


class CustomerAddress(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="shop_addresses")
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    line1 = models.CharField("Address line 1", max_length=200)
    line2 = models.CharField("Address line 2", max_length=200, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, default="Madhya Pradesh")
    pincode = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Customer addresses"

    def __str__(self):
        return f"{self.name}, {self.city}"


class Order(models.Model):
    STATUS_PLACED = "placed"
    STATUS_CONFIRMED = "confirmed"
    STATUS_PACKED = "packed"
    STATUS_SHIPPED = "shipped"
    STATUS_READY = "ready"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = (
        (STATUS_PLACED, "Placed"),
        (STATUS_CONFIRMED, "Confirmed"),
        (STATUS_PACKED, "Packed"),
        (STATUS_SHIPPED, "Shipped"),
        (STATUS_READY, "Ready for pickup"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_CANCELLED, "Cancelled"),
    )

    PAY_COD = "cod"
    PAY_STORE = "store"
    PAY_ONLINE = "online"
    PAYMENT_METHOD_CHOICES = ((PAY_COD, "Cash on delivery"), (PAY_STORE, "Pay at store"), (PAY_ONLINE, "Online (Razorpay)"))

    PAYMENT_PENDING = "pending"
    PAYMENT_PAID = "paid"
    PAYMENT_FAILED = "failed"
    PAYMENT_REFUNDED = "refunded"
    PAYMENT_STATUS_CHOICES = (
        (PAYMENT_PENDING, "Pending"),
        (PAYMENT_PAID, "Paid"),
        (PAYMENT_FAILED, "Failed"),
        (PAYMENT_REFUNDED, "Refunded"),
    )

    DELIVERY = "delivery"
    PICKUP = "pickup"
    FULFILMENT_CHOICES = ((DELIVERY, "Home delivery"), (PICKUP, "Store pickup"))

    user = models.ForeignKey("auth.User", on_delete=models.PROTECT, related_name="shop_orders")
    number = models.CharField(max_length=20, unique=True, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PLACED)
    fulfilment = models.CharField(max_length=10, choices=FULFILMENT_CHOICES, default=DELIVERY)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, default=PAY_COD)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS_CHOICES, default=PAYMENT_PENDING)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    coupon_code = models.CharField(max_length=30, blank=True)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    shipping_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    line1 = models.CharField("Address line 1", max_length=200, blank=True)
    line2 = models.CharField("Address line 2", max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=6, blank=True)

    customer_note = models.TextField(blank=True)
    admin_note = models.TextField(blank=True, help_text="Shown to the customer in their order.")
    tracking_info = models.CharField(max_length=200, blank=True, help_text="Courier name and tracking number, if shipped.")

    razorpay_order_id = models.CharField(max_length=60, blank=True)
    razorpay_payment_id = models.CharField(max_length=60, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.number or f"Order {self.pk}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.number:
            self.number = f"SRB{self.created_at:%y%m}{self.pk:05d}"
            super().save(update_fields=["number"])

    @property
    def address_text(self):
        parts = [self.line1, self.line2, self.city, self.state, self.pincode]
        return ", ".join(part for part in parts if part)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="order_items")
    title = models.CharField(max_length=200)
    image = models.CharField(max_length=300, blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.title} x {self.quantity}"


class RateAlertSettings(models.Model):
    is_enabled = models.BooleanField(default=True)
    gold_enabled = models.BooleanField(default=True, help_text="Track every active Gold rate (RTGS, 999, 99.50).")
    silver_enabled = models.BooleanField(default=True, help_text="Track every active Silver rate (RTGS, Peti, Tukda, Chorsa, Kacchi).")
    threshold = models.DecimalField(max_digits=10, decimal_places=2, default=50,
        validators=[MinValueValidator(1)],
        help_text="Notify when the rate moves this many rupees from the previous alert. First observation only sets a baseline.")

    class Meta:
        verbose_name = "Rate alert settings"
        verbose_name_plural = "Rate alert settings"

    def __str__(self):
        return "Gold & silver price alerts"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class RateAlertState(models.Model):
    rate_key = models.CharField(max_length=50, primary_key=True)
    baseline = models.DecimalField(max_digits=16, decimal_places=2)
    last_observed = models.DecimalField(max_digits=16, decimal_places=2)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.rate_key


class RateAlertEvent(models.Model):
    rate_key = models.CharField(max_length=50)
    label = models.CharField(max_length=100)
    unit = models.CharField(max_length=20)
    previous_rate = models.DecimalField(max_digits=16, decimal_places=2)
    current_rate = models.DecimalField(max_digits=16, decimal_places=2)
    change = models.DecimalField(max_digits=16, decimal_places=2)
    details = models.TextField(blank=True, help_text="Every live rate of this metal at the time of the alert, one per line.")
    status = models.CharField(max_length=10, default="pending", choices=[("pending", "Pending"), ("sent", "Sent"), ("skipped", "Skipped")])
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "next_attempt_at"])]

    def __str__(self):
        return f"{self.label}: {self.change:+} ({self.status})"


DEFAULT_UPDATE_MESSAGE = (
    "नया अपडेट उपलब्ध है। ऐप चलाने के लिए कृपया ऐप अपडेट करें।\n"
    "A new version is available. Please update the app to continue."
)


class AppUpdateSettings(models.Model):
    min_android_version_code = models.PositiveIntegerField(
        default=0,
        verbose_name="Minimum Android version code",
        help_text="Android apps older than this cannot be used until they update. 0 turns this off. "
                  "Version codes: 1.1.4 = 11, 1.1.5 = 12, 1.1.6 = 13. "
                  "Only raise it after that version is live on the Play Store.",
    )
    min_ios_build = models.PositiveIntegerField(
        default=0,
        verbose_name="Minimum iPhone build number",
        help_text="iPhone apps with a lower build number must update first. 0 turns this off. "
                  "Only raise it after that build is live on the App Store.",
    )
    message = models.TextField(default=DEFAULT_UPDATE_MESSAGE, help_text="Shown to customers on an outdated app.")
    play_store_url = models.URLField(default="https://play.google.com/store/apps/details?id=com.shreerudra.bullion")
    app_store_url = models.URLField(blank=True, verbose_name="App Store URL",
                                    help_text="The iPhone app's App Store link, e.g. https://apps.apple.com/app/id1234567890")

    class Meta:
        verbose_name = "App update settings"
        verbose_name_plural = "App update settings"

    def __str__(self):
        return "Mandatory app update"

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]


class DeviceToken(models.Model):
    """A phone that can receive push notifications (customer app or the admin app)."""
    APP_CUSTOMER = "customer"
    APP_ADMIN = "admin"
    APP_CHOICES = [(APP_CUSTOMER, "Customer app"), (APP_ADMIN, "Admin app")]

    token = models.CharField(max_length=512, unique=True)
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, null=True, blank=True, related_name="device_tokens")
    app = models.CharField(max_length=10, choices=APP_CHOICES, default=APP_CUSTOMER)
    platform = models.CharField(max_length=10, default="android")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Notification device"
        verbose_name_plural = "Notification devices"
        ordering = ["-updated_at"]

    def __str__(self):
        owner = self.user.get_username() if self.user_id else "guest"
        return f"{self.get_app_display()} · {owner} · {self.platform}"


class PushBroadcast(models.Model):
    """A notification the shop writes in admin and sends to customer phones."""
    AUDIENCE_ALL = "all"
    AUDIENCE_LOGGED_IN = "logged_in"
    AUDIENCE_CUSTOMER = "customer"
    AUDIENCE_CHOICES = [
        (AUDIENCE_ALL, "Everyone who has the app"),
        (AUDIENCE_LOGGED_IN, "Only logged-in customers"),
        (AUDIENCE_CUSTOMER, "One customer"),
    ]

    title = models.CharField(max_length=80)
    message = models.TextField(max_length=500)
    audience = models.CharField(max_length=12, choices=AUDIENCE_CHOICES, default=AUDIENCE_ALL)
    customer = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="push_broadcasts", help_text="Only used when sending to one customer.")
    open_screen = models.CharField(max_length=10, default="home",
        choices=[("home", "Home"), ("rates", "Live rates")],
        help_text="Screen that opens when the customer taps the notification.")
    devices = models.PositiveIntegerField(default=0, editable=False)
    delivered = models.PositiveIntegerField(default=0, editable=False)
    sent_by = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "Custom notification"
        verbose_name_plural = "Send custom notification"
        ordering = ["-created_at"]

    def clean(self):
        if self.audience == self.AUDIENCE_CUSTOMER and not self.customer_id:
            raise ValidationError({"customer": "Choose the customer to send to."})

    def __str__(self):
        return self.title
