"""Narrow anonymous password recovery; never return or log reset credentials."""

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.contrib.auth.password_validation import password_changed, validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage, mailers
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend
from django.core.validators import URLValidator
from django.db import close_old_connections, connections, transaction
from django.utils.crypto import salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import base36_to_int, urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User


REQUEST_LIMITS = (("ip", 20, 3600), ("email", 3, 3600))
CONFIRM_LIMITS = (("ip", 40, 900), ("identity", 10, 900))
MAX_RESET_TOKEN_AGE = 3600
DELIVERY_CAPACITY = 16
logger = logging.getLogger(__name__)
SAFE_MAIL_BACKENDS = {
    "django.core.mail.backends.smtp.EmailBackend",
    "django.core.mail.backends.locmem.EmailBackend",
}
MAIL_COPY = {
    "ru": (
        "AI Courses — восстановление пароля",
        "Аккаунт: {username}\n\nДля смены пароля откройте ссылку ниже. Срок её действия ограничен, "
        "после смены пароля она перестанет работать.\n\n{link}\n\n"
        "Если вы не запрашивали смену пароля, проигнорируйте это письмо.",
    ),
    "kk": (
        "AI Courses — құпиясөзді қалпына келтіру",
        "Тіркелгі: {username}\n\nҚұпиясөзді өзгерту үшін төмендегі сілтемені ашыңыз. Оның жарамдылық "
        "мерзімі шектеулі және құпиясөз өзгергеннен кейін жарамсыз болады.\n\n{link}\n\n"
        "Құпиясөзді өзгертуді сұрамаған болсаңыз, бұл хатты елемеңіз.",
    ),
    "en": (
        "AI Courses — reset your password",
        "Account: {username}\n\nOpen the link below to change your password. The link expires and can "
        "no longer be used after your password is changed.\n\n{link}\n\n"
        "If you did not request a password reset, ignore this email.",
    ),
}


class RecoveryTokenGenerator(PasswordResetTokenGenerator):
    def check_token(self, user, token):
        if not super().check_token(user, token):
            return False
        timestamp = base36_to_int(token.split("-", 1)[0])
        age = self._num_seconds(self._now()) - timestamp
        return age <= min(settings.PASSWORD_RESET_TIMEOUT, MAX_RESET_TOKEN_AGE)


token_generator = RecoveryTokenGenerator()


def trusted_frontend_origin():
    """Only explicit operator configuration is trusted, never request headers."""
    origin = getattr(
        settings, "PASSWORD_RESET_FRONTEND_ORIGIN",
        os.environ.get("AI_COURSES_FRONTEND_ORIGIN", ""),
    )
    if not isinstance(origin, str) or not origin or origin != origin.strip():
        return None
    if any(character in origin for character in ("\\", "\r", "\n", "\t")):
        return None
    try:
        parts = urlsplit(origin)
        URLValidator(schemes=["http", "https"])(origin)
        # Accessing .port also rejects malformed/out-of-range ports.
        parts.port
    except (ValueError, ValidationError):
        return None
    if (
        parts.username is not None or parts.password is not None
        or parts.query or parts.fragment or parts.path not in ("", "/")
    ):
        return None
    if parts.scheme != "https" and not (
        settings.DEBUG and parts.scheme == "http"
        and parts.hostname in {"localhost", "127.0.0.1"}
    ):
        return None
    return origin.rstrip("/")


def _allow_rate(action, scope, identity, limit, seconds):
    # Cache keys contain neither addresses nor reset tokens. Use REMOTE_ADDR,
    # never an arbitrary client-supplied X-Forwarded-For header.
    digest = salted_hmac("users.password-reset." + scope, identity).hexdigest()
    key = f"password-reset:{action}:{scope}:{digest}"
    try:
        if cache.add(key, 1, timeout=seconds):
            return True
        return cache.incr(key) <= limit
    except Exception:
        # A cache outage must not turn recovery into an unthrottled mail relay.
        return False


def _within_limits(request, action, limits, identity):
    values = {"ip": request.META.get("REMOTE_ADDR", ""), **identity}
    results = [
        _allow_rate(action, scope, str(values[scope]), count, seconds)
        for scope, count, seconds in limits
    ]
    return all(results)


def _safe_mailer_configured():
    if hasattr(settings, "MAILERS"):
        backend = settings.MAILERS.get("default", {}).get(
            "BACKEND", "django.core.mail.backends.smtp.EmailBackend",
        )
    else:
        backend = settings.EMAIL_BACKEND
    # Logging/file/custom backends can persist bearer credentials; fail closed.
    return backend in SAFE_MAIL_BACKENDS


