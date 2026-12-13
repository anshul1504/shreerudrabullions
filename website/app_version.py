"""Mandatory app update gate for the customer API.

Android 1.1.6+ and iOS builds that know about the gate send X-App-Platform and
X-App-Version-Code. Older Android builds use OkHttp's default "okhttp/..." user agent and
count as version 0; older iOS builds are recognised by URLSession's
"ShreeRudraBullion/<build> CFNetwork/..." user agent. The website is never gated.
"""
import re

from django.core.cache import cache
from django.http import JsonResponse

API_PREFIX = "/api/v1/"
CACHE_KEY = "app_update_settings_v2"
UPGRADE_REQUIRED = 426
IOS_AGENT = re.compile(r"^ShreeRudra[A-Za-z]*/(\d+) CFNetwork/")


def client_version(request):
    """Return (platform, version code) for the mobile apps, or None for anything else."""
    platform = request.headers.get("X-App-Platform", "").strip().lower()
    header = request.headers.get("X-App-Version-Code", "").strip()
    agent = request.headers.get("User-Agent", "")
    if header:
        if platform not in ("android", "ios"):
            platform = "ios" if "CFNetwork" in agent else "android"
        return platform, int(header) if header.isdigit() else 0
    if agent.lower().startswith("okhttp/"):
        return "android", 0
    match = IOS_AGENT.match(agent)
    if match:
        return "ios", int(match.group(1))
    return None


def android_version_code(request):
    found = client_version(request)
    return found[1] if found and found[0] == "android" else None


def update_settings():
    data = cache.get(CACHE_KEY)
    if data is None:
        from .models import AppUpdateSettings
        row = AppUpdateSettings.objects.filter(pk=1).first()
        data = {
            "android": row.min_android_version_code if row else 0,
            "ios": row.min_ios_build if row else 0,
            "message": row.message if row else "",
            "android_url": row.play_store_url if row else "",
            "ios_url": row.app_store_url if row else "",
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
            found = client_version(request)
            if found:
                platform, version = found
                settings = update_settings()
                minimum = settings[platform]
                if minimum and version < minimum:
                    return JsonResponse(
                        {
                            "detail": settings["message"],
                            "update_required": True,
                            "platform": platform,
                            "min_version_code": minimum,
                            "store_url": settings[f"{platform}_url"],
                        },
                        status=UPGRADE_REQUIRED,
                    )
        return self.get_response(request)
