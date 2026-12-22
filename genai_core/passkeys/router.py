from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User
from passkeys import service
from passkeys.schemas import (
    AuthenticatePasskeyRequest,
    CeremonyOptionsResponse,
    PasskeyCreatedResponse,
    PasskeyDeletedResponse,
    PasskeyListResponse,
    PasskeyLoginOptionsRequest,
    PasskeyLoginResponse,
    RegisterPasskeyRequest,
)
from security.rate_limit import limit_requests


def _get_redis(request: Request) -> Redis:
    redis_client = getattr(request.app.state, "redis", None)
    if redis_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Passkey sign-in is temporarily unavailable.",
        )
    return redis_client


def create_passkeys_router(
    *,
    get_current_user_dependency,
    get_db_dependency,
    access_token_factory,
):
    router = APIRouter(
        prefix="/passkeys",
        tags=["Passkeys"],
    )

    @router.get("", response_model=PasskeyListResponse)
    async def get_passkeys(
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        return await service.list_passkeys(db, current_user.user_id)

    @router.post(
        "/registration/options",
        response_model=CeremonyOptionsResponse,
    )
    async def get_registration_options(
        request: Request,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        if current_user.sso_required:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Passkey sign-in is unavailable when SSO is required for this account.",
            )
        await limit_requests(
            request,
            bucket="passkey-registration",
            identity="options",
            limit=10,
            window_seconds=900,
        )
        return await service.registration_options(
            db,
            _get_redis(request),
            user_id=current_user.user_id,
            email=current_user.email,
            display_name=" ".join(
                part
                for part in [current_user.first_name, current_user.last_name]
                if part
            ),
        )

    @router.post(
        "/registration/verify",
        response_model=PasskeyCreatedResponse,
    )
    async def verify_registration(
        request: Request,
        body: RegisterPasskeyRequest,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        if current_user.sso_required:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Passkey sign-in is unavailable when SSO is required for this account.",
            )
        await limit_requests(
            request,
            bucket="passkey-registration",
            identity="verify",
            limit=10,
            window_seconds=900,
        )
        return await service.register_credential(
            db,
            _get_redis(request),
            user_id=current_user.user_id,
            challenge_id=body.challenge_id,
            credential=body.credential,
            name=body.name,
        )

    @router.post(
        "/authentication/options",
        response_model=CeremonyOptionsResponse,
    )
    async def get_authentication_options(
        request: Request,
        body: PasskeyLoginOptionsRequest,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        await limit_requests(
            request,
            bucket="passkey-login",
            identity="options",
            limit=20,
            window_seconds=900,
        )
        return await service.authentication_options(
            db,
            _get_redis(request),
            email=body.email,
        )

    @router.post(
        "/authentication/verify",
        response_model=PasskeyLoginResponse,
    )
    async def verify_authentication(
        request: Request,
        body: AuthenticatePasskeyRequest,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        await limit_requests(
            request,
            bucket="passkey-login",
            identity="verify",
            limit=20,
            window_seconds=900,
        )
        return await service.authenticate_credential(
            db,
            _get_redis(request),
            challenge_id=body.challenge_id,
            credential=body.credential,
            access_token_factory=access_token_factory,
        )

    @router.delete(
        "/{passkey_id}",
        response_model=PasskeyDeletedResponse,
    )
    async def remove_passkey(
        passkey_id: UUID,
        current_user: User = Depends(get_current_user_dependency),
        db: AsyncSession = Depends(get_db_dependency),
    ):
        return await service.delete_passkey(
            db,
            user_id=current_user.user_id,
            passkey_id=passkey_id,
        )

    return router