@sensitive_variables()
def _deliver_reset_email(email, language, origin):
    # Match Django's recovery semantics for non-unique email addresses: never
    # pick an arbitrary account or let a second registration disable recovery.
    users = User.objects.filter(email__iexact=email, is_active=True)
    for user in users.iterator(chunk_size=100):
        if not user.has_usable_password():
            continue
        fragment = urlencode({
            "uid": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": token_generator.make_token(user),
        })
        link = f"{origin}/reset-password#{fragment}"
        subject, body = MAIL_COPY[language]
        connection = mailers.default
        if isinstance(connection, SMTPEmailBackend):
            # Bound each SMTP operation even when configuration omits a
            # timeout. Existing shorter timeouts continue to apply.
            connection.timeout = min(connection.timeout or 15, 15)
        connection.send_messages([EmailMessage(
            subject, body.format(link=link, username=user.get_username()),
            settings.DEFAULT_FROM_EMAIL, [user.email],
        )])


@sensitive_variables()
def _run_reset_delivery(email, language, origin):
    try:
        close_old_connections()
        _deliver_reset_email(email, language, origin)
    except Exception:
        # Never interpolate recipients, tokens or provider exception bodies.
        logger.warning("Password recovery delivery task failed.")
    finally:
        connections.close_all()


class _ResetDeliveryDispatcher:
    """Best-effort process-local queue; at most two workers and 16 total jobs."""

    def __init__(self, *, executor=None, capacity=DELIVERY_CAPACITY):
        self._slots = BoundedSemaphore(capacity)
        self._executor = executor if executor is not None else ThreadPoolExecutor(
            max_workers=2, thread_name_prefix="password-recovery",
        )

    def enqueue(self, email, language, origin):
        if not self._slots.acquire(blocking=False):
            return False
        try:
            future = self._executor.submit(_run_reset_delivery, email, language, origin)
        except Exception:
            self._slots.release()
            return False
        future.add_done_callback(lambda completed: self._slots.release())
        return True


_delivery_dispatcher = _ResetDeliveryDispatcher()


def _enqueue_reset_email(email, language, origin):
    return _delivery_dispatcher.enqueue(email, language, origin)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    language = serializers.ChoiceField(choices=("ru", "kk", "en"), default="ru")


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=200, trim_whitespace=False)
    token = serializers.CharField(max_length=200, trim_whitespace=False, write_only=True)
    new_password = serializers.CharField(
        max_length=4096, trim_whitespace=False, write_only=True,
    )
    new_password_confirm = serializers.CharField(
        max_length=4096, trim_whitespace=False, write_only=True,
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({
                "new_password_confirm": ["password_reset_password_mismatch"],
            })
        return attrs


class PasswordResetBaseView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = []

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        response["Referrer-Policy"] = "no-referrer"
        return response


@method_decorator(sensitive_post_parameters("email"), name="dispatch")
class PasswordResetRequestView(PasswordResetBaseView):
    @sensitive_variables()
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        allowed = _within_limits(
            request, "request", REQUEST_LIMITS, {"email": email.casefold()},
        )
        origin = trusted_frontend_origin()
        if allowed and origin and _safe_mailer_configured():
            # Exactly the same bounded work is queued for known and unknown
            # addresses. No user lookup or SMTP round trip delays this response.
            _enqueue_reset_email(email.casefold(), serializer.validated_data["language"], origin)
        return Response({"detail": "password_reset_requested"})


@method_decorator(
    sensitive_post_parameters("token", "new_password", "new_password_confirm"),
    name="dispatch",
)
class PasswordResetConfirmView(PasswordResetBaseView):
    @sensitive_variables()
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            user_id = urlsafe_base64_decode(data["uid"]).decode()
            user = User.objects.get(pk=user_id, is_active=True)
        except (ValueError, TypeError, OverflowError, UnicodeDecodeError, User.DoesNotExist):
            user = None
        identity = user.email.casefold() if user and user.email else data["uid"]
        if not _within_limits(
            request, "confirm", CONFIRM_LIMITS, {"identity": identity},
        ):
            return Response({"detail": "password_reset_rate_limited"}, status=429)
        if not user or not user.has_usable_password() or not token_generator.check_token(
            user, data["token"],
        ):
            return Response({"detail": "password_reset_invalid"}, status=400)
        try:
            validate_password(data["new_password"], user=user)
        except ValidationError as error:
            return Response({"new_password": error.messages}, status=400)
        old_password = user.password
        user.set_password(data["new_password"])
        with transaction.atomic():
            # Optimistic compare-and-set also prevents concurrent reuse on
            # SQLite, where SELECT FOR UPDATE doesn't provide row locking.
            updated = User.objects.filter(
                pk=user.pk, password=old_password, is_active=True,
                email=user.email, last_login=user.last_login,
            ).update(password=user.password)
            if updated:
                password_changed(data["new_password"], user=user)
        if not updated:
            return Response({"detail": "password_reset_invalid"}, status=400)
        return Response({"detail": "password_reset_complete"})
