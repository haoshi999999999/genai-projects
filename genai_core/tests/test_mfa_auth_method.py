import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import jwt
import pytest

from fastapi.testclient import TestClient

import server


# ==========================================================
# TEST HELPERS
# ==========================================================

def make_user(
    is_active=True,
    sso_required=False,
):
    return SimpleNamespace(
        user_id=uuid.uuid4(),
        email="mfa-test@example.test",
        is_active=is_active,
        sso_required=sso_required,
    )


def make_challenge_token(user, auth_method="password"):
    return server.create_mfa_challenge_token(
        user,
        auth_method=auth_method,
    )


def make_legacy_or_invalid_token(user, auth_method=None):
    payload = {
        "sub": str(user.user_id),
        "exp": server.datetime.now(server.timezone.utc)
        + server.timedelta(minutes=5),
        "purpose": "mfa_challenge",
        "jti": "test-challenge-id",
    }

    if auth_method is not None:
        payload["auth_method"] = auth_method

    return jwt.encode(
        payload,
        server.SECRET_KEY,
        algorithm=server.ALGORITHM,
    )


# ==========================================================
# TEST CLIENT
# ==========================================================

@pytest.fixture
def mfa_client(monkeypatch):

    user = make_user()

    db = Mock()
    db.execute = AsyncMock()

    result = Mock()
    result.scalar_one_or_none.return_value = user

    db.execute.return_value = result

    async def override_get_db():
        yield db

    # Override the database dependency.
    server.app.dependency_overrides[server.get_db] = override_get_db

    # Redis is tested separately in test_rate_limit.py.
    monkeypatch.setattr(
        server,
        "limit_requests",
        AsyncMock(),
    )

    monkeypatch.setattr(
        server,
        "mfa_failures",
        AsyncMock(return_value=(0, 0)),
    )

    monkeypatch.setattr(
        server,
        "record_mfa_failure",
        AsyncMock(),
    )

    # Simulate successful MFA verification.
    monkeypatch.setattr(
        server,
        "verify_login_totp_code",
        AsyncMock(return_value=True),
    )

    monkeypatch.setattr(
        server,
        "verify_recovery_code",
        AsyncMock(return_value=True),
    )

    # Use a recognizable normal application access token.
    monkeypatch.setattr(
        server,
        "create_access_token",
        Mock(return_value="normal-access-token"),
    )

    try:
        with TestClient(server.app) as client:
            yield client, user, db

    finally:
        server.app.dependency_overrides.pop(
            server.get_db,
            None,
        )


# ==========================================================
# CHALLENGE TOKEN GENERATION
# ==========================================================

def test_password_mfa_challenge_contains_password_auth_method():

    user = make_user()

    token = make_challenge_token(
        user,
        auth_method="password",
    )

    payload = jwt.decode(
        token,
        server.SECRET_KEY,
        algorithms=[server.ALGORITHM],
    )

    assert payload["purpose"] == "mfa_challenge"
    assert payload["auth_method"] == "password"
    assert payload["sub"] == str(user.user_id)
    assert payload["jti"]


def test_sso_mfa_challenge_contains_sso_auth_method():

    user = make_user()

    token = make_challenge_token(
        user,
        auth_method="sso",
    )

    payload = jwt.decode(
        token,
        server.SECRET_KEY,
        algorithms=[server.ALGORITHM],
    )

    assert payload["purpose"] == "mfa_challenge"
    assert payload["auth_method"] == "sso"
    assert payload["sub"] == str(user.user_id)
    assert payload["jti"]


def test_mfa_challenge_rejects_unsupported_auth_method():

    user = make_user()

    with pytest.raises(ValueError):
        make_challenge_token(
            user,
            auth_method="unknown",
        )


# ==========================================================
# PASSWORD MFA AUTHENTICATION
# ==========================================================

def test_password_mfa_success(mfa_client):

    client, user, db = mfa_client

    token = make_challenge_token(
        user,
        auth_method="password",
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "123456",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "logged_in"
    assert body["access_token"] == "normal-access-token"
    assert body["token_type"] == "bearer"

    server.verify_login_totp_code.assert_awaited_once()


# ==========================================================
# SSO MFA AUTHENTICATION
# ==========================================================

def test_sso_mfa_success_for_sso_required_user(mfa_client):

    client, user, db = mfa_client

    user.sso_required = True

    token = make_challenge_token(
        user,
        auth_method="sso",
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "123456",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "logged_in"
    assert body["access_token"] == "normal-access-token"

    server.verify_login_totp_code.assert_awaited_once()


# ==========================================================
# SSO POLICY ENFORCEMENT
# ==========================================================

def test_sso_required_user_cannot_use_password_mfa_challenge(
    mfa_client,
):

    client, user, db = mfa_client

    user.sso_required = True

    token = make_challenge_token(
        user,
        auth_method="password",
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "123456",
        },
    )

    assert response.status_code == 401

    server.verify_login_totp_code.assert_not_awaited()
    server.verify_recovery_code.assert_not_awaited()


# ==========================================================
# INVALID CHALLENGE TOKENS
# ==========================================================

@pytest.mark.parametrize(
    "auth_method",
    [
        None,
        "invalid",
    ],
    ids=[
        "missing-auth-method",
        "unsupported-auth-method",
    ],
)
def test_mfa_rejects_invalid_auth_method(
    mfa_client,
    auth_method,
):

    client, user, db = mfa_client

    token = make_legacy_or_invalid_token(
        user,
        auth_method=auth_method,
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "123456",
        },
    )

    assert response.status_code == 401

    server.verify_login_totp_code.assert_not_awaited()
    server.verify_recovery_code.assert_not_awaited()


# ==========================================================
# ACCOUNT STATUS
# ==========================================================

def test_inactive_user_cannot_complete_mfa(mfa_client):

    client, user, db = mfa_client

    user.is_active = False

    token = make_challenge_token(
        user,
        auth_method="password",
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "123456",
        },
    )

    assert response.status_code == 401

    server.verify_login_totp_code.assert_not_awaited()
    server.verify_recovery_code.assert_not_awaited()


# ==========================================================
# RECOVERY CODE AUTHENTICATION
# ==========================================================

def test_mfa_recovery_code_success(mfa_client):

    client, user, db = mfa_client

    token = make_challenge_token(
        user,
        auth_method="sso",
    )

    response = client.post(
        "/login/mfa",
        json={
            "challenge_token": token,
            "code": "recovery-test-code",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "logged_in"
    assert body["access_token"] == "normal-access-token"

    server.verify_recovery_code.assert_awaited_once()
