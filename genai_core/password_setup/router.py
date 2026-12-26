from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User
from password_setup.schemas import (
    PasswordSetupLinkResponse,
    PasswordSetupCompleteRequest,
    PasswordSetupCompleteResponse,
)
from password_setup.service import PasswordSetupService


def create_password_setup_router(
    get_db_dependency,
    require_admin_dependency,
):
    router = APIRouter(tags=["Password Setup"])

    @router.post(
        "/users/{user_id}/password-setup",
        response_model=PasswordSetupLinkResponse,
    )
    async def create_password_setup_link(
        user_id: UUID,
        current_admin: User = Depends(require_admin_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        service = PasswordSetupService(db)

        return await service.create_setup_link(user_id)

    @router.post(
        "/users/{user_id}/password-reset",
        response_model=PasswordSetupLinkResponse,
    )
    async def create_password_reset_link(
        user_id: UUID,
        current_admin: User = Depends(require_admin_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        service = PasswordSetupService(db)

        return await service.create_reset_link(user_id)

    @router.post(
        "/auth/password-setup/complete",
        response_model=PasswordSetupCompleteResponse,
    )
    async def complete_password_setup(
        request: PasswordSetupCompleteRequest,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        service = PasswordSetupService(db)

        return await service.complete_setup(
            token=request.token,
            password=request.password,
        )

    return router