"""Small endpoints used by the Shree Rudra Admin Android app (a wrapper around Django admin)."""
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import DeviceToken


@require_POST
def register_admin_device(request):
    """Called from inside the signed-in admin page so the phone gets new order/booking alerts."""
    if not (request.user.is_authenticated and request.user.is_staff and request.user.is_active):
        return JsonResponse({"detail": "Admin login required."}, status=403)
    token = request.POST.get("token", "").strip()
    if not token or len(token) > 512:
        return JsonResponse({"detail": "A device token is required."}, status=400)
    if request.POST.get("remove"):
        # Logging out of the app: this phone should stop getting desk alerts.
        DeviceToken.objects.filter(token=token, app=DeviceToken.APP_ADMIN).delete()
        return JsonResponse({"message": "Admin device removed."})
    DeviceToken.objects.update_or_create(token=token, defaults={
        "user": request.user, "app": DeviceToken.APP_ADMIN, "platform": "android"})
    return JsonResponse({"message": "Admin device registered."})
