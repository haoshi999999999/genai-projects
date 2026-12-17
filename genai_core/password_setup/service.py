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


def _build_setup_url(token: str) -> str:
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
        urlencode({"token": token}),
        "",
    ))


class PasswordSetupService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_setup_link(self, user_id: UUID) -> dict:
        # Generate and validate the URL before changing database state.
        raw_token = secrets.token_urlsafe(32)
        setup_url = _build_setup_url(raw_token)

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
                    detail="Cannot create a password setup link for an inactive account.",
                )

            if user.password_hash:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This account already has a local password.",
                )

            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(
                minutes=TOKEN_LIFETIME_MINUTES
            )

            # Revoke every outstanding token for this account.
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
                    expires_at=expires_at,
                )
            )

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        return {
            "setup_url": setup_url,
            "expires_at": expires_at,
        }

    async def complete_setup(
        self,
        token: str,
        password: str,
    ) -> dict:

        if not token or not password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid setup token and password are required.",
            )

        validate_password(password)

        digest = _token_digest(token)

        try:
            # First read identifies the account. The token is revalidated
            # under lock below before it can be consumed.
            initial_result = await self.db.execute(
                select(PasswordSetupToken).where(
                    PasswordSetupToken.token_hash == digest
                )
            )
            initial_record = initial_result.scalar_one_or_none()

            if initial_record is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password setup link is invalid or has expired.",
                )

            # Lock order is always User first, then PasswordSetupToken.
            user_result = await self.db.execute(
                select(User)
                .where(User.user_id == initial_record.user_id)
                .with_for_update()
            )
            user = user_result.scalar_one_or_none()

            if user is None or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This password setup link is invalid or has expired.",
                )

            if user.password_hash:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A local password has already been configured.",
                )

            # Re-read and lock the token after acquiring the user lock.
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
                    detail="This password setup link is invalid or has expired.",
                )

            user.password_hash = hash_password(password)
            record.consumed_at = now

            # SSO policy fields are intentionally unchanged.
            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        return {
            "message": "Password successfully configured. You can now return to the login page."
        }
