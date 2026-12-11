import asyncio
import uuid

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from server import app, get_db as server_get_db
from db.database import DATABASE_URL
from db.models import Role, User
from users.security import hash_password


# ==========================================================
# TEST DATABASE
# ==========================================================

TEST_DATABASE_URL = make_url(DATABASE_URL).set(
    database="genai_agent_test"
)


# ==========================================================
# AUTHENTICATION TEST FIXTURE
# ==========================================================

@pytest.fixture(scope="module")
def client():

    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=NullPool,
    )

    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    test_email = f"auth-test-{uuid.uuid4().hex}@example.test"
    test_password = "Bob@123456"

    test_user_id = None
    created_role = False
    test_role_id = None

    async def setup_test_user():

        nonlocal created_role
        nonlocal test_role_id

        async with session_factory() as db:

            # --------------------------------------------------
            # Ensure the standard user role exists
            # --------------------------------------------------

            result = await db.execute(
                select(Role).where(
                    Role.name == "user"
                )
            )

            role = result.scalar_one_or_none()

            if role is None:

                role = Role(name="user")

                db.add(role)

                await db.flush()

                created_role = True

            test_role_id = role.role_id

            # --------------------------------------------------
            # Create isolated authentication test account
            # --------------------------------------------------

            user = User(
                email=test_email,
                password_hash=hash_password(test_password),
                first_name="Authentication",
                last_name="Test",
                is_active=True,
                role_id=role.role_id,
            )

            db.add(user)

            await db.commit()

            return user.user_id

    async def cleanup_test_user():

        async with session_factory() as db:

            # --------------------------------------------------
            # Remove the test account
            # --------------------------------------------------

            if test_user_id is not None:

                await db.execute(
                    delete(User).where(
                        User.user_id == test_user_id
                    )
                )

            # --------------------------------------------------
            # Remove the role only if this fixture created it
            # --------------------------------------------------

            if created_role and test_role_id is not None:

                await db.execute(
                    delete(Role).where(
                        Role.role_id == test_role_id
                    )
                )

            await db.commit()

    async def override_get_db():

        async with session_factory() as db:
            yield db

    try:

        # Create test account before starting TestClient.
        test_user_id = asyncio.run(setup_test_user())

        # Override the application's database dependency.
        app.dependency_overrides[server_get_db] = override_get_db

        with TestClient(app) as test_client:

            # Expose fixture credentials to authentication tests.
            test_client.test_email = test_email
            test_client.test_password = test_password

            yield test_client

    finally:

        # Remove dependency override.
        app.dependency_overrides.pop(server_get_db, None)

        # Clean up test account and database resources.
        asyncio.run(cleanup_test_user())

        asyncio.run(engine.dispose())


# ==========================================================
# INVALID LOGIN TESTS
# ==========================================================

def test_invalid_password(client):

    payload = {
        "email": "bob@example.com",
        "password": "wrong_password_123",
    }

    response = client.post(
        "/login",
        json=payload,
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_login_missing_password(client):

    payload = {
        "email": "bob@example.com",
    }

    response = client.post(
        "/login",
        json=payload,
    )

    assert response.status_code == 422


def test_unknown_user(client):

    payload = {
        "email": "unknown_user@example.com",
        "password": "some_password_123",
    }

    response = client.post(
        "/login",
        json=payload,
    )

    assert response.status_code == 401


# ==========================================================
# SUCCESSFUL LOGIN TEST
# ==========================================================

def test_login_success(client):

    payload = {
        "email": client.test_email,
        "password": client.test_password,
    }

    response = client.post(
        "/login",
        json=payload,
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["status"] == "logged_in"
    assert data["mfa_required"] is False
    assert data["token_type"] == "bearer"
    assert "access_token" in data
    assert len(data["access_token"]) > 0


# ==========================================================
# PROTECTED ENDPOINT TESTS
# ==========================================================

def test_protected_endpoint_with_valid_token(client):

    login_payload = {
        "email": client.test_email,
        "password": client.test_password,
    }

    login_response = client.post(
        "/login",
        json=login_payload,
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}",
    }

    response = client.get(
        "/session/list",
        headers=headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), dict)


def test_protected_endpoint_without_token(client):

    response = client.get("/session/list")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


def test_protected_endpoint_with_invalid_token(client):

    headers = {
        "Authorization": "Bearer invalid_token_123",
    }

    response = client.get(
        "/session/list",
        headers=headers,
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"