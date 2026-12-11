import asyncio
import hashlib
import uuid

from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

from db.database import DATABASE_URL
from db.models import (
    ExternalIdentity,
    Role,
    SSOExchangeCode,
    User,
)
from sso.repository import (
    EmailAlreadyExistsError,
    SSORepository,
)

from sqlalchemy.engine import make_url


TEST_DATABASE_URL = make_url(DATABASE_URL).set(
    database="genai_agent_test"
)


@pytest_asyncio.fixture
async def session_factory():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
    )

    factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    yield factory

    await engine.dispose()


async def get_test_user(session_factory):
    async with session_factory() as db:
        role_result = await db.execute(
            select(Role).where(Role.name == "user")
        )
        role = role_result.scalar_one_or_none()

        if role is None:
            pytest.skip("Default 'user' role is not seeded.")

        user = User(
            email=f"sso-test-{uuid.uuid4().hex}@example.test",
            password_hash=None,
            role_id=role.role_id,
        )

        db.add(user)
        await db.flush()

        user_id = user.user_id
        await db.commit()

        return user_id


async def delete_test_user(session_factory, user_id):
    async with session_factory() as db:
        await db.execute(
            delete(User).where(User.user_id == user_id)
        )
        await db.commit()


def make_code_hash():
    raw_code = uuid.uuid4().hex + uuid.uuid4().hex
    return hashlib.sha256(raw_code.encode("utf-8")).hexdigest()


@pytest.mark.asyncio
async def test_create_and_consume_exchange_code(session_factory):
    user_id = await get_test_user(session_factory)
    code_hash = make_code_hash()

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            await repository.create_exchange_code(
                user_id=user_id,
                code_hash=code_hash,
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=2),
            )

            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            user = await repository.consume_exchange_code(code_hash)

            assert user is not None
            assert user.user_id == user_id
            assert user.password_hash is None
            assert user.role is not None
            assert user.mfa is None

            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            second_result = await repository.consume_exchange_code(
                code_hash
            )

            assert second_result is None

    finally:
        await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_expired_exchange_code_is_rejected(session_factory):
    user_id = await get_test_user(session_factory)
    code_hash = make_code_hash()

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            await repository.create_exchange_code(
                user_id=user_id,
                code_hash=code_hash,
                expires_at=datetime.now(timezone.utc)
                - timedelta(minutes=1),
            )

            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            result = await repository.consume_exchange_code(
                code_hash
            )

            assert result is None

    finally:
        await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_concurrent_exchange_code_consumption(session_factory):
    user_id = await get_test_user(session_factory)
    code_hash = make_code_hash()

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            await repository.create_exchange_code(
                user_id=user_id,
                code_hash=code_hash,
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=2),
            )

            await db.commit()

        async def consume():
            async with session_factory() as db:
                repository = SSORepository(db)

                user = await repository.consume_exchange_code(
                    code_hash
                )

                await db.commit()
                return user is not None

        results = await asyncio.gather(
            consume(),
            consume(),
        )

        assert results.count(True) == 1
        assert results.count(False) == 1

    finally:
        await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_expired_exchange_codes_are_deleted(session_factory):
    user_id = await get_test_user(session_factory)
    expired_hash = make_code_hash()
    active_hash = make_code_hash()
    now = datetime.now(timezone.utc)

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            await repository.create_exchange_code(
                user_id=user_id,
                code_hash=expired_hash,
                expires_at=now - timedelta(minutes=1),
            )

            await repository.create_exchange_code(
                user_id=user_id,
                code_hash=active_hash,
                expires_at=now + timedelta(minutes=2),
            )

            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            count = await repository.delete_expired_exchange_codes(
                now=now
            )

            await db.commit()

            assert count >= 1

            expired = await db.execute(
                select(SSOExchangeCode).where(
                    SSOExchangeCode.code_hash == expired_hash
                )
            )

            active = await db.execute(
                select(SSOExchangeCode).where(
                    SSOExchangeCode.code_hash == active_hash
                )
            )

            assert expired.scalar_one_or_none() is None
            assert active.scalar_one_or_none() is not None

    finally:
        await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_external_identity_lookup(session_factory):
    user_id = await get_test_user(session_factory)
    issuer = "http://localhost:8081/realms/genai-core"
    subject = uuid.uuid4().hex

    try:
        async with session_factory() as db:
            identity = ExternalIdentity(
                user_id=user_id,
                issuer=issuer,
                subject=subject,
            )

            db.add(identity)
            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            user = await repository.get_user_by_external_identity(
                issuer=issuer,
                subject=subject,
            )

            assert user is not None
            assert user.user_id == user_id
            assert user.role is not None

            missing = await repository.get_user_by_external_identity(
                issuer=issuer,
                subject="unknown-subject",
            )

            assert missing is None

    finally:
        await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_sso_user_provisioning(session_factory):
    issuer = "http://localhost:8081/realms/genai-core"
    subject = uuid.uuid4().hex
    email = f"provision-{uuid.uuid4().hex}@example.test"

    user_id = None

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            user = await repository.create_sso_user(
                email=email,
                issuer=issuer,
                subject=subject,
                first_name="SSO",
                last_name="Test",
            )

            user_id = user.user_id

            assert user.email == email
            assert user.password_hash is None
            assert user.role.name == "user"
            assert user.first_name == "SSO"
            assert user.last_name == "Test"

            await db.commit()

        async with session_factory() as db:
            repository = SSORepository(db)

            resolved_user = (
                await repository.get_user_by_external_identity(
                    issuer=issuer,
                    subject=subject,
                )
            )

            assert resolved_user is not None
            assert resolved_user.user_id == user_id

    finally:
        if user_id is not None:
            await delete_test_user(session_factory, user_id)


@pytest.mark.asyncio
async def test_existing_email_is_not_automatically_linked(
    session_factory,
):
    user_id = await get_test_user(session_factory)

    try:
        async with session_factory() as db:
            existing_user = await db.get(User, user_id)
            email = existing_user.email

        async with session_factory() as db:
            repository = SSORepository(db)

            with pytest.raises(EmailAlreadyExistsError):
                await repository.create_sso_user(
                    email=email,
                    issuer="http://localhost:8081/realms/genai-core",
                    subject=uuid.uuid4().hex,
                )

            await db.rollback()

        async with session_factory() as db:
            identities = await db.execute(
                select(ExternalIdentity).where(
                    ExternalIdentity.user_id == user_id
                )
            )

            assert identities.scalars().all() == []

    finally:
        await delete_test_user(session_factory, user_id)
