from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from users.service import UserService


# ==========================================================
# TEST HELPERS
# ==========================================================

def create_test_user(
    sso_access_allowed=False,
    sso_required=False,
    password_hash="hashed-password",
    identities=None,
):
    return SimpleNamespace(
        user_id=uuid4(),
        email="test-user@example.test",
        first_name="Test",
        last_name="User",
        role=SimpleNamespace(name="user"),
        is_active=True,
        sso_access_allowed=sso_access_allowed,
        sso_required=sso_required,
        password_hash=password_hash,
        external_identities=identities or [],
    )


def create_test_identity(
    issuer="http://localhost:8081/realms/genai-core",
    subject="test-subject-123",
):
    return SimpleNamespace(
        issuer=issuer,
        subject=subject,
    )


def create_service():
    service = UserService(
        db=Mock(),
        document_manager=Mock(),
    )

    service.repository = Mock()
    service.repository.get_by_id = AsyncMock()
    service.repository.update = AsyncMock()
    service.repository.get_mfa_enabled = AsyncMock(
        return_value=False
    )

    return service


# ==========================================================
# SSO ACCESS VALIDATION
# ==========================================================

@pytest.mark.asyncio
async def test_cannot_allow_sso_access_without_linked_identity():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=False,
        sso_required=False,
        identities=[],
    )

    service.repository.get_by_id.return_value = user

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_sso(
            user.user_id,
            True,
            False,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Cannot enable SSO access because this user "
        "does not have a linked identity."
    )

    service.repository.update.assert_not_awaited()


@pytest.mark.asyncio
async def test_cannot_allow_sso_access_with_incomplete_identity():

    service = create_service()

    user = create_test_user(
        identities=[
            create_test_identity(
                issuer="",
                subject="test-subject-123",
            )
        ],
    )

    service.repository.get_by_id.return_value = user

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_sso(
            user.user_id,
            True,
            False,
        )

    assert exc_info.value.status_code == 400
    service.repository.update.assert_not_awaited()


# ==========================================================
# SSO ACCESS OPTIONAL — PASSWORD REMAINS AVAILABLE
# ==========================================================

@pytest.mark.asyncio
async def test_can_allow_sso_access_without_requiring_sso():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=False,
        sso_required=False,
        password_hash="hashed-password",
        identities=[create_test_identity()],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        True,
        False,
    )

    assert user.sso_access_allowed is True
    assert user.sso_required is False
    assert user.password_hash == "hashed-password"

    assert result.sso_access_allowed is True
    assert result.sso_required is False
    assert result.password_configured is True
    assert result.identity_linked is True
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


# ==========================================================
# SSO REQUIREMENT VALIDATION
# ==========================================================

@pytest.mark.asyncio
async def test_cannot_require_sso_when_access_is_disabled():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=False,
        sso_required=False,
    )

    service.repository.get_by_id.return_value = user

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_sso(
            user.user_id,
            False,
            True,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "SSO cannot be required when SSO access is disabled."
    )

    service.repository.update.assert_not_awaited()


@pytest.mark.asyncio
async def test_can_make_sso_required_when_access_is_allowed():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=False,
        identities=[create_test_identity()],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        True,
        True,
    )

    assert user.sso_access_allowed is True
    assert user.sso_required is True

    assert result.sso_access_allowed is True
    assert result.sso_required is True
    assert result.identity_linked is True
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


@pytest.mark.asyncio
async def test_can_make_sso_optional_without_disabling_access():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=True,
        identities=[create_test_identity()],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        True,
        False,
    )

    assert user.sso_access_allowed is True
    assert user.sso_required is False

    assert result.sso_access_allowed is True
    assert result.sso_required is False
    assert result.password_configured is True

    service.repository.update.assert_awaited_once_with(user)


# ==========================================================
# DISABLING SSO ACCESS AND ACCOUNT LOCKOUT PROTECTION
# ==========================================================

@pytest.mark.asyncio
async def test_cannot_disable_sso_access_without_local_password():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=True,
        password_hash=None,
        identities=[create_test_identity()],
    )

    service.repository.get_by_id.return_value = user

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_sso(
            user.user_id,
            False,
            False,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Cannot disable SSO access because this account "
        "has no local password configured."
    )

    assert user.sso_access_allowed is True
    assert user.sso_required is True

    service.repository.update.assert_not_awaited()


@pytest.mark.asyncio
async def test_can_disable_sso_access_when_local_password_exists():

    service = create_service()

    identity = create_test_identity()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=True,
        password_hash="hashed-password",
        identities=[identity],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        False,
        False,
    )

    assert user.sso_access_allowed is False
    assert user.sso_required is False
    assert user.password_hash == "hashed-password"

    # Disabling SSO must preserve the external identity.
    assert len(user.external_identities) == 1
    assert user.external_identities[0] is identity

    assert result.sso_access_allowed is False
    assert result.sso_required is False
    assert result.password_configured is True
    assert result.identity_linked is True
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


# ==========================================================
# NO-CHANGE BEHAVIOR
# ==========================================================

@pytest.mark.asyncio
async def test_unchanged_sso_policy_does_not_update_database():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=False,
        sso_required=False,
        password_hash="hashed-password",
        identities=[],
    )

    service.repository.get_by_id.return_value = user

    result = await service.update_user_sso(
        user.user_id,
        False,
        False,
    )

    assert result.sso_access_allowed is False
    assert result.sso_required is False
    assert result.password_configured is True
    assert result.identity_linked is False
    assert result.status == "unchanged"

    service.repository.update.assert_not_awaited()


# ==========================================================
# USER RESPONSE
# ==========================================================

@pytest.mark.asyncio
async def test_user_response_reports_linked_identity_and_password():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=False,
        password_hash="hashed-password",
        identities=[create_test_identity()],
    )

    result = await service._build_user_response(
        user,
        "found",
    )

    assert result.sso_access_allowed is True
    assert result.sso_required is False
    assert result.password_configured is True
    assert result.identity_linked is True

    service.repository.get_mfa_enabled.assert_awaited_once_with(
        user.user_id
    )


@pytest.mark.asyncio
async def test_user_response_reports_missing_identity():

    service = create_service()

    user = create_test_user(
        identities=[],
    )

    result = await service._build_user_response(
        user,
        "found",
    )

    assert result.identity_linked is False


@pytest.mark.asyncio
async def test_user_response_rejects_incomplete_identity_as_linked():

    service = create_service()

    user = create_test_user(
        identities=[
            create_test_identity(
                issuer="",
                subject="test-subject-123",
            )
        ],
    )

    result = await service._build_user_response(
        user,
        "found",
    )

    assert result.identity_linked is False


@pytest.mark.asyncio
async def test_user_response_reports_missing_local_password():

    service = create_service()

    user = create_test_user(
        sso_access_allowed=True,
        sso_required=True,
        password_hash=None,
        identities=[create_test_identity()],
    )

    result = await service._build_user_response(
        user,
        "found",
    )

    assert result.password_configured is False
    assert result.sso_access_allowed is True
    assert result.sso_required is True
