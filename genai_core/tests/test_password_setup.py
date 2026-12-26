from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi import HTTPException

from db.models import PasswordSetupToken
from password_setup.service import (
    PasswordSetupService,
    _token_digest,
)


def make_result(value=None, values=None):
    result = Mock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = values or []
    return result


def make_user(
    is_active=True,
    password_hash=None,
    sso_access_allowed=True,
    sso_required=True,
):
    return SimpleNamespace(
        user_id=uuid4(),
        is_active=is_active,
        password_hash=password_hash,
        sso_access_allowed=sso_access_allowed,
        sso_required=sso_required,
    )


def make_token(
    user_id,
    token="test-token",
    expires_at=None,
    consumed_at=None,
    revoked_at=None,
    purpose="setup",
):
    return SimpleNamespace(
        user_id=user_id,
        token_hash=_token_digest(token),
        purpose=purpose,
        expires_at=expires_at or (
            datetime.now(timezone.utc) + timedelta(minutes=30)
        ),
        consumed_at=consumed_at,
        revoked_at=revoked_at,
    )


def make_service():
    db = Mock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.add = Mock()

    return PasswordSetupService(db), db


def configure_frontend_url(monkeypatch):
    monkeypatch.setenv(
        "PASSWORD_SETUP_FRONTEND_URL",
        "http://localhost:5173/password-setup",
    )


