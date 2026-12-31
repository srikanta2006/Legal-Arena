"""Rolling windows and admission control for a single server process."""
from collections import deque
from contextlib import contextmanager
from hashlib import sha256
from math import ceil
from threading import Lock
from time import monotonic

from app.boundary import Failure
from app.config import settings

_lock = Lock()
_windows = {}
_active = set()


def client(request):
    return request.client.host if request.client else "unknown"


def limit(identity, action, count, period=60):
    if not settings.RATE_LIMIT_ENABLED:
        return
    key = (action, sha256(identity.encode()).digest())
    with _lock:
        now = monotonic()
        for old in [k for k, (_, expiry) in _windows.items() if expiry <= now]:
            del _windows[old]
        hits, _ = _windows.get(key, (deque(), 0))
        while hits and hits[0] <= now - period:
            hits.popleft()
        if len(hits) >= count:
            raise Failure(429, "RATE_LIMITED", "Request limit reached. Please wait.",
                          {"Retry-After": str(max(1, ceil(hits[0] + period - now)))})
        hits.append(now)
        _windows[key] = hits, now + period


@contextmanager
def slot(identity):
    with _lock:
        if identity in _active:
            raise Failure(409, "TRIAL_IN_PROGRESS", "A trial is already running.")
        if len(_active) >= settings.MAX_CONCURRENT_TRIALS:
            raise Failure(429, "SERVER_BUSY", "Courtroom busy. Retry later.", {"Retry-After": "10"})
        _active.add(identity)
    try:
        yield
    finally:
        with _lock:
            _active.discard(identity)


def active_count():
    with _lock:
        return len(_active)
