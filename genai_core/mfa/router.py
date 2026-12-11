from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User

from mfa.service import (
    start_mfa_enrollment,
    confirm_mfa_enrollment,
    get_mfa_status,
    disable_mfa,
    generate_recovery_codes,
    admin_reset_mfa,
    MFAConfigurationNotFoundError,
    MFANotEnabledError,
)

from mfa.schemas import (
    ConfirmMFAEnrollmentRequest,
    MFAEnrollmentResponse,
    MFAEnrollmentStatusResponse,
    MFAStatusResponse,
    DisableMFARequest,
    RegenerateRecoveryCodesRequest,
    RecoveryCodesResponse,
)


def create_mfa_router(
    get_current_user_dependency,
    require_admin_dependency,
    get_db_dependency,
):
    router = APIRouter(
        prefix="/mfa",
        tags=["Multi-Factor Authentication"],
    )

    # ---------------------------------------------------------
    # Start MFA enrollment
    # ---------------------------------------------------------
    @router.post(
        "/enroll",
        response_model=MFAEnrollmentResponse,
    )
    async def enroll_mfa(
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        try:
            return await start_mfa_enrollment(
                db=db,
                user_id=current_user.user_id,
                user_email=current_user.email,
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

    # ---------------------------------------------------------
    # Confirm MFA enrollment
    # ---------------------------------------------------------
    @router.post(
        "/confirm-enrollment",
        response_model=MFAEnrollmentStatusResponse,
    )
    async def confirm_enrollment(
        request: ConfirmMFAEnrollmentRequest,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        try:
            return await confirm_mfa_enrollment(
                db=db,
                user_id=current_user.user_id,
                code=request.code,
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

    # ---------------------------------------------------------
    # Get MFA status
    # ---------------------------------------------------------
    @router.get(
        "/status",
        response_model=MFAStatusResponse,
    )
    async def get_status(
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        return await get_mfa_status(
            db=db,
            user_id=current_user.user_id,
        )

    # ---------------------------------------------------------
    # Disable MFA
    # ---------------------------------------------------------
    @router.post(
        "/disable",
        response_model=MFAEnrollmentStatusResponse,
    )
    async def disable_user_mfa(
        request: DisableMFARequest,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        try:
            return await disable_mfa(
                db=db,
                user_id=current_user.user_id,
                code=request.code,
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

    # ---------------------------------------------------------
    # Regenerate recovery codes
    # ---------------------------------------------------------
    @router.post(
        "/recovery-codes/regenerate",
        response_model=RecoveryCodesResponse,
    )
    async def regenerate_recovery_codes_endpoint(
        request: RegenerateRecoveryCodesRequest,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        try:
            recovery_codes = await generate_recovery_codes(
                db=db,
                user_id=current_user.user_id,
                code=request.code,
            )

            return {
                "recovery_codes": recovery_codes,
            }

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

    # ---------------------------------------------------------
    # Administrator MFA reset
    # ---------------------------------------------------------
    @router.post(
        "/admin-reset/{user_id}",
        response_model=MFAEnrollmentStatusResponse,
    )
    async def admin_reset_user_mfa(
        user_id: UUID,
        admin_user: User = Depends(require_admin_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        # Prevent administrators from resetting their own MFA.
        if admin_user.user_id == user_id:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Administrators cannot reset their own MFA "
                    "through this endpoint."
                ),
            )

        try:
            return await admin_reset_mfa(
                db=db,
                user_id=user_id,
            )

        except MFAConfigurationNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail=str(exc),
            )

        except MFANotEnabledError as exc:
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

    return router