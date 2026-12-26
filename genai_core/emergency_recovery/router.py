from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from emergency_recovery.schemas import (
    EmergencyRecoveryRequest,
    EmergencyRecoveryResponse,
)
from emergency_recovery.service import (
    EmergencyRecoveryRejected,
    EmergencyRecoveryService,
)
from security.rate_limit import (
    limit_requests,
    login_failure_identity,
)


def create_emergency_recovery_router(
    get_db_dependency,
    rate_limit_secret: str,
):
    router = APIRouter(tags=["Emergency Recovery"])

    @router.post(
        "/auth/emergency-recovery",
        response_model=EmergencyRecoveryResponse,
    )
    async def emergency_admin_recovery(
        request: Request,
        payload: EmergencyRecoveryRequest,
        db: AsyncSession = Depends(get_db_dependency),
    ):
        email = payload.email.strip().lower()
        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        # Limit requests from one IP across all email addresses.
        await limit_requests(
            request,
            bucket="emergency-recovery-ip",
            identity="requests",
            limit=10,
            window_seconds=900,
        )

        # Limit attempts for this IP/email combination.
        # The identity is HMAC-derived; the email is not exposed in Redis.
        identity = login_failure_identity(
            client_ip,
            email,
            rate_limit_secret,
        )

        await limit_requests(
            request,
            bucket="emergency-recovery-account",
            identity=identity,
            limit=5,
            window_seconds=900,
        )

        service = EmergencyRecoveryService(db)

        try:
            return await service.create_admin_reset_link(
                email=email,
                recovery_code=payload.recovery_code,
                client_ip=client_ip,
            )

        except EmergencyRecoveryRejected as exc:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Recovery could not be completed. Check the recovery "
                    "information or contact your system administrator."
                ),
            ) from exc

    return router