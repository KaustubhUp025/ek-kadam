"""Cost and abuse limits for the public link. All state is per instance."""
from __future__ import annotations

import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException

MAX_UPLOAD = 5 * 1024 * 1024
MAX_AUDIO = 2 * 1024 * 1024
MAX_TEXT = 4000
PER_MINUTE = int(os.getenv("RATE_PER_MINUTE", "60"))
DAILY_AI_CALLS = int(os.getenv("DAILY_AI_CALLS", "1500"))

_hits: dict[str, deque] = defaultdict(deque)
_day = {"date": "", "count": 0}


def ai_enabled() -> bool:
    return bool(os.getenv("BRAIN_URL")) and os.getenv("BRAIN_ENABLED", "1") == "1"


def access_code() -> str:
    return os.getenv("ACCESS_CODE", "")


def rate_limit(client: str) -> None:
    now = time.monotonic()
    window = _hits[client]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= PER_MINUTE:
        raise HTTPException(429, "Too many requests. Please wait a minute.")
    window.append(now)


def may_use_ai(code: str | None) -> bool:
    """True if this request may spend GPU time. Counts against the daily cap."""
    if not ai_enabled():
        return False
    if access_code() and (code or "") != access_code():
        return False
    today = time.strftime("%Y-%m-%d")
    if _day["date"] != today:
        _day.update(date=today, count=0)
    if _day["count"] >= DAILY_AI_CALLS:
        return False
    _day["count"] += 1
    return True


async def read_limited(upload, limit: int) -> bytes:
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "File is too large.")
    return data
