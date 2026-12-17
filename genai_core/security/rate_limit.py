"""Redis-backed request limits for public authentication endpoints."""

from __future__ import annotations

import hashlib
import hmac

from fastapi import HTTPException, Request
from redis.asyncio import Redis
from redis.exceptions import RedisError


# INCR and EXPIRE must happen atomically; otherwise concurrent requests can
# leave a counter without an expiry.
_INCREMENT_WINDOW_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
return {count, ttl}
"""


def _redis(request: Request) -> Redis:
    client = getattr(request.app.state, "redis", None)
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="Authentication is temporarily unavailable.",
        )
    return client


async def _increment_window(
    request: Request,
    key: str,
    window_seconds: int,
) -> tuple[int, int]:
    try:
        count, ttl = await _redis(request).eval(
            _INCREMENT_WINDOW_SCRIPT,
            1,
            key,
            window_seconds,
        )
        return int(count), max(1, int(ttl))
    except RedisError as exc:
        # Fail closed: do not silently bypass auth limits if Redis is down.
        raise HTTPException(
            status_code=503,
            detail="Authentication is temporarily unavailable.",
        ) from exc


async def limit_requests(
    request: Request,
    *,
    bucket: str,
    identity: str,
    limit: int,
    window_seconds: int,
) -> None:
    """Count requests in a fixed window and reject requests above the limit."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"auth-rate:{bucket}:{client_ip}:{identity}"
    count, ttl = await _increment_window(
        request,
        key,
        window_seconds,
    )

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(ttl)},
        )


def login_failure_identity(
    client_ip: str,
    email: str,
    secret_key: str,
) -> str:
    """Make a stable, non-reversible Redis key for an IP/email pair."""
    message = f"{client_ip}\0{email.strip().lower()}".encode("utf-8")
    return hmac.new(
        secret_key.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()


async def login_failures(
    request: Request,
    identity: str,
) -> tuple[int, int]:
    try:
        value = await _redis(request).get(
            f"auth-failures:password:{identity}"
        )
        ttl = await _redis(request).ttl(
            f"auth-failures:password:{identity}"
        )
        return int(value or 0), max(1, int(ttl))
    except RedisError as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication is temporarily unavailable.",
        ) from exc


async def record_login_failure(
    request: Request,
    identity: str,
    *,
    window_seconds: int,
) -> None:
    key = f"auth-failures:password:{identity}"
    await _increment_window(request, key, window_seconds)


async def clear_login_failures(
    request: Request,
    identity: str,
) -> None:
    try:
        await _redis(request).delete(
            f"auth-failures:password:{identity}"
        )
    except RedisError as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication is temporarily unavailable.",
        ) from exc


async def mfa_failures(
    request: Request,
    challenge_id: str,
) -> tuple[int, int]:
    try:
        key = f"auth-failures:mfa:{challenge_id}"
        value = await _redis(request).get(key)
        ttl = await _redis(request).ttl(key)
        return int(value or 0), max(1, int(ttl))
    except RedisError as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication is temporarily unavailable.",
        ) from exc


async def record_mfa_failure(
    request: Request,
    challenge_id: str,
    *,
    window_seconds: int,
) -> None:
    key = f"auth-failures:mfa:{challenge_id}"
    await _increment_window(request, key, window_seconds)
