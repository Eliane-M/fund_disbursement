import functools
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from rest_framework import status
from rest_framework.exceptions import APIException

from accounts.models import OTPPurpose

logger = logging.getLogger(__name__)


class EmailDeliveryError(APIException):
    """Raised when an email could not be rendered or sent (SMTP down, bad
    credentials, blocked port, missing template...). Surfaces as a 503 with a
    readable message instead of a bare 500."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "email_delivery_failed"
    default_detail = (
        "We couldn't send the email right now. Please try again in a few minutes."
    )


def _email_delivery_guard(func):
    """Convert any failure while building/sending an email into EmailDeliveryError,
    logging the real cause for the server logs."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except EmailDeliveryError:
            raise
        except Exception as exc:
            logger.exception("Email delivery failed in %s: %s", func.__name__, exc)
            raise EmailDeliveryError() from exc

    return wrapper

OTP_EMAIL_CONFIG = {
    OTPPurpose.EMAIL_VERIFICATION: {
        "subject": "Verify your Fund Disbursement email",
        "template": "accounts/emails/email_verification",
    },
    OTPPurpose.FIRST_LOGIN: {
        "subject": "Your first-login security code",
        "template": "accounts/emails/first_login",
    },
    OTPPurpose.PASSWORD_RESET: {
        "subject": "Reset your Fund Disbursement password",
        "template": "accounts/emails/password_reset",
    },
}


@_email_delivery_guard
def send_otp_email(user, purpose, code):
    config = OTP_EMAIL_CONFIG[purpose]
    context = {
        "user": user,
        "code": code,
        "minutes": settings.OTP_TTL_MINUTES,
        "site_name": settings.SITE_NAME,
    }
    text_body = render_to_string(f"{config['template']}.txt", context)
    html_body = render_to_string(f"{config['template']}.html", context)

    message = EmailMultiAlternatives(
        subject=config["subject"],
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")
    return message.send(using="default")


@_email_delivery_guard
def send_password_reset_by_admin_email(user, actor, temp_password):
    context = {
        "user": user,
        "actor_name": actor.full_name if actor else "An admin",
        "temp_password": temp_password,
        "site_name": settings.SITE_NAME,
        "login_url": settings.FRONTEND_LOGIN_URL,
    }
    text_body = render_to_string("accounts/emails/password_reset_by_admin.txt", context)
    html_body = render_to_string("accounts/emails/password_reset_by_admin.html", context)

    message = EmailMultiAlternatives(
        subject=f"Your {settings.SITE_NAME} password was reset",
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")
    return message.send(using="default")


@_email_delivery_guard
def send_welcome_email(user, organization, inviter, temp_password):
    context = {
        "user": user,
        "organization_name": organization.name,
        "inviter_name": inviter.full_name if inviter else "An admin",
        "temp_password": temp_password,
        "site_name": settings.SITE_NAME,
        "login_url": settings.FRONTEND_LOGIN_URL,
    }
    text_body = render_to_string("accounts/emails/welcome.txt", context)
    html_body = render_to_string("accounts/emails/welcome.html", context)

    message = EmailMultiAlternatives(
        subject=f"You've been added to {organization.name}",
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")
    return message.send(using="default")
