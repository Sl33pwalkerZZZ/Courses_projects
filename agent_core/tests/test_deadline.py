"""Actual local slow HTTP and process/thread boundary tests, never provider traffic."""
from io import BytesIO
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import signal
import threading
import time
import unittest
from urllib.request import urlopen
from unittest.mock import Mock
from agent_core.providers.deadline import request_deadline
from agent_core.providers.base import ProviderError
from agent_core.providers.groq import GroqProvider
from agent_core.providers.pricing import verify_pricing
from agent_core.feasibility import ProofError


POSIX_TIMER = hasattr(signal,'setitimer')  # Windows uses the watchdog branch of request_deadline.


class SlowDripTests(unittest.TestCase):
    def test_deadline_interrupts_actual_slow_drip_and_restores_handler(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                self.send_response(200);self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b' ');self.wfile.flush();time.sleep(.03)
                except (BrokenPipeError,ConnectionResetError):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        original=signal.getsignal(signal.SIGALRM) if POSIX_TIMER else None
        try:
            def transport(request, timeout):
                return urlopen(f'http://127.0.0.1:{server.server_port}/',timeout=timeout)
            started=time.monotonic()
            with self.assertRaisesRegex(ProviderError,'provider_timeout'):
                GroqProvider(api_key='synthetic-key',timeout=.15,transport=transport).complete([],[])
            self.assertLess(time.monotonic()-started,1)
            if POSIX_TIMER:
                self.assertIs(signal.getsignal(signal.SIGALRM),original)
                self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.0,0.0))
        finally:
            server.shutdown();server.server_close();thread.join(2)

    def test_existing_timer_and_nonmain_thread_fail_before_transport(self):
        errors=[]
        def child():
            try:
                with request_deadline(.1):pass
            except ProviderError as e:errors.append(e.code)
        thread=threading.Thread(target=child);thread.start();thread.join(2)
        self.assertEqual(errors,['provider_deadline_unavailable'])
        if not POSIX_TIMER:
            return
        signal.setitimer(signal.ITIMER_REAL,5)
        try:
            with self.assertRaisesRegex(ProviderError,'provider_deadline_unavailable'):
                with request_deadline(.1):pass
        finally:signal.setitimer(signal.ITIMER_REAL,0)

    def test_pricing_verified_from_public_text_or_fails_closed(self):
        page=b'<h1>openai/gpt-oss-20b</h1><h3>Input</h3><p>$0.17</p><h3>Output</h3><p>$0.36</p><h3>CONTEXT WINDOW</h3><p>131,072</p>'
        transport=Mock(return_value=BytesIO(page))
        self.assertEqual(verify_pricing(transport),(131072,170,360))
        self.assertNotIn('Authorization',transport.call_args.args[0].headers)
        with self.assertRaisesRegex(ProofError,'budget_pricing_unverified'):
            verify_pricing(Mock(return_value=BytesIO(page.replace(b'0.17',b'0.18'))))

    def test_nested_scope_keeps_earlier_total_deadline(self):
        started=time.monotonic()
        with self.assertRaises(TimeoutError):
            with request_deadline(.1):
                with request_deadline(3):
                    for _ in range(200):  # Interruptible on every platform.
                        time.sleep(.01)
        self.assertLess(time.monotonic()-started,.8)
        if POSIX_TIMER:
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.0,0.0))

    def test_late_alarm_never_escapes_a_finished_scope(self):
        for _ in range(30):
            try:
                with request_deadline(.002):
                    time.sleep(.002)
            except TimeoutError:
                pass
        time.sleep(.02)  # A leaked watchdog would raise here.
