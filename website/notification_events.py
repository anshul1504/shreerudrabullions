"""Notifications for customer events not covered by existing admin status actions."""
from decimal import Decimal
from functools import partial
from django.db import transaction
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import AppSignupRequest, AppProfileUpdateRequest, ContactEnquiry, Order, RateBooking
from .booking_api import format_grams
from .push_notifications import customer_tokens, notify_admins, send_push_notification


def notify_customer(user_id, title, body, data):
    from django.contrib.auth import get_user_model
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None:
        return
    for token in customer_tokens(user):
        send_push_notification(token, title, body, data)


def after_commit(instance, title, body, event_type, **data):
    transaction.on_commit(partial(notify_customer, instance.user_id, title, body,
                                  {'type': event_type, **data}), robust=True)


@receiver(pre_save, sender=Order)
@receiver(pre_save, sender=RateBooking)
@receiver(pre_save, sender=AppSignupRequest)
@receiver(pre_save, sender=AppProfileUpdateRequest)
def remember_previous(sender, instance, raw=False, **kwargs):
    if raw:
        return
    fields = ['status']
    if sender is Order:
        fields += ['payment_status', 'tracking_info', 'admin_note']
    instance._notification_previous = sender.objects.filter(pk=instance.pk).values(*fields).first() if instance.pk else None


@receiver(post_save, sender=RateBooking)
def booking_event(sender, instance, created, raw=False, **kwargs):
    if raw:
        return
    old = getattr(instance, '_notification_previous', None)
    if created:
        after_commit(instance, 'Booking received', f'Your {instance.rate_label} booking has been received. Desk confirmation is pending.', 'booking_status', booking_id=instance.pk)
    elif old and old['status'] != instance.status and instance.status == RateBooking.STATUS_CANCELLED:
        after_commit(instance, 'Booking cancelled', f'Your {instance.rate_label} booking has been cancelled.', 'booking_status', booking_id=instance.pk)


@receiver(post_save, sender=Order)
def order_event(sender, instance, created, raw=False, **kwargs):
    old = getattr(instance, '_notification_previous', None)
    if raw or created or not old:
        return
    if old['payment_status'] != instance.payment_status:
        after_commit(instance, f'Payment {instance.get_payment_status_display()}',
                     f'Payment for order {instance.number}: {instance.get_payment_status_display()}.', 'payment_status', order_id=instance.pk)
    if old['status'] == instance.status and (old['tracking_info'] != instance.tracking_info or old['admin_note'] != instance.admin_note):
        details = ' '.join(filter(None, [instance.tracking_info, instance.admin_note]))
        if details:
            after_commit(instance, 'Order update', f'Order {instance.number}: {details}', 'order_status', order_id=instance.pk)


@receiver(post_save, sender=AppSignupRequest)
def signup_event(sender, instance, created, raw=False, **kwargs):
    old = getattr(instance, '_notification_previous', None)
    if not raw and old and old['status'] != instance.status and instance.status == AppSignupRequest.STATUS_REJECTED and instance.fcm_token:
        transaction.on_commit(partial(send_push_notification, instance.fcm_token, 'Account update',
            'Your account request could not be approved. Please contact the desk.', {'type': 'account_status'}), robust=True)


@receiver(post_save, sender=AppProfileUpdateRequest)
def profile_event(sender, instance, created, raw=False, **kwargs):
    old = getattr(instance, '_notification_previous', None)
    if not raw and old and old['status'] != instance.status and instance.status in ('approved', 'rejected'):
        after_commit(instance, 'Profile update',
                     f'Your profile update request was {instance.get_status_display().lower()}.', 'profile_status')


# ---- Admin app alerts: new work for the desk -------------------------------------------

def _admin_alert(title, body, **data):
    transaction.on_commit(partial(notify_admins, title, body, {"type": "admin_alert", **data}), robust=True)


@receiver(post_save, sender=RateBooking, dispatch_uid="admin_new_booking")
def admin_new_booking(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        side = "Buy" if instance.side == RateBooking.SIDE_BUY else "Sell"
        name = instance.user.get_full_name() or instance.user.get_username()
        _admin_alert("New rate booking", f"{name}: {side} {format_grams(Decimal(str(instance.quantity_grams)))} g {instance.rate_label} @ ₹{instance.rate:,.0f}",
                     path=f"/admin/website/ratebooking/{instance.pk}/change/")


@receiver(post_save, sender=Order, dispatch_uid="admin_new_order")
def admin_new_order(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        _admin_alert("New order", f"{instance.number} · {instance.name} · ₹{instance.total:,.0f} ({instance.get_payment_method_display()})",
                     path=f"/admin/website/order/{instance.pk}/change/")


@receiver(post_save, sender=AppSignupRequest, dispatch_uid="admin_new_signup")
def admin_new_signup(sender, instance, created, raw=False, **kwargs):
    if created and not raw and instance.status == AppSignupRequest.STATUS_PENDING:
        _admin_alert("New account request", f"{instance.name} ({instance.mobile}) is waiting for approval.",
                     path=f"/admin/website/appsignuprequest/{instance.pk}/change/")


@receiver(post_save, sender=ContactEnquiry, dispatch_uid="admin_new_enquiry")
def admin_new_enquiry(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        _admin_alert("New enquiry", f"{instance.name}: {(instance.subject or instance.message)[:90]}",
                     path=f"/admin/website/contactenquiry/{instance.pk}/change/")
