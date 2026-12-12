from datetime import timedelta
import json
import logging
import os

import firebase_admin
from firebase_admin import credentials, messaging


_firebase_app = None
logger = logging.getLogger(__name__)


def _get_firebase_app():
    global _firebase_app
    if _firebase_app:
        return _firebase_app

    credentials_json = os.getenv("FIREBASE_CREDENTIALS_JSON", "").strip()
    credentials_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "").strip()

    if credentials_json:
        certificate = credentials.Certificate(json.loads(credentials_json))
    elif credentials_path:
        certificate = credentials.Certificate(credentials_path)
    else:
        return None

    _firebase_app = firebase_admin.initialize_app(certificate, options={"httpTimeout": 15})
    return _firebase_app


def send_account_approved_notification(fcm_token):
    if not fcm_token:
        return False
    try:
        app = _get_firebase_app()
        if not app:
            logger.warning("Firebase credentials are not configured; account approval push was skipped.")
            return False

        message = messaging.Message(
            token=fcm_token,
            notification=messaging.Notification(
                title="Account approved",
                body="Your request has been approved. Please login.",
            ),
            data={
                "type": "account_approved",
            },
            # Play the default sound on iOS; Android ignores this block.
            apns=messaging.APNSConfig(payload=messaging.APNSPayload(aps=messaging.Aps(sound="default"))),
        )
        messaging.send(message, app=app)
        return True
    except Exception:
        logger.exception("Failed to send account approval push notification.")
        return False


def send_push_notification(fcm_token, title, body, data=None, channel="customer_updates"):
    """Send a simple push to one device. Returns False when push is unavailable."""
    if not fcm_token:
        return False
    try:
        app = _get_firebase_app()
        if not app:
            logger.warning("Firebase credentials are not configured; push was skipped.")
            return False
        message = messaging.Message(
            token=fcm_token,
            notification=messaging.Notification(title=title, body=body),
            android=messaging.AndroidConfig(priority="high", notification=messaging.AndroidNotification(channel_id=channel, sound="default")),
            data={key: str(value) for key, value in (data or {}).items()},
            apns=messaging.APNSConfig(payload=messaging.APNSPayload(aps=messaging.Aps(sound="default"))),
        )
        messaging.send(message, app=app)
        return True
    except (messaging.UnregisteredError, messaging.SenderIdMismatchError):
        # The app was uninstalled or the token rotated: stop sending to it.
        from .models import DeviceToken
        DeviceToken.objects.filter(token=fcm_token).delete()
        return False
    except Exception:
        logger.exception("Failed to send push notification.")
        return False


def customer_tokens(user):
    """Every device a customer is signed in on, plus the token saved at signup."""
    from .models import AppSignupRequest, DeviceToken
    tokens = list(DeviceToken.objects.filter(user=user, app=DeviceToken.APP_CUSTOMER).values_list("token", flat=True))
    signup_token = AppSignupRequest.objects.filter(mobile=user.get_username()).values_list("fcm_token", flat=True).first()
    if signup_token and signup_token not in tokens:
        tokens.append(signup_token)
    return tokens


def notify_user(user, title, body, data=None):
    """Push to all of a customer's devices. Returns how many were delivered."""
    return sum(bool(send_push_notification(token, title, body, data)) for token in customer_tokens(user))


def notify_admins(title, body, data=None):
    """Push to every admin app signed in with an active staff account."""
    from .models import DeviceToken
    tokens = DeviceToken.objects.filter(app=DeviceToken.APP_ADMIN, user__is_staff=True, user__is_active=True).values_list("token", flat=True)
    return sum(bool(send_push_notification(token, title, body, data, channel="admin_alerts")) for token in list(tokens))


RATE_ALERT_TOPIC = "bullion_rate_alerts"


def send_rate_alert_notification(title, body, data):
    """Broadcast public prices to devices that subscribed to rate alerts."""
    try:
        app = _get_firebase_app()
        if app is None:
            logger.warning("Firebase credentials are missing; rate alert stays queued.")
            return False
        event_id = str(data["event_id"])
        message = messaging.Message(
            topic=RATE_ALERT_TOPIC,
            notification=messaging.Notification(title=title, body=body),
            data={key: str(value) for key, value in data.items()},
            android=messaging.AndroidConfig(
                priority="high", ttl=timedelta(seconds=300),
                notification=messaging.AndroidNotification(
                    channel_id="rate_alerts", sound="default", tag=f"rate_alert_{event_id}", icon="app_icon",
                ),
            ),
            apns=messaging.APNSConfig(payload=messaging.APNSPayload(aps=messaging.Aps(sound="default"))),
        )
        messaging.send(message, app=app)
        return True
    except Exception:
        logger.exception("Rate alert delivery failed; worker will retry.")
        return False
