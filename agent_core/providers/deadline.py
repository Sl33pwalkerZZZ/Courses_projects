"""Hard elapsed-time bound for the supported POSIX main-thread worker/CLI."""
from contextlib import contextmanager
import math
import signal
import threading
import time
from .base import ProviderError

_depth = 0  # Only the main thread may enter; nested owned deadlines keep the earlier alarm.


@contextmanager
def request_deadline(seconds):
    global _depth
    if (not hasattr(signal, 'setitimer') or threading.current_thread() is not threading.main_thread()
            or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0):
        raise ProviderError('provider_deadline_unavailable')
    old_delay, old_interval = signal.getitimer(signal.ITIMER_REAL)
    if old_interval or (old_delay and not _depth):
        raise ProviderError('provider_deadline_unavailable')
    previous = signal.getsignal(signal.SIGALRM)
    def expire(signum, frame):
        raise TimeoutError('request_deadline')
    started = time.monotonic()
    signal.signal(signal.SIGALRM, expire)
    _depth += 1
    signal.setitimer(signal.ITIMER_REAL, min(seconds, old_delay) if old_delay else seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        _depth -= 1
        remaining = old_delay - (time.monotonic() - started)
        if old_delay and remaining > 0:
            signal.setitimer(signal.ITIMER_REAL, remaining)
