import logging

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from users.interfaces import IUserService
from users.repository import UserRepository
from users.schemas import (
    CreateUserRequest,
    UserResponse,
    UpdateUserRequest,
    DeleteUserResponse,
)
from users.security import hash_password


logger = logging.getLogger(__name__)


class UserService(IUserService):

    def __init__(
        self,
        db: AsyncSession,
        document_manager
    ):
        self.repository = UserRepository(db)
        self.document_manager = document_manager

    async def _build_user_response(
        self,
        user,
        response_status: str
    ) -> UserResponse:

        # Retrieve the user's MFA enrollment status.
        mfa_enabled = await self.repository.get_mfa_enabled(
            user.user_id
        )

        return UserResponse(
            user_id=user.user_id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            role=user.role.name,
            is_active=user.is_active,
            sso_enabled=user.sso_enabled,
            identity_linked=any(
                identity.issuer and identity.subject
                for identity in user.external_identities
            ),
            mfa_enabled=mfa_enabled,
            status=response_status
        )

    async def create_user(
        self,
        request: CreateUserRequest
    ) -> UserResponse:

        email = request.email.strip().lower()

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is required."
            )

        if not request.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required."
            )

        # Check whether the account already exists.
        existing_user = await self.repository.get_by_email(email)

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already exists."
            )

        # Public account creation always receives the standard user role.
        default_role = await self.repository.get_role_by_name("user")

        if not default_role:
            logger.error(
                "Default user role was not found in the database."
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Default user role is not configured."
            )

        hashed_password = hash_password(request.password)

        # Create the account with its assigned role.
        await self.repository.create(
            email=email,
            password_hash=hashed_password,
            role_id=default_role.role_id
        )

        # Reload the user to retrieve the eagerly loaded role relationship.
        user = await self.repository.get_by_email(email)

        return await self._build_user_response(
            user,
            "created"
        )

    async def get_user(
        self,
        email: str
    ) -> UserResponse:

        email = email.strip().lower()

        user = await self.repository.get_by_email(email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        return await self._build_user_response(
            user,
            "found"
        )

    async def list_users(self) -> list[UserResponse]:

        users = await self.repository.list_all()

        responses = []

        for user in users:
            response = await self._build_user_response(
                user,
                "found"
            )

            responses.append(response)

        return responses

    async def update_user_role(
        self,
        user_id: UUID,
        new_role: str,
        current_admin_id: UUID
    ) -> UserResponse:

        # 1. Validate the requested role.
        new_role = new_role.strip().lower()

        if new_role not in ("user", "admin"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Allowed roles: user, admin."
            )

        # 2. Retrieve the target account.
        user = await self.repository.get_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        # Prevent administrators from demoting their own account.
        if (
            user.user_id == current_admin_id
            and user.role.name == "admin"
            and new_role == "user"
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot demote their own accounts."
            )

        # 3. Retrieve the requested role.
        role = await self.repository.get_role_by_name(new_role)

        if not role:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Requested role is not configured."
            )

        # 4. Avoid unnecessary database updates.
        if user.role.name == new_role:
            return await self._build_user_response(
                user,
                "unchanged"
            )

        # 5. Prevent demoting the last active administrator.
        if user.role.name == "admin" and new_role == "user":

            admin_count = await self.repository.count_admins()

            if admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot demote the last active administrator."
                )

        # 6. Update the user's role.
        user.role_id = role.role_id

        await self.repository.update(user)

        # 7. Reload the user with the role relationship.
        user = await self.repository.get_by_id(user_id)

        return await self._build_user_response(
            user,
            "updated"
        )

    async def update_user_sso(
        self,
        user_id: UUID,
        sso_enabled: bool,
    ) -> UserResponse:

        user = await self.repository.get_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        if sso_enabled and not any(
            identity.issuer and identity.subject
            for identity in user.external_identities
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Cannot require SSO because this user "
                    "does not have a linked identity."
                )
            )

        if user.sso_enabled == sso_enabled:
            return await self._build_user_response(
                user,
                "unchanged"
            )

        # Change SSO eligibility only.
        # Preserve the existing external identity.
        user.sso_enabled = sso_enabled

        await self.repository.update(user)

        user = await self.repository.get_by_id(user_id)

        return await self._build_user_response(
            user,
            "updated"
        )

    async def update_user_status(
        self,
        user_id: UUID,
        is_active: bool,
        current_admin_id: UUID
    ) -> UserResponse:

        # 1. Prevent administrators from disabling themselves.
        if user_id == current_admin_id and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot disable their own accounts."
            )

        # 2. Retrieve the target account.
        user = await self.repository.get_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        # 3. Avoid unnecessary database updates.
        if user.is_active == is_active:
            return await self._build_user_response(
                user,
                "unchanged"
            )

        # 4. Protect the last active administrator.
        if user.role.name == "admin" and not is_active:

            admin_count = await self.repository.count_admins()

            if admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot disable the last active administrator."
                )

        # 5. Update the account status.
        user.is_active = is_active

        await self.repository.update(user)

        # 6. Reload the user.
        user = await self.repository.get_by_id(user_id)

        return await self._build_user_response(
            user,
            "updated"
        )

    async def update_user(
        self,
        email: str,
        request: UpdateUserRequest
    ) -> UserResponse:

        email = email.strip().lower()

        user = await self.repository.get_by_email(email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        # Identify which fields the client actually submitted.
        updates = request.model_dump(exclude_unset=True)

        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one field must be provided."
            )

        # Update first name if supplied.
        if "first_name" in updates:

            first_name = updates["first_name"]

            if first_name is None or not first_name.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="First name cannot be empty."
                )

            if len(first_name.strip()) > 100:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="First name cannot exceed 100 characters."
                )

            user.first_name = first_name.strip()

        # Update last name if supplied.
        if "last_name" in updates:

            last_name = updates["last_name"]

            if last_name is None or not last_name.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Last name cannot be empty."
                )

            if len(last_name.strip()) > 100:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Last name cannot exceed 100 characters."
                )

            user.last_name = last_name.strip()

        # Password changes are not permitted for SSO-only accounts.
        if "password" in updates:

            if user.sso_enabled:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Password changes are unavailable for SSO-only accounts."
                )

            password = updates["password"]

            if password is None or not password:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Password cannot be empty."
                )

            user.password_hash = hash_password(password)

        await self.repository.update(user)

        # Reload to ensure the role relationship is available.
        user = await self.repository.get_by_email(email)

        return await self._build_user_response(
            user,
            "updated"
        )

    async def delete_user(
        self,
        email: str
    ) -> DeleteUserResponse:

        email = email.strip().lower()

        user = await self.repository.get_by_email(email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        # Prevent deletion of the last administrator.
        if user.role.name == "admin":

            admin_count = await self.repository.count_admins()

            if admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete the last administrator."
                )

        # Step 1: Delete database records first.
        # The repository handles the transaction and rollback.
        try:

            await self.repository.delete(user)

        except Exception:

            logger.exception(
                "Database account deletion failed for user: %s",
                email
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Account deletion failed."
            )

        # Step 2: Clean up the private document store.
        # Database deletion has already committed successfully.
        try:

            self.document_manager.delete_user_store(email)

        except Exception:

            logger.exception(
                "Account deleted, but private document cleanup failed for: %s",
                email
            )

        return DeleteUserResponse(
            email=email,
            status="deleted"
        )

    async def delete_user_by_id(
        self,
        user_id: UUID,
        current_admin_id: UUID
    ) -> DeleteUserResponse:

        # 1. Prevent administrators from deleting themselves.
        if user_id == current_admin_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot delete their own accounts through this endpoint."
            )

        # 2. Retrieve the target account.
        user = await self.repository.get_by_id(user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        # 3. Protect the last administrator.
        if user.role.name == "admin":

            admin_count = await self.repository.count_admins()

            if admin_count <= 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete the last administrator."
                )

        email = user.email

        # 4. Delete database records first.
        try:

            await self.repository.delete(user)

        except Exception:

            logger.exception(
                "Database account deletion failed for user: %s",
                email
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Account deletion failed."
            )

        # 5. Clean up the private document store.
        try:

            self.document_manager.delete_user_store(email)

        except Exception:

            logger.exception(
                "Account deleted, but private document cleanup failed for: %s",
                email
            )

        return DeleteUserResponse(
            email=email,
            status="deleted"
        )