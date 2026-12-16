from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call

from uuid import uuid4

import pytest

from fastapi import HTTPException

from users.service import UserService


# ==========================================================
# TEST HELPERS
# ==========================================================

def create_test_user(
    email="test-user@example.test",
    role_name="user",
    sso_access_allowed=False,
    sso_required=False,
):
    return SimpleNamespace(
        user_id=uuid4(),
        email=email,
        role=SimpleNamespace(name=role_name),
        sso_access_allowed=sso_access_allowed,
        sso_required=sso_required,
    )


def create_service():

    service = UserService(
        db=Mock(),
        document_manager=Mock(),
    )

    service.repository = Mock()

    service.repository.get_by_email = AsyncMock()
    service.repository.get_by_id = AsyncMock()
    service.repository.count_admins = AsyncMock()
    service.repository.delete = AsyncMock()

    return service


# ==========================================================
# SUCCESSFUL ACCOUNT DELETION
# ==========================================================

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sso_access_allowed,sso_required",
    [(False, False), (True, True)],
    ids=["password-user", "sso-user"],
)
async def test_delete_user_success(sso_access_allowed, sso_required):

    service = create_service()

    user = create_test_user(
        email="test-user@example.test",
        sso_access_allowed=sso_access_allowed,
        sso_required=sso_required,
    )

    service.repository.get_by_email.return_value = user

    result = await service.delete_user(
        "TEST-USER@example.test"
    )

    assert result.email == "test-user@example.test"
    assert result.status == "deleted"

    service.repository.delete.assert_awaited_once_with(user)

    service.document_manager.delete_user_store.assert_called_once_with(
        "test-user@example.test"
    )


# ==========================================================
# DATABASE DELETION FAILURE
# ==========================================================

@pytest.mark.asyncio
async def test_database_failure_prevents_document_cleanup():

    service = create_service()

    user = create_test_user()

    service.repository.get_by_email.return_value = user

    service.repository.delete.side_effect = RuntimeError(
        "Simulated database deletion failure"
    )

    with pytest.raises(HTTPException) as exc_info:

        await service.delete_user(user.email)

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Account deletion failed."

    # Documents must remain untouched if database deletion fails.
    service.document_manager.delete_user_store.assert_not_called()


# ==========================================================
# DOCUMENT CLEANUP FAILURE
# ==========================================================

@pytest.mark.asyncio
async def test_document_cleanup_failure_does_not_fail_account_deletion():

    service = create_service()

    user = create_test_user()

    service.repository.get_by_email.return_value = user

    service.document_manager.delete_user_store.side_effect = RuntimeError(
        "Simulated document cleanup failure"
    )

    result = await service.delete_user(user.email)

    # Account deletion remains successful.
    assert result.email == user.email
    assert result.status == "deleted"

    service.repository.delete.assert_awaited_once_with(user)

    service.document_manager.delete_user_store.assert_called_once_with(
        user.email
    )


# ==========================================================
# LAST ADMINISTRATOR PROTECTION
# ==========================================================

@pytest.mark.asyncio
async def test_cannot_delete_last_administrator():

    service = create_service()

    admin = create_test_user(
        email="admin@example.test",
        role_name="admin",
    )

    service.repository.get_by_email.return_value = admin
    service.repository.count_admins.return_value = 1

    with pytest.raises(HTTPException) as exc_info:

        await service.delete_user(admin.email)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Cannot delete the last administrator."
    )

    service.repository.delete.assert_not_awaited()
    service.document_manager.delete_user_store.assert_not_called()


# ==========================================================
# ADMINISTRATOR SELF-DELETION PROTECTION
# ==========================================================

@pytest.mark.asyncio
async def test_admin_cannot_delete_own_account():

    service = create_service()

    admin_id = uuid4()

    with pytest.raises(HTTPException) as exc_info:

        await service.delete_user_by_id(
            user_id=admin_id,
            current_admin_id=admin_id,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Administrators cannot delete their own accounts through this endpoint."
    )

    # The target account should never be retrieved.
    service.repository.get_by_id.assert_not_awaited()

    service.repository.delete.assert_not_awaited()

    service.document_manager.delete_user_store.assert_not_called()
