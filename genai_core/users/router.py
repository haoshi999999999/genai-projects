from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from db.models import User
from users.schemas import (
    UserResponse,
    UpdateUserRequest,
    DeleteUserResponse,
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
    UpdateUserSSORequest,
)
from users.service import UserService


def create_users_router(
    get_current_user_dependency,
    require_admin_dependency,
    get_db_dependency,
    document_manager
):

    router = APIRouter(
        prefix="/users",
        tags=["Users"]
    )

    # ==========================================
    # ADMIN ENDPOINTS
    # ==========================================

    @router.get(
        "/",
        response_model=list[UserResponse]
    )
    async def list_all_users(
        current_admin: User = Depends(
            require_admin_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.list_users()

    @router.patch(
        "/{user_id}/role",
        response_model=UserResponse
    )
    async def update_user_role(
        user_id: UUID,
        request: UpdateUserRoleRequest,
        current_admin: User = Depends(
            require_admin_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.update_user_role(
            user_id=user_id,
            new_role=request.role,
            current_admin_id=current_admin.user_id
        )


    @router.patch(
        "/{user_id}/status",
        response_model=UserResponse
    )
    async def update_user_status(
        user_id: UUID,
        request: UpdateUserStatusRequest,
        current_admin: User = Depends(
            require_admin_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.update_user_status(
            user_id=user_id,
            is_active=request.is_active,
            current_admin_id=current_admin.user_id
        )

    @router.patch(
        "/{user_id}/sso",
        response_model=UserResponse
    )
    async def update_user_sso(
        user_id: UUID,
        request: UpdateUserSSORequest,
        current_admin: User = Depends(
            require_admin_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.update_user_sso(
            user_id=user_id,
            sso_access_allowed=request.sso_access_allowed,
            sso_required=request.sso_required,
        )



    # ==========================================
    # SELF-SERVICE ENDPOINTS
    # ==========================================

    @router.get(
        "/me",
        response_model=UserResponse
    )
    async def get_my_account(
        current_user: User = Depends(
            get_current_user_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.get_user(
            current_user.email
        )

    @router.patch(
        "/me",
        response_model=UserResponse
    )
    async def update_my_account(
        request: UpdateUserRequest,
        current_user: User = Depends(
            get_current_user_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.update_user(
            current_user.email,
            request
        )

    @router.delete(
        "/me",
        response_model=DeleteUserResponse
    )
    async def delete_my_account(
        current_user: User = Depends(
            get_current_user_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.delete_user(
            current_user.email
        )

    # ==========================================
    # ADMIN DELETE USER ENDPOINT
    # ==========================================

    @router.delete(
        "/{user_id}",
        response_model=DeleteUserResponse
    )
    async def delete_user_by_id(
        user_id: UUID,
        current_admin: User = Depends(
            require_admin_dependency
        ),
        db: AsyncSession = Depends(
            get_db_dependency
        )
    ):

        service = UserService(
            db,
            document_manager
        )

        return await service.delete_user_by_id(
            user_id=user_id,
            current_admin_id=current_admin.user_id
        )

    return router