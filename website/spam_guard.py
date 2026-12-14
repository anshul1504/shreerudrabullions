"""Spam checks for the public website enquiry forms.

Bots post straight to the contact URL without loading the page, fill every
field, paste links, and often write in Cyrillic or other scripts the shop
never receives real enquiries in. Each check below catches one of those
habits; a blocked post is dropped silently so the bot sees a normal
"submitted" redirect and learns nothing.
"""

import re
import time

from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

HONEYPOT_FIELD = "company_website"
TOKEN_FIELD = "form_token"
TOKEN_SALT = "website.enquiry-form"
MIN_FILL_SECONDS = 3
MAX_TOKEN_AGE = 60 * 60 * 6
MAX_PER_IP_PER_HOUR = 5

_LINK_RE = re.compile(r"https?://|www\.|\[url|<a\s|\b[\w-]+\.(?:ru|xyz|top|click|link|shop|online|site|info|biz)\b", re.I)
# Scripts that real customers of a Jhabua jewellery shop do not write in.
_FOREIGN_SCRIPT_RE = re.compile(r"[Ѐ-ӿ一-鿿぀-ヿ가-힯฀-๿]")
_SPAM_WORDS_RE = re.compile(
    r"\b(seo|backlinks?|casino|crypto|bitcoin|viagra|cialis|loan offer|porn|escort|"
    r"rank your (?:site|website)|web ?design services|guest post)\b",
    re.I,
)


def form_token():
    """Signed timestamp rendered into the form; proves the page was loaded."""
    return signing.dumps(int(time.time()), salt=TOKEN_SALT)


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def text_looks_like_spam(*parts):
    """Content-only check, shared with the admin cleanup action."""
    text = " ".join(p or "" for p in parts)
    if _LINK_RE.search(text):
        return "link"
    if _FOREIGN_SCRIPT_RE.search(text):
        return "foreign script"
    if _SPAM_WORDS_RE.search(text):
        return "spam words"
    return None


def spam_reason(request):
    """Return why this POST looks like spam, or None if it looks genuine."""
    data = request.POST
    if data.get(HONEYPOT_FIELD):
        return "honeypot"

    try:
        issued = signing.loads(data.get(TOKEN_FIELD, ""), salt=TOKEN_SALT, max_age=MAX_TOKEN_AGE)
    except signing.BadSignature:
        return "missing or expired form token"
    if time.time() - int(issued) < MIN_FILL_SECONDS:
        return "submitted too fast"

    name = (data.get("name") or "").strip()
    message = (data.get("message") or "").strip()
    if not name or not message or len(name) > 100:
        return "missing fields"
    try:
        validate_email((data.get("email") or "").strip())
    except ValidationError:
        return "invalid email"

    reason = text_looks_like_spam(name, data.get("subject"), message)
    if reason:
        return reason

    key = f"enquiry-rate:{_client_ip(request)}"
    count = cache.get(key, 0)
    if count >= MAX_PER_IP_PER_HOUR:
        return "rate limited"
    cache.set(key, count + 1, 60 * 60)
    return None
