import uuid
from contextlib import contextmanager

from django.core.cache import cache


class LockNotAcquired(Exception):
    pass


@contextmanager
def cache_lock(key: str, timeout: int):
    redis_lock_factory = getattr(cache, "lock", None)
    if callable(redis_lock_factory):
        lock = redis_lock_factory(key, timeout=timeout)
        if not lock.acquire(blocking=False):
            raise LockNotAcquired(key)
        try:
            yield
        finally:
            try:
                lock.release()
            except Exception:
                pass
        return

    token = uuid.uuid4().hex
    if not cache.add(key, token, timeout=timeout):
        raise LockNotAcquired(key)
    try:
        yield
    finally:
        if cache.get(key) == token:
            cache.delete(key)
