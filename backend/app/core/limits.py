"""Small single-worker demo rate limiter; use a shared edge limiter at scale."""

from collections import OrderedDict
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

_BUCKETS = OrderedDict()
_LOCK = Lock()
_CAPACITY = 10000


def enforce(key, limit, period=60):
    now = monotonic()
    with _LOCK:
        start, count = _BUCKETS.get(key, (now, 0))
        if now - start >= period:
            start, count = now, 0
        if count >= limit:
            raise HTTPException(
                429,
                "Too many requests. Try again shortly.",
                headers={"Retry-After": str(max(1, int(period - (now - start))))},
            )
        _BUCKETS[key] = (start, count + 1)
        _BUCKETS.move_to_end(key)
        while len(_BUCKETS) > _CAPACITY:
            _BUCKETS.popitem(last=False)


def client_key(request: Request):
    return request.client.host if request.client else "unknown"


async def auth_limit(request: Request):
    enforce("auth:" + client_key(request), 20)


async def eval_limit(request: Request):
    enforce("eval:" + client_key(request), 60)
