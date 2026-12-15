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
    sso_enabled=False,
    identities=None,
):
    return SimpleNamespace(
        user_id=uuid4(),
        email="test-user@example.test",
        first_name="Test",
        last_name="User",
        role=SimpleNamespace(name="user"),
        is_active=True,
        sso_enabled=sso_enabled,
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
# ENABLE SSO POLICY
# ==========================================================

@pytest.mark.asyncio
async def test_cannot_enable_sso_without_linked_identity():

    service = create_service()

    user = create_test_user(
        sso_enabled=False,
        identities=[],
    )

    service.repository.get_by_id.return_value = user

    with pytest.raises(HTTPException) as exc_info:

        await service.update_user_sso(
            user.user_id,
            True,
        )

    assert exc_info.value.status_code == 400

    assert exc_info.value.detail == (
        "Cannot require SSO because this user "
        "does not have a linked identity."
    )

    # The database must not be updated.
    service.repository.update.assert_not_awaited()


@pytest.mark.asyncio
async def test_cannot_enable_sso_with_incomplete_identity():

    service = create_service()

    user = create_test_user(
        sso_enabled=False,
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
        )

    assert exc_info.value.status_code == 400

    service.repository.update.assert_not_awaited()


@pytest.mark.asyncio
async def test_can_enable_sso_with_linked_identity():

    service = create_service()

    user = create_test_user(
        sso_enabled=False,
        identities=[create_test_identity()],
    )

    # First call retrieves the user.
    # Second call reloads the user after the update.
    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        True,
    )

    assert user.sso_enabled is True

    assert result.sso_enabled is True
    assert result.identity_linked is True
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


# ==========================================================
# DISABLE SSO POLICY
# ==========================================================

@pytest.mark.asyncio
async def test_can_disable_sso_with_linked_identity():

    service = create_service()

    user = create_test_user(
        sso_enabled=True,
        identities=[create_test_identity()],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        False,
    )

    assert user.sso_enabled is False

    # Disabling SSO must not remove the linked identity.
    assert len(user.external_identities) == 1

    assert result.sso_enabled is False
    assert result.identity_linked is True
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


@pytest.mark.asyncio
async def test_can_disable_sso_without_linked_identity():

    service = create_service()

    # Defensive recovery:
    # SSO is enabled, but the linked identity is missing.
    user = create_test_user(
        sso_enabled=True,
        identities=[],
    )

    service.repository.get_by_id.side_effect = [
        user,
        user,
    ]

    result = await service.update_user_sso(
        user.user_id,
        False,
    )

    assert user.sso_enabled is False

    assert result.sso_enabled is False
    assert result.identity_linked is False
    assert result.status == "updated"

    service.repository.update.assert_awaited_once_with(user)


# ==========================================================
# NO-CHANGE BEHAVIOR
# ==========================================================

@pytest.mark.asyncio
async def test_unchanged_sso_setting_does_not_update_database():

    service = create_service()

    user = create_test_user(
        sso_enabled=False,
        identities=[],
    )

    service.repository.get_by_id.return_value = user

    result = await service.update_user_sso(
        user.user_id,
        False,
    )

    assert result.sso_enabled is False
    assert result.identity_linked is False
    assert result.status == "unchanged"

    service.repository.update.assert_not_awaited()


# ==========================================================
# USER RESPONSE IDENTITY STATUS
# ==========================================================

@pytest.mark.asyncio
async def test_user_response_reports_linked_identity():

    service = create_service()

    user = create_test_user(
        identities=[create_test_identity()],
    )

    result = await service._build_user_response(
        user,
        "found",
    )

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
