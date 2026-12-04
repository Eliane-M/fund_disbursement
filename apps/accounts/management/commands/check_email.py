import traceback

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.emails import EmailDeliveryError, send_otp_email
from accounts.models import OTPPurpose, User


class Command(BaseCommand):
    help = (
        "Send the real verification email to an address using the current email "
        "settings, and print the underlying error if it fails."
    )

    def add_arguments(self, parser):
        parser.add_argument("to", help="Address to send the test verification email to")

    def handle(self, *args, **options):
        to = options["to"]
        options_ = settings.MAILERS["default"].get("OPTIONS", {})

        self.stdout.write("Email configuration in use:")
        self.stdout.write(f"  backend : {settings.MAILERS['default']['BACKEND']}")
        self.stdout.write(f"  host    : {options_.get('host')}")
        self.stdout.write(f"  port    : {options_.get('port')}")
        self.stdout.write(f"  tls/ssl : {options_.get('use_tls')} / {options_.get('use_ssl')}")
        self.stdout.write(f"  username: {options_.get('username') or '(empty)'}")
        self.stdout.write(f"  password: {'set' if options_.get('password') else '(EMPTY)'}")
        self.stdout.write(f"  from    : {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"  timeout : {options_.get('timeout')}s")
        self.stdout.write("")

        user = User(email=to, first_name="Test", last_name="User")
        try:
            send_otp_email(user, OTPPurpose.EMAIL_VERIFICATION, "123456")
        except EmailDeliveryError as exc:
            cause = exc.__cause__ or exc
            self.stderr.write(self.style.ERROR("FAILED. Underlying error:"))
            self.stderr.write("".join(traceback.format_exception(cause)))
            raise CommandError("Email could not be sent.") from None

        self.stdout.write(self.style.SUCCESS(f"Sent. Check the inbox (and spam) of {to}."))
