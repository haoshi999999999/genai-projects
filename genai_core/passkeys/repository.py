"""Database operations for WebAuthn credentials."""

from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import PasskeyCredential, User


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(
        select(User).where(User.email == email)
    )
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> User | None:
    return await db.get(User, user_id)


async def list_for_user(
    db: AsyncSession,
    user_id: UUID,
) -> list[PasskeyCredential]:
    result = await db.execute(
        select(PasskeyCredential)
        .where(PasskeyCredential.user_id == user_id)
        .order_by(PasskeyCredential.created_at.asc())
    )
    return list(result.scalars().all())


async def get_by_credential_id(
    db: AsyncSession,
    credential_id: bytes,
) -> PasskeyCredential | None:
    result = await db.execute(
        select(PasskeyCredential).where(
            PasskeyCredential.credential_id == credential_id
        )
    )
    return result.scalar_one_or_none()


async def add_credential(
    db: AsyncSession,
    credential: PasskeyCredential,
) -> None:
    db.add(credential)
    await db.commit()
    await db.refresh(credential)


async def delete_for_user(
    db: AsyncSession,
    *,
    user_id: UUID,
    passkey_id: UUID,
) -> bool:
    result = await db.execute(
        delete(PasskeyCredential).where(
            PasskeyCredential.user_id == user_id,
            PasskeyCredential.passkey_id == passkey_id,
        )
    )
    await db.commit()
    return bool(result.rowcount)
