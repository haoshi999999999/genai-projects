import asyncio
import hashlib
import uuid

from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio

from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

from db.database import DATABASE_URL
from db.models import SSOTransaction
from sso.repository import SSORepository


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


def make_state_hash():
    return hashlib.sha256(uuid.uuid4().bytes).hexdigest()


async def create_test_transaction(
    session_factory,
    expires_at=None,
):
    state_hash = make_state_hash()

    async with session_factory() as db:
        repository = SSORepository(db)

        await repository.create_transaction(
            provider_name="keycloak",
            issuer="http://localhost:8081/realms/genai-core",
            state_hash=state_hash,
            nonce="test-nonce",
            code_verifier_encrypted="encrypted-test-verifier",
            browser_binding_hash="test-browser-binding",
            redirect_uri="http://localhost:8000/auth/sso/callback",
            expires_at=expires_at or (
                datetime.now(timezone.utc) + timedelta(minutes=10)
            ),
        )

        await db.commit()

    return state_hash


async def delete_test_transaction(session_factory, state_hash):
    async with session_factory() as db:
        await db.execute(
            delete(SSOTransaction).where(
                SSOTransaction.state_hash == state_hash
            )
        )
        await db.commit()


@pytest.mark.asyncio
async def test_create_and_retrieve_transaction(session_factory):
    state_hash = await create_test_transaction(session_factory)

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            transaction = await repository.get_transaction_by_state_hash(
                state_hash
            )

            assert transaction is not None
            assert transaction.state_hash == state_hash
            assert transaction.provider_name == "keycloak"
            assert transaction.nonce == "test-nonce"
            assert transaction.consumed_at is None

    finally:
        await delete_test_transaction(session_factory, state_hash)


@pytest.mark.asyncio
async def test_transaction_can_only_be_consumed_once(session_factory):
    state_hash = await create_test_transaction(session_factory)

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            first_result = await repository.consume_transaction(
                state_hash=state_hash,
                browser_binding_hash="test-browser-binding",
                provider_name="keycloak",
                issuer="http://localhost:8081/realms/genai-core",
            )

            await db.commit()

            assert first_result is not None
            assert first_result.consumed_at is not None

        async with session_factory() as db:
            repository = SSORepository(db)

            second_result = await repository.consume_transaction(
                state_hash=state_hash,
                browser_binding_hash="test-browser-binding",
                provider_name="keycloak",
                issuer="http://localhost:8081/realms/genai-core",
            )

            assert second_result is None

    finally:
        await delete_test_transaction(session_factory, state_hash)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "browser_binding, provider, issuer",
    [
        (
            "incorrect-binding",
            "keycloak",
            "http://localhost:8081/realms/genai-core",
        ),
        (
            "test-browser-binding",
            "unknown-provider",
            "http://localhost:8081/realms/genai-core",
        ),
        (
            "test-browser-binding",
            "keycloak",
            "https://attacker.example/realm",
        ),
    ],
)
async def test_invalid_transaction_context_is_rejected(
    session_factory,
    browser_binding,
    provider,
    issuer,
):
    state_hash = await create_test_transaction(session_factory)

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            result = await repository.consume_transaction(
                state_hash=state_hash,
                browser_binding_hash=browser_binding,
                provider_name=provider,
                issuer=issuer,
            )

            assert result is None

            await db.rollback()

    finally:
        await delete_test_transaction(session_factory, state_hash)


@pytest.mark.asyncio
async def test_expired_transaction_cannot_be_consumed(session_factory):
    now = datetime.now(timezone.utc)

    state_hash = await create_test_transaction(
        session_factory,
        expires_at=now - timedelta(minutes=1),
    )

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            result = await repository.consume_transaction(
                state_hash=state_hash,
                browser_binding_hash="test-browser-binding",
                provider_name="keycloak",
                issuer="http://localhost:8081/realms/genai-core",
                now=now,
            )

            assert result is None

    finally:
        await delete_test_transaction(session_factory, state_hash)


@pytest.mark.asyncio
async def test_expired_transactions_are_deleted(session_factory):
    now = datetime.now(timezone.utc)

    expired_hash = await create_test_transaction(
        session_factory,
        expires_at=now - timedelta(minutes=1),
    )

    active_hash = await create_test_transaction(
        session_factory,
        expires_at=now + timedelta(minutes=10),
    )

    try:
        async with session_factory() as db:
            repository = SSORepository(db)

            deleted_count = await repository.delete_expired_transactions(
                now=now
            )

            await db.commit()

            assert deleted_count >= 1

        async with session_factory() as db:
            expired = await db.execute(
                select(SSOTransaction).where(
                    SSOTransaction.state_hash == expired_hash
                )
            )

            active = await db.execute(
                select(SSOTransaction).where(
                    SSOTransaction.state_hash == active_hash
                )
            )

            assert expired.scalar_one_or_none() is None
            assert active.scalar_one_or_none() is not None

    finally:
        await delete_test_transaction(session_factory, expired_hash)
        await delete_test_transaction(session_factory, active_hash)


@pytest.mark.asyncio
async def test_concurrent_consumption_succeeds_only_once(
    session_factory,
):
    state_hash = await create_test_transaction(session_factory)

    async def consume():
        async with session_factory() as db:
            repository = SSORepository(db)

            result = await repository.consume_transaction(
                state_hash=state_hash,
                browser_binding_hash="test-browser-binding",
                provider_name="keycloak",
                issuer="http://localhost:8081/realms/genai-core",
            )

            await db.commit()

            return result is not None

    try:
        results = await asyncio.gather(
            consume(),
            consume(),
        )

        assert results.count(True) == 1
        assert results.count(False) == 1

    finally:
        await delete_test_transaction(session_factory, state_hash)
