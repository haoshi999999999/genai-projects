"""WebAuthn passkey registration and passwordless authentication."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import (
    base64url_to_bytes,
    bytes_to_base64url,
    options_to_json,
)
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from db.models import PasskeyCredential
from passkeys import repository
from passkeys.config import (
    CHALLENGE_TTL_SECONDS,
    get_passkey_config,
)


def _summary(credential: PasskeyCredential) -> dict[str, Any]:
    return {
        "passkey_id": credential.passkey_id,
        "name": credential.name,
        "created_at": credential.created_at,
        "last_used_at": credential.last_used_at,
    }


async def _save_ceremony(
    redis: Redis,
    *,
    purpose: str,
    challenge: bytes,
    user_id: UUID | None,
) -> str:
    challenge_id = secrets.token_urlsafe(32)
    state = {
        "purpose": purpose,
        "challenge": bytes_to_base64url(challenge),
        "user_id": str(user_id) if user_id else None,
    }
    try:
        await redis.set(
            f"passkey-ceremony:{challenge_id}",
            json.dumps(state),
            ex=CHALLENGE_TTL_SECONDS,
            nx=True,
        )
    except RedisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Passkey sign-in is temporarily unavailable.",
        ) from exc
    return challenge_id


async def _consume_ceremony(
    redis: Redis,
    challenge_id: str,
    *,
    expected_purpose: str,
) -> dict[str, Any]:
    try:
        raw_state = await redis.getdel(
            f"passkey-ceremony:{challenge_id}"
        )
    except RedisError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Passkey sign-in is temporarily unavailable.",
        ) from exc

    if not raw_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passkey request expired or was already used. Please try again.",
        )

    try:
        state = json.loads(raw_state)
    except (TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid passkey request. Please try again.",
        ) from exc

    if state.get("purpose") != expected_purpose:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid passkey request. Please try again.",
        )
    return state


async def registration_options(
    db: AsyncSession,
    redis: Redis,
    *,
    user_id: UUID,
    email: str,
    display_name: str,
) -> dict[str, Any]:
    rp_id, rp_name, _origin = get_passkey_config()
    credentials = await repository.list_for_user(db, user_id)
    options = generate_registration_options(
        rp_id=rp_id,
        rp_name=rp_name,
        user_id=user_id.bytes,
        user_name=email,
        user_display_name=display_name or email,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
        exclude_credentials=[
            PublicKeyCredentialDescriptor(id=item.credential_id)
            for item in credentials
        ],
    )
    challenge_id = await _save_ceremony(
        redis,
        purpose="registration",
        challenge=options.challenge,
        user_id=user_id,
    )
    return {
        "challenge_id": challenge_id,
        "options": json.loads(options_to_json(options)),
    }


async def register_credential(
    db: AsyncSession,
    redis: Redis,
    *,
    user_id: UUID,
    challenge_id: str,
    credential: dict[str, Any],
    name: str,
) -> dict[str, Any]:
    rp_id, _rp_name, origin = get_passkey_config()
    state = await _consume_ceremony(
        redis,
        challenge_id,
        expected_purpose="registration",
    )
    if state.get("user_id") != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passkey registration does not match the signed-in account.",
        )

    clean_name = name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a name for this passkey.",
        )

    try:
        verification = verify_registration_response(
            credential=credential,
            expected_challenge=base64url_to_bytes(state["challenge"]),
            expected_rp_id=rp_id,
            expected_origin=origin,
            require_user_verification=True,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passkey registration could not be verified. Please try again.",
        ) from exc

    transports = credential.get("response", {}).get("transports", [])
    if not isinstance(transports, list):
        transports = []

    device_type = getattr(
        verification.credential_device_type,
        "value",
        str(verification.credential_device_type),
    )
    record = PasskeyCredential(
        user_id=user_id,
        credential_id=verification.credential_id,
        public_key=verification.credential_public_key,
        sign_count=verification.sign_count,
        name=clean_name,
        transports=transports,
        device_type=device_type,
        backed_up=verification.credential_backed_up,
    )

    try:
        await repository.add_credential(db, record)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This passkey is already registered or could not be saved.",
        ) from exc

    return {"status": "registered", "passkey": _summary(record)}


async def authentication_options(
    db: AsyncSession,
    redis: Redis,
    *,
    email: str,
) -> dict[str, Any]:
    rp_id, _rp_name, _origin = get_passkey_config()
    user = await repository.get_user_by_email(db, email.strip().lower())
    credentials: list[PasskeyCredential] = []
    allowed_user_id: UUID | None = None

    if user and user.is_active and not user.sso_required:
        credentials = await repository.list_for_user(db, user.user_id)
        if credentials:
            allowed_user_id = user.user_id

    # Unknown accounts, SSO-mandated accounts, and accounts without passkeys
    # receive an unmatchable credential ID to avoid disclosing account state.
    allow_credentials = [
        PublicKeyCredentialDescriptor(id=item.credential_id)
        for item in credentials
    ] or [
        PublicKeyCredentialDescriptor(id=secrets.token_bytes(32))
    ]

    options = generate_authentication_options(
        rp_id=rp_id,
        allow_credentials=allow_credentials,
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    challenge_id = await _save_ceremony(
        redis,
        purpose="authentication",
        challenge=options.challenge,
        user_id=allowed_user_id,
    )
    return {
        "challenge_id": challenge_id,
        "options": json.loads(options_to_json(options)),
    }


async def authenticate_credential(
    db: AsyncSession,
    redis: Redis,
    *,
    challenge_id: str,
    credential: dict[str, Any],
    access_token_factory,
) -> dict[str, Any]:
    rp_id, _rp_name, origin = get_passkey_config()
    state = await _consume_ceremony(
        redis,
        challenge_id,
        expected_purpose="authentication",
    )
    expected_user_id = state.get("user_id")
    if not expected_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey sign-in failed. Check the account and try again.",
        )

    try:
        credential_id = base64url_to_bytes(credential["rawId"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey sign-in failed. Check the account and try again.",
        ) from exc

    stored = await repository.get_by_credential_id(db, credential_id)
    if not stored or str(stored.user_id) != expected_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey sign-in failed. Check the account and try again.",
        )

    user = await repository.get_user_by_id(db, stored.user_id)
    if not user or not user.is_active or user.sso_required:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey sign-in failed. Check the account and try again.",
        )

    try:
        verification = verify_authentication_response(
            credential=credential,
            expected_challenge=base64url_to_bytes(state["challenge"]),
            expected_rp_id=rp_id,
            expected_origin=origin,
            credential_public_key=stored.public_key,
            credential_current_sign_count=stored.sign_count,
            require_user_verification=True,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey sign-in failed. Check the account and try again.",
        ) from exc

    stored.sign_count = verification.new_sign_count
    stored.last_used_at = datetime.now(timezone.utc)
    stored.device_type = getattr(
        verification.credential_device_type,
        "value",
        str(verification.credential_device_type),
    )
    stored.backed_up = verification.credential_backed_up
    await db.commit()

    return {
        "status": "logged_in",
        "access_token": access_token_factory(user),
        "token_type": "bearer",
    }


async def list_passkeys(
    db: AsyncSession,
    user_id: UUID,
) -> dict[str, Any]:
    records = await repository.list_for_user(db, user_id)
    return {"passkeys": [_summary(item) for item in records]}


async def delete_passkey(
    db: AsyncSession,
    *,
    user_id: UUID,
    passkey_id: UUID,
) -> dict[str, str]:
    deleted = await repository.delete_for_user(
        db,
        user_id=user_id,
        passkey_id=passkey_id,
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Passkey not found.",
        )
    return {"status": "deleted", "message": "Passkey removed."}
