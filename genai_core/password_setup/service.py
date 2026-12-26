import hashlib
import os
import secrets

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit, urlunsplit
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import PasswordSetupToken, User
from users.security import hash_password
from security.password_policy import validate_password


TOKEN_LIFETIME_MINUTES = 30


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _build_setup_url(token: str, purpose: str) -> str:
    base_url = os.getenv(
        "PASSWORD_SETUP_FRONTEND_URL",
        "http://localhost:5173/password-setup",
    ).strip()

    parsed = urlsplit(base_url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password setup URL configuration is invalid.",
        )

    return urlunsplit((
        parsed.scheme,
        parsed.netloc,
        parsed.path.rstrip("/"),
        urlencode({
            "token": token,
            "mode": purpose,
        }),
        "",
    ))


class PasswordSetupService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _create_password_link(
        self,
        user_id: UUID,
        purpose: str,
        *,
        commit: bool = True,
    ) -> dict:

        raw_token = secrets.token_urlsafe(32)
        setup_url = _build_setup_url(raw_token, purpose)

        try:
            user_result = await self.db.execute(
                select(User)
                .where(User.user_id == user_id)
                .with_for_update()
            )
            user = user_result.scalar_one_or_none()

            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found.",
                )

            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot create a password link for an inactive account.",
                )

            if purpose == "setup":
                if user.password_hash:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This account already has a local password.",
                    )

            elif purpose == "reset":
                if not user.password_hash:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This account does not have a local password to reset.",
                    )

                if user.sso_required:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "This account requires SSO. "
                            "Reset its password through the identity provider."
                        ),
                    )

            else:
                raise ValueError("Unsupported password link purpose.")

            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(
                minutes=TOKEN_LIFETIME_MINUTES
            )

            # Revoke all outstanding setup/reset links for this user.
            existing_result = await self.db.execute(
                select(PasswordSetupToken).where(
                    PasswordSetupToken.user_id == user_id,
                    PasswordSetupToken.consumed_at.is_(None),
                    PasswordSetupToken.revoked_at.is_(None),
                )
            )

            for existing in existing_result.scalars().all():
                existing.revoked_at = now

            self.db.add(
                PasswordSetupToken(
                    user_id=user_id,
                    token_hash=_token_digest(raw_token),
                    purpose=purpose,
                    expires_at=expires_at,
                )
            )

            # Normal admin operations commit here.
            # Emergency recovery leaves commit/rollback to its caller.
            if commit:
                await self.db.commit()

        except Exception:
            # Only roll back when this method owns the transaction.
            # With commit=False, the calling recovery service owns it.
            if commit:
                await self.db.rollback()
            raise

        return {
            "setup_url": setup_url,
            "expires_at": expires_at,
        }

    async def create_setup_link(self, user_id: UUID) -> dict:
        return await self._create_password_link(
            user_id=user_id,
            purpose="setup",
            commit=True,
        )

    async def create_reset_link(self, user_id: UUID) -> dict:
        return await self._create_password_link(
            user_id=user_id,
            purpose="reset",
            commit=True,
        )

    async def create_reset_link_in_transaction(
        self,
        user_id: UUID,
    ) -> dict:
        """
        Create a password-reset link without committing.

        The caller must commit or roll back the transaction.
        Intended for atomic emergency administrator recovery.
        """
        return await self._create_password_link(
            user_id=user_id,
            purpose="reset",
            commit=False,
        )

    async def complete_setup(
        self,
        token: str,
        password: str,
    ) -> dict:

        if not token or not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid password link and password are required.",
            )

        validate_password(password)
        digest = _token_digest(token)

        try:
            # Initial lookup identifies the account.
            initial_result = await self.db.execute(
                select(PasswordSetupToken).where(
                    PasswordSetupToken.token_hash == digest
                )
            )
            initial_record = initial_result.scalar_one_or_none()

            if initial_record is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password link is invalid or has expired.",
                )

            # Always acquire locks in this order:
            # 1. User
            # 2. PasswordSetupToken
            user_result = await self.db.execute(
                select(User)
                .where(User.user_id == initial_record.user_id)
                .with_for_update()
            )
            user = user_result.scalar_one_or_none()

            if user is None or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password link is invalid or has expired.",
                )

            # Re-read and lock token after acquiring the user lock.
            token_result = await self.db.execute(
                select(PasswordSetupToken)
                .where(PasswordSetupToken.token_hash == digest)
                .with_for_update()
            )
            record = token_result.scalar_one_or_none()

            now = datetime.now(timezone.utc)

            if (
                record is None
                or record.user_id != user.user_id
                or record.consumed_at is not None
                or record.revoked_at is not None
                or record.expires_at <= now
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password link is invalid or has expired.",
                )

            if record.purpose == "setup":
                if user.password_hash:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="A local password has already been configured.",
                    )

                success_message = (
                    "Password successfully configured. "
                    "You can now return to the login page."
                )

            elif record.purpose == "reset":
                if not user.password_hash:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This account no longer has a local password.",
                    )

                if user.sso_required:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "This account requires SSO. "
                            "Use your identity provider to manage your password."
                        ),
                    )

                success_message = (
                    "Password successfully reset. "
                    "You can now return to the login page."
                )

            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password link has an unsupported purpose.",
                )

            user.password_hash = hash_password(password)
            record.consumed_at = now

            # Do not change SSO settings or linked external identities.
            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        return {"message": success_message}