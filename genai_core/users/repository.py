from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from db.models import User, Role, Session, Message, UserMFA


class UserRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str):
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role),
                     selectinload(User.external_identities))
            .where(User.email == email)
        )

        return result.scalar_one_or_none()

    async def get_by_id(self, user_id):
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role),
                     selectinload(User.external_identities))
            .where(User.user_id == user_id)
        )

        return result.scalar_one_or_none()

    async def list_all(self):
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role),
                     selectinload(User.external_identities))
            .order_by(User.email)
        )

        return result.scalars().all()

    async def get_role_by_name(self, role_name: str):
        result = await self.db.execute(
            select(Role).where(Role.name == role_name)
        )

        return result.scalar_one_or_none()

    async def count_admins(self) -> int:
        result = await self.db.execute(
            select(func.count(User.user_id))
            .join(Role, User.role_id == Role.role_id)
            .where(
                Role.name == "admin",
                User.is_active.is_(True),
            )
        )

        return result.scalar_one()

    async def create(
        self,
        email: str,
        password_hash: str,
        role_id: int
    ):
        user = User(
            email=email,
            password_hash=password_hash,
            role_id=role_id
        )

        self.db.add(user)

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def update(self, user: User):

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def delete(self, user: User):

        try:

            # 1. Delete messages belonging to this user's sessions.
            await self.db.execute(
                delete(Message).where(
                    Message.session_id.in_(
                        select(Session.id).where(
                            Session.user_id == user.user_id
                        )
                    )
                )
            )

            # 2. Delete the user's sessions.
            await self.db.execute(
                delete(Session).where(
                    Session.user_id == user.user_id
                )
            )

            # 3. Delete the user account.
            await self.db.delete(user)

            # Commit all database deletions together.
            await self.db.commit()

            return True

        except Exception:

            await self.db.rollback()

            raise

    async def get_mfa_enabled(self, user_id) -> bool:
        result = await self.db.execute(
            select(UserMFA.mfa_enabled)
            .where(UserMFA.user_id == user_id)
        )

        return result.scalar_one_or_none() is True
