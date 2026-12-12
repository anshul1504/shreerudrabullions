"""Mandatory Android update gate for the customer API.

Android 1.1.6+ sends X-App-Version-Code. Older Android builds send nothing but use
OkHttp's default "okhttp/..." user agent, so they count as version 0. iOS and the
website are never gated here.
"""
from django.core.cache import cache
from django.http import JsonResponse

API_PREFIX = "/api/v1/"
CACHE_KEY = "app_update_settings_v1"
UPGRADE_REQUIRED = 426


def android_version_code(request):
    header = request.headers.get("X-App-Version-Code", "").strip()
    if header:
        return int(header) if header.isdigit() else 0
    if request.headers.get("User-Agent", "").lower().startswith("okhttp/"):
        return 0
    return None


def update_settings():
    data = cache.get(CACHE_KEY)
    if data is None:
        from .models import AppUpdateSettings
        row = AppUpdateSettings.objects.filter(pk=1).first()
        data = {
            "min": row.min_android_version_code if row else 0,
            "message": row.message if row else "",
            "url": row.play_store_url if row else "",
        }
        cache.set(CACHE_KEY, data, 30)
    return data


def clear_cache():
    cache.delete(CACHE_KEY)


class AppVersionGateMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(API_PREFIX):
            version = android_version_code(request)
            if version is not None:
                settings = update_settings()
                if settings["min"] and version < settings["min"]:
                    return JsonResponse(
                        {
                            "detail": settings["message"],
                            "update_required": True,
                            "min_version_code": settings["min"],
                            "store_url": settings["url"],
                        },
                        status=UPGRADE_REQUIRED,
                    )
        return self.get_response(request)
