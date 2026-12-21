"""Password recovery regressions; synthetic accounts, isolated DB and locmem mail."""

from contextlib import redirect_stderr, redirect_stdout
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timedelta
from io import StringIO
from threading import Event
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth.hashers import make_password
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APITestCase

from .models import User
from .password_reset import (
    _deliver_reset_email, _ResetDeliveryDispatcher, _run_reset_delivery,
    token_generator, trusted_frontend_origin,
)


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    PASSWORD_RESET_FRONTEND_ORIGIN="https://learn.example.test",
    PASSWORD_RESET_TIMEOUT=3600,
    DEFAULT_FROM_EMAIL="no-reply@example.test",
    MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}},
    CACHES={"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "password-reset-tests",
    }},
    ALLOWED_HOSTS=["testserver", "attacker.example.test"],
)
class PasswordResetTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="reset-student", email="reset-student@example.test",
            password="Original-Valid-Passphrase!42",
        )

    def setUp(self):
        cache.clear()
        if hasattr(mail, "outbox"):
            mail.outbox.clear()
        self.request_url = reverse("password-reset")
        self.confirm_url = reverse("password-reset-confirm")
        self.user.refresh_from_db()
        # Normal API tests flush captured delivery synchronously on the test
        # connection. Never leave ORM worker jobs running past TestCase teardown.
        enqueue = patch("users.password_reset._enqueue_reset_email", side_effect=_deliver_reset_email)
        self.enqueue = enqueue.start()
        self.addCleanup(enqueue.stop)

    def request_reset(self, **kwargs):
        return self.client.post(self.request_url, {
            "email": self.user.email, "language": "en", **kwargs,
        }, format="json")

    def reset_data(self, **kwargs):
        return {
            "uid": urlsafe_base64_encode(force_bytes(self.user.pk)),
            "token": default_token_generator.make_token(self.user),
            "new_password": "Replacement-Valid-Passphrase!73",
            "new_password_confirm": "Replacement-Valid-Passphrase!73",
            **kwargs,
        }

    def confirm(self, data=None, **kwargs):
        return self.client.post(
            self.confirm_url, data or self.reset_data(), format="json", **kwargs,
        )

    def test_known_account_receives_fragment_link_without_public_credentials(self):
        response = self.request_reset()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"detail": "password_reset_requested"})
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, [self.user.email])
        link = next(line for line in message.body.splitlines() if line.startswith("https://"))
        parts = urlsplit(link)
        self.assertEqual((parts.scheme, parts.netloc, parts.path), (
            "https", "learn.example.test", "/reset-password",
        ))
        self.assertEqual(parts.query, "")
        fragment = parse_qs(parts.fragment)
        self.assertEqual(fragment["uid"], [urlsafe_base64_encode(force_bytes(self.user.pk))])
        self.assertTrue(default_token_generator.check_token(self.user, fragment["token"][0]))
        self.assertNotIn(fragment["token"][0], response.content.decode())
        self.assertNotIn(self.user.email, response.content.decode())

    def test_known_and_unknown_accounts_have_identical_public_response(self):
        known = self.request_reset()
        unknown = self.request_reset(email="absent@example.test")
        self.assertEqual((known.status_code, known.data), (unknown.status_code, unknown.data))
        self.assertEqual(len(mail.outbox), 1)

    def test_invalid_email_and_language_have_field_errors(self):
        for overrides, field in (({"email": "invalid"}, "email"), ({"language": "de"}, "language")):
            with self.subTest(field=field):
                response = self.request_reset(**overrides)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)
        self.assertFalse(getattr(mail, "outbox", []))

    def test_inactive_and_unusable_accounts_do_not_receive_mail(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertEqual(self.request_reset().status_code, 200)
        self.user.is_active = True
        self.user.set_unusable_password()
        self.user.save(update_fields=["is_active", "password"])
        self.assertEqual(self.request_reset().status_code, 200)
        self.assertFalse(getattr(mail, "outbox", []))

    def test_duplicate_email_gets_separate_uid_specific_links_for_eligible_accounts(self):
        other = User.objects.create_user(
            username="reset-duplicate", email=self.user.email.upper(), password="Unrelated!42",
        )
        response = self.request_reset()
        self.assertEqual(response.data, {"detail": "password_reset_requested"})
        self.assertEqual(len(mail.outbox), 2)
        matched = set()
        for message in mail.outbox:
            link = next(line for line in message.body.splitlines() if line.startswith("https://"))
            fragment = parse_qs(urlsplit(link).fragment)
            for user in (self.user, other):
                if fragment["uid"] == [urlsafe_base64_encode(force_bytes(user.pk))]:
                    self.assertIn(user.username, message.body)
                    self.assertTrue(default_token_generator.check_token(user, fragment["token"][0]))
                    matched.add(user.pk)
        self.assertEqual(matched, {self.user.pk, other.pk})

    def test_email_match_is_case_insensitive(self):
        self.assertEqual(self.request_reset(email=self.user.email.upper()).status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

    def test_mail_is_localized_for_all_three_languages(self):
        for language, subject in (
            ("ru", "восстановление пароля"),
            ("kk", "құпиясөзді қалпына келтіру"),
            ("en", "reset your password"),
        ):
            with self.subTest(language=language):
                self.assertEqual(self.request_reset(language=language).status_code, 200)
                self.assertIn(subject, mail.outbox[-1].subject)

    def test_untrusted_request_headers_never_define_reset_origin(self):
        response = self.client.post(self.request_url, {"email": self.user.email}, format="json", **{
            "HTTP_HOST": "attacker.example.test", "HTTP_ORIGIN": "https://attacker.example.test",
            "HTTP_X_FORWARDED_HOST": "attacker.example.test",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("https://learn.example.test/reset-password#", mail.outbox[0].body)
        self.assertNotIn("attacker.example.test", mail.outbox[0].body)

    def test_missing_or_unsafe_origin_fails_closed_with_generic_response(self):
        for origin in (
            "", "http://learn.example.test", "https://user:pass@learn.example.test",
            "https://learn.example.test/other", "https://learn.example.test?redirect=evil",
            "https://learn.example.test#fragment", "https://learn.example.test\\@evil.test",
            "https://learn.example.test\n", "https://learn.example.test:99999",
        ):
            with self.subTest(origin=origin), override_settings(PASSWORD_RESET_FRONTEND_ORIGIN=origin):
                cache.clear()
                response = self.request_reset()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data, {"detail": "password_reset_requested"})
                self.assertFalse(getattr(mail, "outbox", []))

    def test_http_origin_only_allows_exact_loopback_host_in_debug(self):
        for host in ("localhost", "127.0.0.1"):
            with self.subTest(host=host), override_settings(
                DEBUG=True, PASSWORD_RESET_FRONTEND_ORIGIN=f"http://{host}:5380",
            ):
                self.assertEqual(trusted_frontend_origin(), f"http://{host}:5380")
            with override_settings(DEBUG=False, PASSWORD_RESET_FRONTEND_ORIGIN=f"http://{host}:5380"):
                self.assertIsNone(trusted_frontend_origin())
        with override_settings(DEBUG=True, PASSWORD_RESET_FRONTEND_ORIGIN="http://localhost.evil.test"):
            self.assertIsNone(trusted_frontend_origin())

    def test_explicit_env_origin_is_used_only_without_setting(self):
        with override_settings():
            from django.conf import settings
            del settings.PASSWORD_RESET_FRONTEND_ORIGIN
            with patch.dict("os.environ", {"AI_COURSES_FRONTEND_ORIGIN": "https://env.example.test"}):
                self.assertEqual(trusted_frontend_origin(), "https://env.example.test")

    def test_console_file_dummy_and_custom_backends_are_never_invoked(self):
        for backend in (
            "django.core.mail.backends.console.EmailBackend",
            "django.core.mail.backends.filebased.EmailBackend",
            "django.core.mail.backends.dummy.EmailBackend",
            "example.unreviewed.EmailBackend",
        ):
            with self.subTest(backend=backend), override_settings(MAILERS={"default": {"BACKEND": backend}}):
                cache.clear()
                self.enqueue.reset_mock()
                output = StringIO()
                with redirect_stdout(output), redirect_stderr(output):
                    response = self.request_reset()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(output.getvalue(), "")
                self.enqueue.assert_not_called()

    def test_mail_provider_error_is_generic_and_not_logged(self):
        output = StringIO()
        with (
            patch("users.password_reset._enqueue_reset_email", side_effect=_run_reset_delivery),
            patch("users.password_reset._deliver_reset_email", side_effect=RuntimeError("private-provider-secret")),
            patch("users.password_reset.close_old_connections"),
            patch("users.password_reset.connections.close_all"),
            self.assertLogs("users.password_reset", level="WARNING") as captured,
            redirect_stdout(output), redirect_stderr(output),
        ):
            response = self.request_reset()
        self.assertEqual(response.data, {"detail": "password_reset_requested"})
        self.assertNotIn("private-provider-secret", response.content.decode())
        self.assertEqual(captured.output, ["WARNING:users.password_reset:Password recovery delivery task failed."])
        self.assertEqual(output.getvalue(), "")

    def test_known_and_unknown_requests_enqueue_without_orm_queries(self):
        with patch("users.password_reset._enqueue_reset_email", return_value=True) as enqueue:
            with self.assertNumQueries(0):
                known = self.request_reset()
                unknown = self.request_reset(email="absent@example.test")
        self.assertEqual(known.data, unknown.data)
        self.assertEqual(enqueue.call_count, 2)
        self.assertEqual(enqueue.call_args_list[0].args, (
            self.user.email, "en", "https://learn.example.test",
        ))
        self.assertEqual(enqueue.call_args_list[1].args, (
            "absent@example.test", "en", "https://learn.example.test",
        ))

    def test_full_delivery_queue_has_same_generic_response(self):
        with patch("users.password_reset._enqueue_reset_email", return_value=False):
            self.assertEqual(self.request_reset().data, {"detail": "password_reset_requested"})
            self.assertEqual(self.request_reset(email="absent@example.test").data, {
                "detail": "password_reset_requested",
            })

    def test_request_email_rate_limit_is_generic_and_ignores_spoofed_forwarded_ip(self):
        for index in range(5):
            response = self.client.post(self.request_url, {
                "email": self.user.email,
            }, format="json", HTTP_X_FORWARDED_FOR=f"192.0.2.{index}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, {"detail": "password_reset_requested"})
        self.assertEqual(len(mail.outbox), 3)

    def test_request_ip_rate_limit_cannot_be_evaded_with_new_email(self):
        for index in range(20):
            self.request_reset(email=f"absent-{index}@example.test")
        self.assertEqual(self.request_reset().status_code, 200)
        self.assertFalse(getattr(mail, "outbox", []))

    def test_cache_keys_never_store_plaintext_email_ip_or_token(self):
        self.request_reset()
        payload = self.reset_data(token="invalid-token-value")
        self.confirm(payload)
        keys = " ".join(cache._cache)
        for private_value in (self.user.email, "127.0.0.1", payload["token"]):
            self.assertNotIn(private_value, keys)

    def test_cache_failure_fails_closed(self):
        with patch("users.password_reset.cache.add", side_effect=RuntimeError("private-cache-error")):
            self.assertEqual(self.request_reset().status_code, 200)
            self.assertEqual(self.confirm().status_code, 429)
        self.assertFalse(getattr(mail, "outbox", []))

    def test_valid_confirmation_changes_only_password_and_does_not_log_in(self):
        before = User.objects.values().get(pk=self.user.pk)
        response = self.confirm()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"detail": "password_reset_complete"})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Replacement-Valid-Passphrase!73"))
        self.assertFalse(self.user.check_password("Original-Valid-Passphrase!42"))
        after = User.objects.values().get(pk=self.user.pk)
        self.assertEqual({k: v for k, v in before.items() if k != "password"}, {
            k: v for k, v in after.items() if k != "password"
        })
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)
        self.assertNotIn("sessionid", response.cookies)
        self.assertEqual(self.client.get(reverse("me")).status_code, 401)

    def test_old_password_cannot_authenticate_after_confirmation(self):
        self.assertEqual(self.confirm().status_code, 200)
        old_login = self.client.post(reverse("token_obtain_pair"), {
            "username": self.user.username, "password": "Original-Valid-Passphrase!42",
        })
        new_login = self.client.post(reverse("token_obtain_pair"), {
            "username": self.user.username, "password": "Replacement-Valid-Passphrase!73",
        })
        self.assertEqual(old_login.status_code, 401)
        self.assertEqual(new_login.status_code, 200)

    def test_mismatched_passwords_preserve_existing_hash(self):
        old_hash = self.user.password
        response = self.confirm(self.reset_data(new_password_confirm="Different-Passphrase!14"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("new_password_confirm", response.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.password, old_hash)

    def test_existing_password_validators_remain_authoritative(self):
        old_hash = self.user.password
        for password in ("tiny", "1234567890", "password", self.user.username):
            with self.subTest(password_kind="invalid" ):
                response = self.confirm(self.reset_data(
                    new_password=password, new_password_confirm=password,
                ))
                self.assertEqual(response.status_code, 400)
                self.assertIn("new_password", response.data)
                self.user.refresh_from_db()
                self.assertEqual(self.user.password, old_hash)

    def test_invalid_uid_and_token_return_same_safe_error(self):
        for overrides in (
            {"uid": "bad/base64"}, {"uid": urlsafe_base64_encode(b"9999999999999999999999999")},
            {"token": "wrong"}, {"uid": urlsafe_base64_encode(b"not-an-integer")},
        ):
            with self.subTest(fields=list(overrides)):
                response = self.confirm(self.reset_data(**overrides))
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data, {"detail": "password_reset_invalid"})

    def test_expired_token_cannot_change_password(self):
        with patch.object(default_token_generator, "_now", return_value=datetime(2026, 1, 1)):
            payload = self.reset_data()
        with patch.object(default_token_generator, "_now", return_value=datetime(2026, 1, 1) + timedelta(seconds=3601)):
            response = self.confirm(payload)
        self.assertEqual(response.data, {"detail": "password_reset_invalid"})

    def test_reset_token_age_is_capped_at_one_hour_and_preserves_shorter_timeout(self):
        fixed_now = datetime(2026, 1, 1)
        for configured_timeout, age, expected_status in (
            (86400, 3601, 400), (86400, 3599, 200), (60, 61, 400),
        ):
            with self.subTest(timeout=configured_timeout, age=age), override_settings(
                PASSWORD_RESET_TIMEOUT=configured_timeout,
            ):
                cache.clear()
                self.user.refresh_from_db()
                with patch.object(token_generator, "_now", return_value=fixed_now):
                    payload = self.reset_data(token=token_generator.make_token(self.user))
                with patch.object(token_generator, "_now", return_value=fixed_now + timedelta(seconds=age)):
                    self.assertEqual(self.confirm(payload).status_code, expected_status)

    def test_successful_reset_invalidates_the_same_token(self):
        payload = self.reset_data()
        self.assertEqual(self.confirm(payload).status_code, 200)
        self.assertEqual(self.confirm(payload).data, {"detail": "password_reset_invalid"})

    def test_email_change_invalidates_previously_created_token(self):
        payload = self.reset_data()
        self.user.email = "replacement@example.test"
        self.user.save(update_fields=["email"])
        self.assertEqual(self.confirm(payload).data, {"detail": "password_reset_invalid"})

    def test_inactive_and_unusable_accounts_cannot_confirm(self):
        payload = self.reset_data()
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertEqual(self.confirm(payload).data, {"detail": "password_reset_invalid"})
        self.user.is_active = True
        self.user.set_unusable_password()
        self.user.save(update_fields=["is_active", "password"])
        payload["token"] = default_token_generator.make_token(self.user)
        self.assertEqual(self.confirm(payload).data, {"detail": "password_reset_invalid"})

    def test_concurrent_password_change_cannot_be_overwritten_by_stale_token(self):
        # Deterministically interleave a winning password write after token
        # validation and before this request's conditional write.
        original = User.set_password

        def concurrent_winner(instance, raw_password):
            original(instance, raw_password)
            User.objects.filter(pk=instance.pk).update(
                password=make_password("Concurrent-Winner-Passphrase!85"),
            )

        payload = self.reset_data()
        with patch.object(User, "set_password", concurrent_winner):
            response = self.confirm(payload)
        self.assertEqual(response.data, {"detail": "password_reset_invalid"})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Concurrent-Winner-Passphrase!85"))
        self.assertFalse(self.user.check_password(payload["new_password"]))

    def test_confirmation_identity_rate_limit_is_bounded(self):
        payload = self.reset_data(token="wrong")
        for _ in range(10):
            self.assertEqual(self.confirm(payload).status_code, 400)
        response = self.confirm(payload)
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.data, {"detail": "password_reset_rate_limited"})

    def test_concurrent_email_change_also_invalidates_confirmation(self):
        original = User.set_password

        def concurrent_email_update(instance, raw_password):
            original(instance, raw_password)
            User.objects.filter(pk=instance.pk).update(email="concurrent@example.test")

        old_hash = self.user.password
        payload = self.reset_data()
        with patch.object(User, "set_password", concurrent_email_update):
            response = self.confirm(payload)
        self.assertEqual(response.data, {"detail": "password_reset_invalid"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.password, old_hash)

    def test_confirmation_ip_rate_limit_handles_distinct_invalid_identities(self):
        for index in range(40):
            self.assertEqual(self.confirm(self.reset_data(
                uid=urlsafe_base64_encode(force_bytes(1000 + index)), token="wrong",
            )).status_code, 400)
        self.assertEqual(self.confirm().status_code, 429)

    def test_stale_jwt_does_not_block_public_recovery(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer expired-invalid-jwt")
        self.assertEqual(self.request_reset().status_code, 200)
        self.assertEqual(self.confirm().status_code, 200)

    def test_sensitive_responses_are_not_cached(self):
        for response in (self.request_reset(), self.confirm(self.reset_data(token="wrong"))):
            self.assertEqual(response["Cache-Control"], "private, no-store")
            self.assertEqual(response["Referrer-Policy"], "no-referrer")

    def test_confirmation_response_never_contains_reset_credentials_or_password(self):
        payload = self.reset_data()
        response = self.confirm(payload)
        body = response.content.decode()
        for key in ("token", "uid", "new_password", "new_password_confirm"):
            self.assertNotIn(payload[key], body)

    def test_unexpected_redirect_and_role_fields_are_not_applied(self):
        original_role = self.user.role
        response = self.confirm({**self.reset_data(), "role": "admin", "redirect": "https://evil.test"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Location", response)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, original_role)


class PasswordResetDispatcherTests(SimpleTestCase):
    def test_saturated_dispatcher_never_submits_unbounded_work_and_releases_slots(self):
        class CapturedExecutor:
            def __init__(self):
                self.futures = []

            def submit(self, *args):
                future = Future()
                self.futures.append(future)
                return future

        executor = CapturedExecutor()
        dispatcher = _ResetDeliveryDispatcher(executor=executor, capacity=2)
        self.assertTrue(dispatcher.enqueue("one@example.test", "en", "https://learn.example.test"))
        self.assertTrue(dispatcher.enqueue("two@example.test", "en", "https://learn.example.test"))
        self.assertFalse(dispatcher.enqueue("three@example.test", "en", "https://learn.example.test"))
        self.assertEqual(len(executor.futures), 2)
        executor.futures[0].set_result(None)
        self.assertTrue(dispatcher.enqueue("three@example.test", "en", "https://learn.example.test"))
        executor.futures[1].set_exception(RuntimeError("synthetic failure"))
        self.assertTrue(dispatcher.enqueue("four@example.test", "en", "https://learn.example.test"))

    def test_executor_rejection_releases_capacity(self):
        class RejectedExecutor:
            def submit(self, *args):
                raise RuntimeError("shutting down")

        dispatcher = _ResetDeliveryDispatcher(executor=RejectedExecutor(), capacity=1)
        self.assertFalse(dispatcher.enqueue("one@example.test", "en", "https://learn.example.test"))
        self.assertFalse(dispatcher.enqueue("two@example.test", "en", "https://learn.example.test"))
        self.assertTrue(dispatcher._slots.acquire(blocking=False))
        dispatcher._slots.release()

    def test_blocked_delivery_does_not_block_enqueue_response(self):
        started = Event()
        release = Event()

        def blocked_worker(*args):
            started.set()
            release.wait(timeout=5)

        # This real background worker performs no ORM/mail operations.
        with ThreadPoolExecutor(max_workers=1) as executor:
            dispatcher = _ResetDeliveryDispatcher(executor=executor, capacity=2)
            with patch("users.password_reset._run_reset_delivery", side_effect=blocked_worker):
                try:
                    self.assertTrue(dispatcher.enqueue("known@example.test", "en", "https://learn.example.test"))
                    self.assertTrue(started.wait(timeout=2))
                    self.assertFalse(release.is_set())
                    self.assertTrue(dispatcher.enqueue("absent@example.test", "en", "https://learn.example.test"))
                    self.assertFalse(release.is_set())
                finally:
                    release.set()

    def test_worker_always_closes_its_own_database_connections(self):
        with (
            patch("users.password_reset.close_old_connections") as close_old,
            patch("users.password_reset.connections.close_all") as close_all,
            patch("users.password_reset._deliver_reset_email", side_effect=RuntimeError("not public")),
            self.assertLogs("users.password_reset", level="WARNING") as captured,
        ):
            _run_reset_delivery("one@example.test", "en", "https://learn.example.test")
        close_old.assert_called_once_with()
        close_all.assert_called_once_with()
        self.assertNotIn("one@example.test", " ".join(captured.output))
        self.assertNotIn("not public", " ".join(captured.output))
