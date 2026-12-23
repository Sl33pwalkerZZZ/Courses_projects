"""Hard elapsed-time bound for the supported main-thread worker/CLI.

POSIX uses ITIMER_REAL and interrupts blocking calls. Windows has no such signal:
a watchdog raises TimeoutError in the main thread at the next Python bytecode, so a
single blocking C call may overrun by at most its own (socket/SQLite) timeout.
"""
from contextlib import contextmanager
import ctypes
import math
import signal
import threading
import time
from .base import ProviderError

_depth = 0  # Only the main thread may enter; nested owned deadlines keep the earlier alarm.


def _allowed(seconds):
    return (threading.current_thread() is threading.main_thread()
            and isinstance(seconds, (int, float)) and math.isfinite(seconds) and seconds > 0)


@contextmanager
def _alarm_deadline(seconds):
    global _depth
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


@contextmanager
def _watchdog_deadline(seconds):
    target = ctypes.c_ulong(threading.get_ident())
    raise_in = ctypes.pythonapi.PyThreadState_SetAsyncExc
    guard = threading.Lock()
    state = {'open': True, 'fired': False}
    def expire():
        with guard:
            if state['open']:
                state['fired'] = True
                raise_in(target, ctypes.py_object(TimeoutError))
    timer = threading.Timer(seconds, expire)
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        while state['open']:
            try:
                with guard:
                    if state['fired']:
                        raise_in(target, None)  # Drop an alarm that was not delivered yet.
                    state['open'] = False
            except TimeoutError:
                continue
        timer.cancel()


@contextmanager
def request_deadline(seconds):
    if not _allowed(seconds):
        raise ProviderError('provider_deadline_unavailable')
    bound = _alarm_deadline if hasattr(signal, 'setitimer') else _watchdog_deadline
    with bound(seconds):
        yield
