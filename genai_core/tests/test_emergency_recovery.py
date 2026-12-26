from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest

from db.models import (
    EmergencyRecoveryCredential,
    PasswordSetupToken,
    SecurityAuditEvent,
)
from emergency_recovery.service import (
    EmergencyRecoveryRejected,
    EmergencyRecoveryService,
    _code_digest,
)


RECOVERY_CODE = "test-emergency-recovery-code-256-bits"


def make_result(value=None, values=None):
    result = Mock()
    result.scalar_one_or_none.return_value = value
    result.scalars.return_value.all.return_value = values or []
    return result


def make_credential(
    code=RECOVERY_CODE,
    expires_at=None,
    consumed_at=None,
):
    return SimpleNamespace(
        credential_id=1,
        code_hash=_code_digest(code),
        expires_at=expires_at or (
            datetime.now(timezone.utc) + timedelta(days=30)
        ),
        consumed_at=consumed_at,
    )


def make_user(
    role="admin",
    is_active=True,
    password_hash="existing-password-hash",
    sso_required=False,
):
    return SimpleNamespace(
        user_id=uuid4(),
        email="admin@test.local",
        is_active=is_active,
        password_hash=password_hash,
        sso_required=sso_required,
        role=SimpleNamespace(name=role) if role else None,
    )


def make_service():
    db = Mock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.add = Mock()

    return EmergencyRecoveryService(db), db


def configure_frontend_url(monkeypatch):
    monkeypatch.setenv(
        "PASSWORD_SETUP_FRONTEND_URL",
        "http://localhost:5173/password-setup",
    )


def configure_success_queries(db, credential, user):
    db.execute.side_effect = [
        make_result(credential),
        make_result(user),
        make_result(user),
        make_result(values=[]),
    ]


# ----------------------------------------------------------
# SUCCESSFUL RECOVERY
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_successful_recovery_creates_reset_link_and_consumes_code(
    monkeypatch,
):
    configure_frontend_url(monkeypatch)

    service, db = make_service()
    credential = make_credential()
    user = make_user()

    configure_success_queries(db, credential, user)

    result = await service.create_admin_reset_link(
        email=" ADMIN@Test.Local ",
        recovery_code=RECOVERY_CODE,
        client_ip="127.0.0.1",
    )

    parsed = urlsplit(result["reset_url"])
    query = parse_qs(parsed.query)

    assert parsed.path == "/password-setup"
    assert query["mode"] == ["reset"]
    assert len(query["token"][0]) > 30

    assert credential.consumed_at is not None

    added_objects = [
        call.args[0]
        for call in db.add.call_args_list
    ]

    reset_token = next(
        obj for obj in added_objects
        if isinstance(obj, PasswordSetupToken)
    )

    audit_event = next(
        obj for obj in added_objects
        if isinstance(obj, SecurityAuditEvent)
    )

    assert reset_token.user_id == user.user_id
    assert reset_token.purpose == "reset"
    assert reset_token.token_hash != query["token"][0]

    assert audit_event.event_type == (
        "emergency_admin_password_reset_link_created"
    )
    assert audit_event.outcome == "success"
    assert audit_event.target_user_id == user.user_id
    assert audit_event.client_ip == "127.0.0.1"

    # Raw recovery code and reset token must not appear in audit details.
    assert RECOVERY_CODE not in str(audit_event.details)
    assert query["token"][0] not in str(audit_event.details)

    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


# ----------------------------------------------------------
# INVALID RECOVERY CREDENTIALS
# ----------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "credential",
    [
        None,
        make_credential(code="different-recovery-code"),
        make_credential(
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1)
        ),
        make_credential(
            consumed_at=datetime.now(timezone.utc)
        ),
    ],
)
async def test_recovery_rejects_invalid_expired_or_consumed_code(
    credential,
):
    service, db = make_service()
    db.execute.return_value = make_result(credential)

    with pytest.raises(EmergencyRecoveryRejected):
        await service.create_admin_reset_link(
            email="admin@test.local",
            recovery_code=RECOVERY_CODE,
            client_ip="127.0.0.1",
        )

    # Failure is rolled back, then separately audited.
    db.rollback.assert_awaited_once()
    db.commit.assert_awaited_once()

    audit_event = db.add.call_args.args[0]

    assert isinstance(audit_event, SecurityAuditEvent)
    assert audit_event.outcome == "failure"

    assert RECOVERY_CODE not in str(audit_event.details)


# ----------------------------------------------------------
# ACCOUNT ELIGIBILITY
# ----------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "user",
    [
        make_user(role="user"),
        make_user(is_active=False),
        make_user(password_hash=None),
        make_user(sso_required=True),
        make_user(role=None),
    ],
    ids=[
        "not-admin",
        "inactive",
        "no-local-password",
        "sso-required",
        "missing-role",
    ],
)
async def test_recovery_rejects_ineligible_accounts(user):
    service, db = make_service()

    credential = make_credential()

    db.execute.side_effect = [
        make_result(credential),
        make_result(user),
    ]

    with pytest.raises(EmergencyRecoveryRejected):
        await service.create_admin_reset_link(
            email="admin@test.local",
            recovery_code=RECOVERY_CODE,
            client_ip="127.0.0.1",
        )

    assert credential.consumed_at is None

    db.rollback.assert_awaited_once()
    db.commit.assert_awaited_once()

    audit_event = db.add.call_args.args[0]

    assert isinstance(audit_event, SecurityAuditEvent)
    assert audit_event.outcome == "failure"