# ----------------------------------------------------------
# CREATE SETUP LINK
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_create_setup_link_stores_only_token_hash(monkeypatch):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user()

    db.execute.side_effect = [
        make_result(user),
        make_result(values=[]),
    ]

    result = await service.create_setup_link(user.user_id)

    parsed = urlsplit(result["setup_url"])
    query = parse_qs(parsed.query)
    raw_token = query["token"][0]

    assert parsed.path == "/password-setup"
    assert query["mode"] == ["setup"]
    assert len(raw_token) > 30
    assert result["expires_at"] > datetime.now(timezone.utc)

    stored_record = db.add.call_args.args[0]

    assert isinstance(stored_record, PasswordSetupToken)
    assert stored_record.user_id == user.user_id
    assert stored_record.purpose == "setup"
    assert stored_record.token_hash == _token_digest(raw_token)
    assert stored_record.token_hash != raw_token

    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_setup_link_revokes_previous_outstanding_links(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user()

    old_token = SimpleNamespace(
        consumed_at=None,
        revoked_at=None,
    )

    db.execute.side_effect = [
        make_result(user),
        make_result(values=[old_token]),
    ]

    await service.create_setup_link(user.user_id)

    assert old_token.revoked_at is not None
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_invalid_setup_url_does_not_modify_database(monkeypatch):
    monkeypatch.setenv(
        "PASSWORD_SETUP_FRONTEND_URL",
        "https://example.test/setup?existing=value",
    )

    service, db = make_service()

    with pytest.raises(HTTPException) as exc:
        await service.create_setup_link(uuid4())

    assert exc.value.status_code == 500
    db.execute.assert_not_awaited()
    db.add.assert_not_called()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_cannot_create_setup_link_for_inactive_user(monkeypatch):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(is_active=False)

    db.execute.return_value = make_result(user)

    with pytest.raises(HTTPException) as exc:
        await service.create_setup_link(user.user_id)

    assert exc.value.status_code == 400
    db.commit.assert_not_awaited()
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_cannot_create_setup_link_when_password_already_exists(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(password_hash="existing-hash")

    db.execute.return_value = make_result(user)

    with pytest.raises(HTTPException) as exc:
        await service.create_setup_link(user.user_id)

    assert exc.value.status_code == 409
    db.commit.assert_not_awaited()


# ----------------------------------------------------------
# CREATE RESET LINK
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_create_reset_link_stores_reset_purpose_and_token_hash(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(
        password_hash="existing-hash",
        sso_access_allowed=True,
        sso_required=False,
    )

    db.execute.side_effect = [
        make_result(user),
        make_result(values=[]),
    ]

    result = await service.create_reset_link(user.user_id)

    parsed = urlsplit(result["setup_url"])
    query = parse_qs(parsed.query)
    raw_token = query["token"][0]

    assert query["mode"] == ["reset"]

    stored_record = db.add.call_args.args[0]

    assert isinstance(stored_record, PasswordSetupToken)
    assert stored_record.user_id == user.user_id
    assert stored_record.purpose == "reset"
    assert stored_record.token_hash == _token_digest(raw_token)
    assert stored_record.token_hash != raw_token

    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_reset_link_revokes_previous_outstanding_links(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(
        password_hash="existing-hash",
        sso_required=False,
    )

    old_token = SimpleNamespace(
        consumed_at=None,
        revoked_at=None,
    )

    db.execute.side_effect = [
        make_result(user),
        make_result(values=[old_token]),
    ]

    await service.create_reset_link(user.user_id)

    assert old_token.revoked_at is not None
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_cannot_create_reset_link_for_inactive_user(monkeypatch):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(
        is_active=False,
        password_hash="existing-hash",
        sso_required=False,
    )

    db.execute.return_value = make_result(user)

    with pytest.raises(HTTPException) as exc:
        await service.create_reset_link(user.user_id)

    assert exc.value.status_code == 400
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_cannot_create_reset_link_without_existing_password(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(
        password_hash=None,
        sso_required=False,
    )

    db.execute.return_value = make_result(user)

    with pytest.raises(HTTPException) as exc:
        await service.create_reset_link(user.user_id)

    assert exc.value.status_code == 409
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_cannot_create_reset_link_for_sso_required_user(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    user = make_user(
        password_hash="existing-hash",
        sso_access_allowed=True,
        sso_required=True,
    )

    db.execute.return_value = make_result(user)

    with pytest.raises(HTTPException) as exc:
        await service.create_reset_link(user.user_id)

    assert exc.value.status_code == 400
    assert "requires SSO" in exc.value.detail
    db.commit.assert_not_awaited()


# ----------------------------------------------------------
# COMPLETE PASSWORD SETUP
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_setup_sets_password_and_consumes_token(monkeypatch):
    service, db = make_service()

    user = make_user(
        password_hash=None,
        sso_access_allowed=True,
        sso_required=True,
    )

    token = make_token(user.user_id, purpose="setup")

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    hashed_password = "new-argon2-password-hash"

    monkeypatch.setattr(
        "password_setup.service.hash_password",
        lambda password: hashed_password,
    )

    result = await service.complete_setup(
        token="test-token",
        password="user-chosen-password",
    )

    assert user.password_hash == hashed_password
    assert token.consumed_at is not None

    # Password setup must not change SSO policy.
    assert user.sso_access_allowed is True
    assert user.sso_required is True

    assert "successfully configured" in result["message"].lower()

    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "token_state",
    ["expired", "consumed", "revoked"],
)
async def test_complete_setup_rejects_unusable_token(token_state):
    service, db = make_service()

    user = make_user()

    if token_state == "expired":
        token = make_token(
            user.user_id,
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
    elif token_state == "consumed":
        token = make_token(
            user.user_id,
            consumed_at=datetime.now(timezone.utc),
        )
    else:
        token = make_token(
            user.user_id,
            revoked_at=datetime.now(timezone.utc),
        )

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="test-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 400
    db.commit.assert_not_awaited()
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_complete_setup_rejects_inactive_user():
    service, db = make_service()

    user = make_user(is_active=False)
    token = make_token(user.user_id)

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
    ]

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="test-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 400
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_setup_rejects_account_with_existing_password():
    service, db = make_service()

    user = make_user(password_hash="existing-hash")
    token = make_token(user.user_id)

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="test-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 409
    db.commit.assert_not_awaited()


# ----------------------------------------------------------
# COMPLETE PASSWORD RESET
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_reset_changes_password_and_consumes_token(
    monkeypatch,
):
    service, db = make_service()

    user = make_user(
        password_hash="old-password-hash",
        sso_access_allowed=True,
        sso_required=False,
    )

    token = make_token(
        user.user_id,
        purpose="reset",
    )

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    hashed_password = "new-argon2-password-hash"

    monkeypatch.setattr(
        "password_setup.service.hash_password",
        lambda password: hashed_password,
    )

    result = await service.complete_setup(
        token="test-token",
        password="new-user-password",
    )

    assert user.password_hash == hashed_password
    assert token.consumed_at is not None

    # Reset must preserve SSO policy.
    assert user.sso_access_allowed is True
    assert user.sso_required is False

    assert "successfully reset" in result["message"].lower()

    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_reset_rejects_user_without_existing_password():
    service, db = make_service()

    user = make_user(
        password_hash=None,
        sso_required=False,
    )

    token = make_token(
        user.user_id,
        purpose="reset",
    )

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="test-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 409
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_reset_rejects_sso_required_user():
    service, db = make_service()

    user = make_user(
        password_hash="existing-hash",
        sso_required=True,
    )

    token = make_token(
        user.user_id,
        purpose="reset",
    )

    db.execute.side_effect = [
        make_result(token),
        make_result(user),
        make_result(token),
    ]

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="test-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 400
    assert "requires SSO" in exc.value.detail
    db.commit.assert_not_awaited()


# ----------------------------------------------------------
# GENERAL TOKEN VALIDATION
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_setup_rejects_unknown_token():
    service, db = make_service()
    db.execute.return_value = make_result(None)

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="unknown-token",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 400
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_setup_rejects_empty_credentials():
    service, db = make_service()

    with pytest.raises(HTTPException) as exc:
        await service.complete_setup(
            token="",
            password="valid-password-for-test-123",
        )

    assert exc.value.status_code == 400
    db.execute.assert_not_awaited()

    with pytest.raises(HTTPException):
        await service.complete_setup(
            token="valid-token",
            password="",
        )

    db.execute.assert_not_awaited()
