from fastapi import FastAPI, HTTPException
from starlette.requests import Request
from redis.exceptions import RedisError

import pytest

from security.rate_limit import (
    limit_requests,
    login_failures,
    record_login_failure,
    clear_login_failures,
    mfa_failures,
    record_mfa_failure,
)


class FakeRedis:
    """Minimal asynchronous Redis substitute for rate-limit tests."""

    def __init__(self):
        self.counters = {}
        self.expirations = {}
        self.fail = False

    async def eval(self, script, numkeys, key, window_seconds):
        if self.fail:
            raise RedisError("Redis unavailable")

        count = self.counters.get(key, 0) + 1
        self.counters[key] = count

        if count == 1:
            self.expirations[key] = window_seconds

        return [count, self.expirations.get(key, window_seconds)]

    async def get(self, key):
        if self.fail:
            raise RedisError("Redis unavailable")

        value = self.counters.get(key)
        return str(value) if value is not None else None

    async def ttl(self, key):
        if self.fail:
            raise RedisError("Redis unavailable")

        return self.expirations.get(key, -2)

    async def delete(self, key):
        if self.fail:
            raise RedisError("Redis unavailable")

        self.counters.pop(key, None)
        self.expirations.pop(key, None)


@pytest.fixture
def redis_request():
    app = FastAPI()
    fake_redis = FakeRedis()

    app.state.redis = fake_redis

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "scheme": "http",
            "path": "/login",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
            "app": app,
        }
    )

    return request, fake_redis


@pytest.mark.asyncio
async def test_limit_requests_allows_requests_within_limit(redis_request):
    request, redis = redis_request

    await limit_requests(
        request,
        bucket="login",
        identity="requests",
        limit=3,
        window_seconds=900,
    )

    await limit_requests(
        request,
        bucket="login",
        identity="requests",
        limit=3,
        window_seconds=900,
    )

    assert redis.counters["auth-rate:login:127.0.0.1:requests"] == 2


@pytest.mark.asyncio
async def test_limit_requests_rejects_requests_above_limit(redis_request):
    request, _ = redis_request

    for _ in range(3):
        await limit_requests(
            request,
            bucket="login",
            identity="requests",
            limit=3,
            window_seconds=900,
        )

    with pytest.raises(HTTPException) as exc:
        await limit_requests(
            request,
            bucket="login",
            identity="requests",
            limit=3,
            window_seconds=900,
        )

    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "900"


@pytest.mark.asyncio
async def test_rate_limiter_fails_closed_when_redis_is_unavailable(redis_request):
    request, redis = redis_request
    redis.fail = True

    with pytest.raises(HTTPException) as exc:
        await limit_requests(
            request,
            bucket="login",
            identity="requests",
            limit=5,
            window_seconds=900,
        )

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_missing_redis_client_returns_503():
    app = FastAPI()

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "scheme": "http",
            "path": "/login",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
            "app": app,
        }
    )

    with pytest.raises(HTTPException) as exc:
        await limit_requests(
            request,
            bucket="login",
            identity="requests",
            limit=5,
            window_seconds=900,
        )

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_login_failure_counter_increments_and_can_be_cleared(redis_request):
    request, _ = redis_request
    identity = "test-login-identity"

    await record_login_failure(
        request,
        identity,
        window_seconds=900,
    )

    await record_login_failure(
        request,
        identity,
        window_seconds=900,
    )

    failures, ttl = await login_failures(request, identity)

    assert failures == 2
    assert ttl == 900

    await clear_login_failures(request, identity)

    failures, _ = await login_failures(request, identity)

    assert failures == 0


@pytest.mark.asyncio
async def test_mfa_failure_counter_enforces_threshold(redis_request):
    request, _ = redis_request
    challenge_id = "test-mfa-challenge"

    for _ in range(5):
        await record_mfa_failure(
            request,
            challenge_id,
            window_seconds=300,
        )

    failures, ttl = await mfa_failures(
        request,
        challenge_id,
    )

    assert failures == 5
    assert ttl == 300


@pytest.mark.asyncio
async def test_login_failure_lookup_fails_closed(redis_request):
    request, redis = redis_request
    redis.fail = True

    with pytest.raises(HTTPException) as exc:
        await login_failures(request, "test-identity")

    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_mfa_failure_lookup_fails_closed(redis_request):
    request, redis = redis_request
    redis.fail = True

    with pytest.raises(HTTPException) as exc:
        await mfa_failures(request, "test-challenge")

    assert exc.value.status_code == 503