@pytest.mark.asyncio
async def test_recovery_rejects_unknown_account():
    service, db = make_service()

    db.execute.side_effect = [
        make_result(make_credential()),
        make_result(None),
    ]

    with pytest.raises(EmergencyRecoveryRejected):
        await service.create_admin_reset_link(
            email="unknown@test.local",
            recovery_code=RECOVERY_CODE,
            client_ip="127.0.0.1",
        )

    db.rollback.assert_awaited_once()
    db.commit.assert_awaited_once()


# ----------------------------------------------------------
# TRANSACTION SAFETY
# ----------------------------------------------------------

@pytest.mark.asyncio
async def test_reset_link_failure_rolls_back_recovery_transaction(
    monkeypatch,
):
    service, db = make_service()

    credential = make_credential()
    user = make_user()

    db.execute.side_effect = [
        make_result(credential),
        make_result(user),
    ]

    async def fail_reset_link(self, user_id):
        raise RuntimeError("Simulated reset-link failure")

    monkeypatch.setattr(
        "emergency_recovery.service.PasswordSetupService.create_reset_link_in_transaction",
        fail_reset_link,
    )

    with pytest.raises(RuntimeError):
        await service.create_admin_reset_link(
            email="admin@test.local",
            recovery_code=RECOVERY_CODE,
            client_ip="127.0.0.1",
        )

    # Credential consumption must be rolled back if reset-link creation fails.
    assert credential.consumed_at is not None
    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()

    # No success audit event should be written.
    assert not any(
        isinstance(call.args[0], SecurityAuditEvent)
        and call.args[0].outcome == "success"
        for call in db.add.call_args_list
    )


# ----------------------------------------------------------
# RECOVERY CODE HASHING
# ----------------------------------------------------------

def test_recovery_code_hash_is_sha256():
    import hashlib

    assert _code_digest(RECOVERY_CODE) == hashlib.sha256(
        RECOVERY_CODE.encode("utf-8")
    ).hexdigest()

    assert _code_digest(RECOVERY_CODE) != RECOVERY_CODE
# ----------------------------------------------------------
# FASTAPI ENDPOINT INTEGRATION
# ----------------------------------------------------------

def test_emergency_recovery_endpoint_returns_reset_link_and_rejects_reuse(
    monkeypatch,
):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from unittest.mock import AsyncMock

    from emergency_recovery.router import create_emergency_recovery_router

    configure_frontend_url(monkeypatch)

    # Use the actual recovery service with a mocked database.
    service, db = make_service()
    credential = make_credential()
    user = make_user()

    configure_success_queries(db, credential, user)

    async def get_test_db():
        return db

    # Redis rate limiting is tested separately; bypass Redis in this test.
    monkeypatch.setattr(
        "emergency_recovery.router.limit_requests",
        AsyncMock(),
    )

    app = FastAPI()

    app.include_router(
        create_emergency_recovery_router(
            get_db_dependency=get_test_db,
            rate_limit_secret="test-rate-limit-secret",
        )
    )

    client = TestClient(app)

    payload = {
        "email": " ADMIN@Test.Local ",
        "recovery_code": RECOVERY_CODE,
    }

    # First request: successful recovery.
    response = client.post(
        "/auth/emergency-recovery",
        json=payload,
    )

    assert response.status_code == 200

    body = response.json()

    assert body["message"]
    assert body["expires_at"]

    parsed = urlsplit(body["reset_url"])
    query = parse_qs(parsed.query)

    assert parsed.path == "/password-setup"
    assert query["mode"] == ["reset"]

    reset_token_value = query["token"][0]
    assert len(reset_token_value) > 30

    # The recovery credential must be consumed.
    assert credential.consumed_at is not None

    added_objects = [
        call.args[0]
        for call in db.add.call_args_list
    ]

    reset_token = next(
        obj for obj in added_objects
        if isinstance(obj, PasswordSetupToken)
    )

    success_audit = next(
        obj for obj in added_objects
        if isinstance(obj, SecurityAuditEvent)
        and obj.outcome == "success"
    )

    assert reset_token.user_id == user.user_id
    assert reset_token.purpose == "reset"
    assert reset_token.token_hash != reset_token_value

    assert success_audit.target_user_id == user.user_id
    assert RECOVERY_CODE not in str(success_audit.details)
    assert reset_token_value not in str(success_audit.details)

    db.commit.assert_awaited_once()

    # Second request: the same recovery code must be rejected.
    db.execute.side_effect = None
    db.execute.return_value = make_result(credential)

    second_response = client.post(
        "/auth/emergency-recovery",
        json=payload,
    )

    assert second_response.status_code == 400
    assert "Recovery could not be completed" in (
        second_response.json()["detail"]
    )

    # The second attempt must not create another reset token.
    all_reset_tokens = [
        obj for obj in [
            call.args[0] for call in db.add.call_args_list
        ]
        if isinstance(obj, PasswordSetupToken)
    ]

    assert len(all_reset_tokens) == 1

    # Failure must be audited.
    failure_audits = [
        obj for obj in [
            call.args[0] for call in db.add.call_args_list
        ]
        if isinstance(obj, SecurityAuditEvent)
        and obj.outcome == "failure"
    ]

    assert len(failure_audits) == 1
    assert RECOVERY_CODE not in str(failure_audits[0].details)

    assert db.rollback.await_count == 1
    assert db.commit.await_count == 2
