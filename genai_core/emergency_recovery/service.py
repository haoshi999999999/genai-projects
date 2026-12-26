"""Break-glass recovery for existing administrator accounts."""

from __future__ import annotations

import hashlib
import hmac

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import (
    EmergencyRecoveryCredential,
    SecurityAuditEvent,
    User,
)
from password_setup.service import PasswordSetupService


GENERIC_FAILURE_MESSAGE = (
    "Recovery could not be completed. Check the recovery information "
    "or contact your system administrator."
)


class EmergencyRecoveryRejected(Exception):
    """Raised when emergency recovery validation fails."""


def _code_digest(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


class EmergencyRecoveryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_admin_reset_link(
        self,
        *,
        email: str,
        recovery_code: str,
        client_ip: str | None,
    ) -> dict:
        """
        Validate the one-time recovery credential and issue a password
        reset link for an existing active administrator.

        Credential consumption, reset-token creation, and success auditing
        are committed together in one database transaction.
        """

        normalized_email = email.strip().lower()
        now = datetime.now(timezone.utc)
        target_user_id: UUID | None = None

        try:
            # 1. Lock the singleton recovery credential.
            credential_result = await self.db.execute(
                select(EmergencyRecoveryCredential)
                .where(
                    EmergencyRecoveryCredential.credential_id == 1
                )
                .with_for_update()
            )
            credential = credential_result.scalar_one_or_none()

            supplied_digest = _code_digest(recovery_code)

            # Compare hashes in constant time. If the credential is missing,
            # still perform a comparison to reduce timing differences.
            stored_digest = (
                credential.code_hash
                if credential is not None
                else "0" * 64
            )

            code_matches = hmac.compare_digest(
                supplied_digest,
                stored_digest,
            )

            if (
                credential is None
                or credential.consumed_at is not None
                or credential.expires_at <= now
                or not code_matches
            ):
                raise EmergencyRecoveryRejected(
                    "invalid_recovery_credential"
                )

            # 2. Find and lock the requested local account.
            user_result = await self.db.execute(
                select(User)
                .options(selectinload(User.role))
                .where(func.lower(User.email) == normalized_email)
                .with_for_update(of=User)
            )
            user = user_result.scalar_one_or_none()

            if user is None:
                raise EmergencyRecoveryRejected("user_not_found")

            target_user_id = user.user_id

            # 3. Recovery is restricted to existing, active administrators
            #    who have a local password and are not SSO-required.
            if not user.role or user.role.name != "admin":
                raise EmergencyRecoveryRejected("not_admin")

            if not user.is_active:
                raise EmergencyRecoveryRejected("inactive_user")

            if not user.password_hash:
                raise EmergencyRecoveryRejected("no_local_password")

            if user.sso_required:
                raise EmergencyRecoveryRejected("sso_required")

            # 4. Consume the recovery credential.
            credential.consumed_at = now

            # 5. Create a normal one-time password-reset link.
            #    The helper does not commit; this service owns the transaction.
            reset_result = await PasswordSetupService(
                self.db
            ).create_reset_link_in_transaction(user.user_id)

            # 6. Record successful recovery without storing the email,
            #    recovery code, or generated reset URL.
            self.db.add(
                SecurityAuditEvent(
                    event_type="emergency_admin_password_reset_link_created",
                    outcome="success",
                    target_user_id=user.user_id,
                    client_ip=client_ip,
                    details={
                        "method": "break_glass_recovery",
                    },
                )
            )

            # 7. Commit credential consumption, reset-token creation,
            #    and audit event atomically.
            await self.db.commit()

            return {
                "reset_url": reset_result["setup_url"],
                "expires_at": reset_result["expires_at"],
                "message": (
                    "A one-time password reset link has been generated."
                ),
            }

        except EmergencyRecoveryRejected as exc:
            await self.db.rollback()

            # Record the failure in a separate transaction. Do not include
            # the submitted email or recovery code in the audit details.
            self.db.add(
                SecurityAuditEvent(
                    event_type="emergency_admin_password_reset_rejected",
                    outcome="failure",
                    target_user_id=target_user_id,
                    client_ip=client_ip,
                    details={
                        "reason": str(exc),
                    },
                )
            )

            try:
                await self.db.commit()
            except Exception:
                await self.db.rollback()

            # The caller receives the same public error for every rejection.
            raise EmergencyRecoveryRejected(
                "recovery_rejected"
            ) from exc

        except Exception:
            await self.db.rollback()
            raise
