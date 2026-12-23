from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import (
    ExternalIdentity,
    Role,
    SSOExchangeCode,
    SSOTransaction,
    User,
)


class EmailAlreadyExistsError(Exception):
    """An SSO identity cannot be provisioned because its email already exists."""


class DefaultRoleNotFoundError(Exception):
    """The required local default user role does not exist."""


class IdentityAlreadyLinkedError(Exception):
    """The external identity is already linked to another local account."""


class LinkTargetUnavailableError(Exception):
    """The local account is unavailable for identity linking."""


class SSORepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ---------------------------------------------------------
    # OIDC authorization transactions
    # ---------------------------------------------------------

    async def create_transaction(
        self,
        provider_name: str,
        issuer: str,
        state_hash: str,
        nonce: str,
        code_verifier_encrypted: str,
        browser_binding_hash: str,
        redirect_uri: str,
        expires_at: datetime,
        purpose: str = "login",
        user_id: Optional[UUID] = None,
    ) -> SSOTransaction:
        if purpose not in {"login", "link"}:
            raise ValueError("Invalid SSO transaction purpose.")

        if purpose == "link" and user_id is None:
            raise ValueError(
                "A user ID is required for identity-linking transactions."
            )

        if purpose == "login" and user_id is not None:
            raise ValueError(
                "Login transactions cannot be bound to a local user."
            )

        transaction = SSOTransaction(
            provider_name=provider_name,
            issuer=issuer,
            purpose=purpose,
            user_id=user_id,
            state_hash=state_hash,
            nonce=nonce,
            code_verifier_encrypted=code_verifier_encrypted,
            browser_binding_hash=browser_binding_hash,
            redirect_uri=redirect_uri,
            expires_at=expires_at,
        )

        self.db.add(transaction)
        await self.db.flush()
        return transaction

    async def get_transaction_by_state_hash(
        self,
        state_hash: str,
    ) -> Optional[SSOTransaction]:
        statement = select(SSOTransaction).where(
            SSOTransaction.state_hash == state_hash
        )

        result = await self.db.execute(statement)
        return result.scalar_one_or_none()

    async def consume_transaction(
        self,
        state_hash: str,
        browser_binding_hash: str,
        provider_name: str,
        issuer: str,
        now: Optional[datetime] = None,
    ) -> Optional[SSOTransaction]:
        if now is None:
            now = datetime.now(timezone.utc)

        statement = (
            update(SSOTransaction)
            .where(
                SSOTransaction.state_hash == state_hash,
                SSOTransaction.browser_binding_hash == browser_binding_hash,
                SSOTransaction.provider_name == provider_name,
                SSOTransaction.issuer == issuer,
                SSOTransaction.consumed_at.is_(None),
                SSOTransaction.expires_at > now,
            )
            .values(consumed_at=now)
            .returning(SSOTransaction)
            .execution_options(
                synchronize_session=False,
                populate_existing=True,
            )
        )

        result = await self.db.execute(statement)
        return result.scalar_one_or_none()

    async def delete_expired_transactions(
        self,
        now: Optional[datetime] = None,
    ) -> int:
        if now is None:
            now = datetime.now(timezone.utc)

        statement = delete(SSOTransaction).where(
            SSOTransaction.expires_at <= now
        )

        result = await self.db.execute(statement)
        return result.rowcount or 0

    # ---------------------------------------------------------
    # External identity resolution
    # ---------------------------------------------------------

    async def get_user_by_external_identity(
        self,
        issuer: str,
        subject: str,
    ) -> Optional[User]:
        statement = (
            select(ExternalIdentity)
            .options(
                selectinload(ExternalIdentity.user).selectinload(User.role),
                selectinload(ExternalIdentity.user).selectinload(User.mfa),
            )
            .where(
                ExternalIdentity.issuer == issuer,
                ExternalIdentity.subject == subject,
            )
        )

        result = await self.db.execute(statement)
        identity = result.scalar_one_or_none()

        return identity.user if identity else None


    async def link_external_identity(
        self,
        user_id: UUID,
        issuer: str,
        subject: str,
    ) -> bool:
        """
        Link an OIDC identity to an existing local account.

        Returns:
            True: A new identity association was created.
            False: The identity was already linked to this user.

        Raises:
            LinkTargetUnavailableError:
                The local account does not exist or is disabled.

            IdentityAlreadyLinkedError:
                The external identity belongs to another account.

        This method flushes but does not commit.
        """

        user_statement = select(User.user_id).where(
            User.user_id == user_id,
            User.is_active.is_(True),
        )

        user_result = await self.db.execute(user_statement)

        if user_result.scalar_one_or_none() is None:
            raise LinkTargetUnavailableError(
                "The local account is unavailable."
            )

        identity_statement = select(ExternalIdentity).where(
            ExternalIdentity.issuer == issuer,
            ExternalIdentity.subject == subject,
        )

        identity_result = await self.db.execute(identity_statement)
        existing_identity = identity_result.scalar_one_or_none()

        if existing_identity is not None:
            if existing_identity.user_id == user_id:
                return False

            raise IdentityAlreadyLinkedError(
                "This external identity belongs to another account."
            )

        identity = ExternalIdentity(
            user_id=user_id,
            issuer=issuer,
            subject=subject,
        )

        self.db.add(identity)
        await self.db.flush()

        return True

    # ---------------------------------------------------------
    # SSO user provisioning
    # ---------------------------------------------------------

    async def create_sso_user(
        self,
        email: str,
        issuer: str,
        subject: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> User:
        """
        Create a local passwordless user and attach an external identity.

        This method flushes but deliberately does not commit.
        The caller owns the transaction.

        Existing email accounts are never automatically linked.
        """

        normalized_email = email.strip().lower()

        existing_user_statement = select(User.user_id).where(
            func.lower(User.email) == normalized_email
        )

        existing_user_result = await self.db.execute(
            existing_user_statement
        )

        if existing_user_result.scalar_one_or_none() is not None:
            raise EmailAlreadyExistsError(
                "An account with this email already exists. "
                "Explicit account linking is required."
            )

        role_statement = select(Role).where(Role.name == "user")
        role_result = await self.db.execute(role_statement)
        default_role = role_result.scalar_one_or_none()

        if default_role is None:
            raise DefaultRoleNotFoundError(
                "The default 'user' role is not configured."
            )

        user = User(
            email=normalized_email,
            password_hash=None,
            first_name=first_name,
            last_name=last_name,
            role_id=default_role.role_id,
            sso_access_allowed=True,
            sso_required=True,
        )

        self.db.add(user)
        await self.db.flush()

        identity = ExternalIdentity(
            user_id=user.user_id,
            issuer=issuer,
            subject=subject,
        )

        self.db.add(identity)
        await self.db.flush()

        # Load the relationships required by the authentication flow.
        statement = (
            select(User)
            .options(
                selectinload(User.role),
                selectinload(User.mfa),
            )
            .where(User.user_id == user.user_id)
        )

        result = await self.db.execute(statement)
        return result.scalar_one()

    # ---------------------------------------------------------
    # Single-use GenAI Core session exchange codes
    # ---------------------------------------------------------

    async def create_exchange_code(
        self,
        user_id: UUID,
        code_hash: str,
        expires_at: datetime,
    ) -> SSOExchangeCode:
        exchange_code = SSOExchangeCode(
            user_id=user_id,
            code_hash=code_hash,
            expires_at=expires_at,
        )

        self.db.add(exchange_code)
        await self.db.flush()

        return exchange_code

    async def consume_exchange_code(
        self,
        code_hash: str,
        now: Optional[datetime] = None,
    ) -> Optional[User]:
        """
        Atomically consume an exchange code and return its local user.

        Concurrent requests cannot successfully consume the same code.
        The caller must commit the transaction before issuing a session.
        """

        if now is None:
            now = datetime.now(timezone.utc)

        statement = (
            update(SSOExchangeCode)
            .where(
                SSOExchangeCode.code_hash == code_hash,
                SSOExchangeCode.consumed_at.is_(None),
                SSOExchangeCode.expires_at > now,
            )
            .values(consumed_at=now)
            .returning(SSOExchangeCode.user_id)
        )

        result = await self.db.execute(statement)
        user_id = result.scalar_one_or_none()

        if user_id is None:
            return None

        user_statement = (
            select(User)
            .options(
                selectinload(User.role),
                selectinload(User.mfa),
            )
            .where(User.user_id == user_id)
        )

        user_result = await self.db.execute(user_statement)
        return user_result.scalar_one_or_none()

    async def delete_expired_exchange_codes(
        self,
        now: Optional[datetime] = None,
    ) -> int:
        if now is None:
            now = datetime.now(timezone.utc)

        statement = delete(SSOExchangeCode).where(
            SSOExchangeCode.expires_at <= now
        )

        result = await self.db.execute(statement)
        return result.rowcount or 0
