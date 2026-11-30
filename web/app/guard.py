"""Cost and abuse limits for the public link. All state is per instance."""
from __future__ import annotations

import hmac
import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException

MAX_UPLOAD = 5 * 1024 * 1024
MAX_AUDIO = 2 * 1024 * 1024
MAX_TEXT = 4000
PER_MINUTE = int(os.getenv("RATE_PER_MINUTE", "60"))
DAILY_AI_CALLS = int(os.getenv("DAILY_AI_CALLS", "1500"))

MAX_JSON = 20_000
BAD_CODES_PER_HOUR = 10

_hits: dict[str, deque] = defaultdict(deque)
_bad_codes: dict[str, deque] = defaultdict(deque)
_day = {"date": "", "count": 0}
_swept = {"at": 0.0}


def _sweep(now: float) -> None:
    """Forget clients with nothing recent, so a stream of new addresses cannot grow memory."""
    if now - _swept["at"] < 60:
        return
    _swept["at"] = now
    for table, window in ((_hits, 60), (_bad_codes, 3600)):
        for key in [k for k, v in table.items() if not v or now - v[-1] > window]:
            del table[key]


def ai_enabled() -> bool:
    """GPU spending is off unless an access code is set: the port may be reachable."""
    return (bool(os.getenv("BRAIN_URL")) and bool(access_code())
            and os.getenv("BRAIN_ENABLED", "1") == "1")


def access_code() -> str:
    return os.getenv("ACCESS_CODE", "")


def rate_limit(client: str) -> None:
    now = time.monotonic()
    _sweep(now)
    window = _hits[client]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= PER_MINUTE:
        raise HTTPException(429, "Too many requests. Please wait a minute.")
    window.append(now)


def code_ok(code: str | None, client: str) -> bool:
    """Constant-time access-code check that locks out repeated guessing."""
    if not access_code():
        return True
    if not code:
        return False
    now = time.monotonic()
    failures = _bad_codes.get(client)
    while failures and now - failures[0] > 3600:
        failures.popleft()
    if failures and len(failures) >= BAD_CODES_PER_HOUR:
        raise HTTPException(429, "Too many wrong access codes. Try again later.")
    if hmac.compare_digest(code.encode(), access_code().encode()):
        return True
    _bad_codes[client].append(now)
    return False


def budget_left() -> bool:
    today = time.strftime("%Y-%m-%d")
    if _day["date"] != today:
        _day.update(date=today, count=0)
    return _day["count"] < DAILY_AI_CALLS


def ai_allowed(code: str | None, client: str) -> bool:
    """True if this request may use the AI at all. Does not count against the daily cap."""
    return ai_enabled() and code_ok(code, client) and budget_left()


def spend() -> bool:
    """Count one call to the GPU service. Call right before the call; False if none are left."""
    if not budget_left():
        return False
    _day["count"] += 1
    return True


def may_use_ai(code: str | None, client: str) -> bool:
    """Check and count in one step, for a request that makes exactly one GPU call."""
    return ai_allowed(code, client) and spend()


async def read_limited(upload, limit: int) -> bytes:
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "File is too large.")
    return data
