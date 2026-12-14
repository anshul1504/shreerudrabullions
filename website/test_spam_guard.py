import time

from django.contrib.auth.models import User
from django.core import signing
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .models import ContactEnquiry
from .spam_guard import TOKEN_SALT


def _token(age=10):
    return signing.dumps(int(time.time()) - age, salt=TOKEN_SALT)


class ContactSpamGuardTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse("website:contact")

    def post(self, **overrides):
        data = {
            "name": "Ramesh Jain",
            "email": "ramesh@example.com",
            "phone": "9876500000",
            "enquiry_type": "jewellery",
            "subject": "Ring",
            "message": "Please share the price of a 5 gram gold ring.",
            "form_token": _token(),
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    def test_genuine_enquiry_is_saved(self):
        response = self.post()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactEnquiry.objects.count(), 1)

    def test_hindi_enquiry_is_saved(self):
        self.post(message="कृपया 10 ग्राम सोने का भाव बताइए")
        self.assertEqual(ContactEnquiry.objects.count(), 1)

    def test_contact_page_renders_token_and_honeypot(self):
        html = self.client.get(self.url).content.decode()
        self.assertIn('name="form_token"', html)
        self.assertIn('name="company_website"', html)

    def test_spam_is_dropped_but_redirects_like_success(self):
        cases = [
            {"company_website": "http://bot.example"},
            {"form_token": ""},
            {"form_token": "forged"},
            {"form_token": _token(age=0)},
            {"message": "Boost your ranking https://cheap-seo.example"},
            {"message": "Visit www.example.com now"},
            {"message": "Привет, хотел узнать цену"},
            {"message": "We offer SEO and backlinks"},
            {"email": "not-an-email"},
            {"name": ""},
        ]
        for overrides in cases:
            with self.subTest(overrides=overrides):
                response = self.post(**overrides)
                self.assertEqual(response.status_code, 302)
                self.assertIn("submitted=1", response["Location"])
        self.assertEqual(ContactEnquiry.objects.count(), 0)

    def test_rate_limit_per_ip(self):
        for _ in range(7):
            self.post()
        self.assertEqual(ContactEnquiry.objects.count(), 5)

    def test_bullion_rates_post_without_token_is_dropped(self):
        self.client.post(reverse("website:bullion_rates"), {"name": "x", "email": "x@example.com", "message": "hi"})
        self.assertEqual(ContactEnquiry.objects.count(), 0)


class DeleteSpamAdminActionTests(TestCase):
    def test_action_deletes_only_spam(self):
        admin_user = User.objects.create_superuser("boss", "boss@example.com", "pass12345")
        self.client.force_login(admin_user)
        real = ContactEnquiry.objects.create(name="Ramesh", email="r@example.com", message="Need 1 kg silver")
        deletion = ContactEnquiry.objects.create(
            name="App user", email="app-delete@local.invalid", subject="App account deletion request", message="No longer needed"
        )
        ContactEnquiry.objects.create(name="Bot", email="b@example.com", message="Cheap SEO https://spam.example")
        ContactEnquiry.objects.create(name="Иван", email="i@example.com", message="Привет")

        response = self.client.post(
            reverse("admin:website_contactenquiry_changelist"),
            {"action": "delete_spam", "_selected_action": [real.pk]},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(set(ContactEnquiry.objects.values_list("pk", flat=True)), {real.pk, deletion.pk})
