from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _key_func(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return get_remote_address(request)


# Limite global por defecto: 100 req/min por IP para toda la API.
limiter = Limiter(
    key_func=_key_func,
    default_limits=["100/minute"],
)

# Rate limit explicito para login (5 intentos/min por IP).
_login_hits: dict[str, deque[float]] = defaultdict(deque)
_LOGIN_LIMIT = 5
_LOGIN_WINDOW_SECONDS = 60.0


def check_login_rate_limit(request: Request) -> None:
    ip = _key_func(request)
    now = time.monotonic()
    hits = _login_hits[ip]
    while hits and now - hits[0] > _LOGIN_WINDOW_SECONDS:
        hits.popleft()
    if len(hits) >= _LOGIN_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas peticiones. Intenta de nuevo m?s tarde.",
        )
    hits.append(now)
