import re
import time
import secrets
import pyotp

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from pwdlib import PasswordHash

from db.models import UserMFA, UserMFARecoveryCode
from security.encryption import encrypt_secret, decrypt_secret

class MFAConfigurationNotFoundError(ValueError):
    """Raised when the user's MFA configuration does not exist."""


class MFANotEnabledError(ValueError):
    """Raised when MFA is configured but not enabled."""

ISSUER_NAME = "GenAI Core"

TOTP_INTERVAL = 30
TOTP_DIGITS = 6
TOTP_VALID_WINDOW = 1

RECOVERY_CODE_COUNT = 10

recovery_code_hash = PasswordHash.recommended()


def generate_totp_secret() -> str:
    """
    Generate a cryptographically random TOTP secret.

    The secret will later be encrypted before
    being stored in the database.
    """

    return pyotp.random_base32()


def generate_provisioning_uri(
    secret: str,
    user_email: str
) -> str:
    """
    Generate the provisioning URI used by
    Google Authenticator or Microsoft Authenticator.

    The frontend can convert this URI into a QR code.
    """

    totp = pyotp.TOTP(
        secret,
        digits=TOTP_DIGITS,
        interval=TOTP_INTERVAL
    )

    return totp.provisioning_uri(
        name=user_email,
        issuer_name=ISSUER_NAME
    )


def verify_totp_code(
    secret: str,
    code: str,
    last_used_step: int | None = None
) -> int | None:
    """
    Verify a six-digit TOTP code.

    Returns the matched time step if valid.
    Returns None if invalid or previously used.

    Checking last_used_step prevents replaying
    a code that has already authenticated successfully.
    """

    if not re.fullmatch(r"\d{6}", code or ""):
        return None

    totp = pyotp.TOTP(
        secret,
        digits=TOTP_DIGITS,
        interval=TOTP_INTERVAL
    )

    current_step = int(time.time()) // TOTP_INTERVAL

    # Accept the current time step and one step
    # on either side to tolerate small clock differences.
    for step in range(
        current_step - TOTP_VALID_WINDOW,
        current_step + TOTP_VALID_WINDOW + 1
    ):

        if last_used_step is not None and step <= last_used_step:
            continue

        step_time = datetime.fromtimestamp(
            step * TOTP_INTERVAL,
            tz=timezone.utc
        )

        if totp.verify(
            code,
            for_time=step_time
        ):
            return step

    return None

async def verify_login_totp_code(
    db: AsyncSession,
    user_id: UUID,
    code: str,
) -> bool:
    """
    Verify a TOTP code during login.

    Locks the MFA record, verifies the code,
    and updates the last-used time step.

    This prevents the same TOTP code from
    being reused for another authentication.
    """

    try:
        # 1. Lock the user's MFA record.
        result = await db.execute(
            select(UserMFA)
            .where(UserMFA.user_id == user_id)
            .with_for_update()
        )

        mfa_record = result.scalar_one_or_none()

        if (
            not mfa_record
            or not mfa_record.mfa_enabled
            or not mfa_record.mfa_secret_encrypted
        ):
            await db.rollback()
            return False

        # 2. Decrypt the existing TOTP secret.
        secret = decrypt_secret(
            mfa_record.mfa_secret_encrypted
        )

        # 3. Verify the submitted code.
        matched_step = verify_totp_code(
            secret,
            code,
            last_used_step=mfa_record.mfa_last_used_step
        )

        if matched_step is None:
            await db.rollback()
            return False

        # 4. Record the successfully used time step.
        mfa_record.mfa_last_used_step = matched_step

        # 5. Commit the verification and replay protection.
        await db.commit()

        return True

    except Exception:
        await db.rollback()
        raise

async def start_mfa_enrollment(
    db: AsyncSession,
    user_id: UUID,
    user_email: str
) -> dict:
    """
    Start MFA enrollment for an authenticated user.

    Generates a TOTP secret, encrypts it, and stores it
    temporarily until the user confirms enrollment.
    """

    result = await db.execute(
        select(UserMFA)
        .where(UserMFA.user_id == user_id)
        .with_for_update()
    )

    mfa_record = result.scalar_one_or_none()

    # An enabled MFA configuration must not be overwritten
    # by starting another enrollment.
    if mfa_record and mfa_record.mfa_enabled:
        raise ValueError(
            "MFA is already enabled for this account."
        )

    # Generate a new secret for enrollment.
    secret = generate_totp_secret()

    encrypted_secret = encrypt_secret(secret)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=10)
    )

    if mfa_record is None:

        mfa_record = UserMFA(
            user_id=user_id,
            mfa_enabled=False,
            mfa_pending_secret_encrypted=encrypted_secret,
            mfa_pending_expires_at=expires_at,
        )

        db.add(mfa_record)

    else:

        # Replace any previous unfinished enrollment.
        mfa_record.mfa_pending_secret_encrypted = encrypted_secret
        mfa_record.mfa_pending_expires_at = expires_at

    await db.commit()

    provisioning_uri = generate_provisioning_uri(
        secret,
        user_email
    )

    return {
        "provisioning_uri": provisioning_uri,
        "expires_at": expires_at.isoformat(),
    }


async def confirm_mfa_enrollment(
    db: AsyncSession,
    user_id: UUID,
    code: str
) -> dict:
    """
    Confirm MFA enrollment using a valid TOTP code.

    MFA becomes active only after successful verification.
    """

    result = await db.execute(
        select(UserMFA)
        .where(UserMFA.user_id == user_id)
        .with_for_update()
    )

    mfa_record = result.scalar_one_or_none()

    if not mfa_record or not mfa_record.mfa_pending_secret_encrypted:
        raise ValueError(
            "No pending MFA enrollment was found."
        )

    # Check enrollment expiration.
    now = datetime.now(timezone.utc)

    if (
        not mfa_record.mfa_pending_expires_at
        or mfa_record.mfa_pending_expires_at <= now
    ):

        mfa_record.mfa_pending_secret_encrypted = None
        mfa_record.mfa_pending_expires_at = None

        await db.commit()

        raise ValueError(
            "MFA enrollment has expired. Please start again."
        )

    # Decrypt the pending secret.
    secret = decrypt_secret(
        mfa_record.mfa_pending_secret_encrypted
    )

    # Verify the authenticator code.
    matched_step = verify_totp_code(
        secret,
        code
    )

    if matched_step is None:
        await db.rollback()

        raise ValueError(
            "Invalid authentication code."
        )

    # Activate MFA.
    mfa_record.mfa_secret_encrypted = (
        mfa_record.mfa_pending_secret_encrypted
    )

    mfa_record.mfa_pending_secret_encrypted = None
    mfa_record.mfa_pending_expires_at = None

    mfa_record.mfa_enabled = True
    mfa_record.mfa_enabled_at = now

    # Prevent the enrollment confirmation code from
    # being reused immediately for authentication.
    mfa_record.mfa_last_used_step = matched_step

    await db.commit()

    return {
        "status": "enabled",
        "message": "Multi-factor authentication enabled successfully."
    }


async def get_mfa_status(
    db: AsyncSession,
    user_id: UUID
) -> dict:
    """
    Return whether MFA is enabled for the user.
    """

    result = await db.execute(
        select(UserMFA)
        .where(UserMFA.user_id == user_id)
    )

    mfa_record = result.scalar_one_or_none()

    return {
        "mfa_enabled": bool(
            mfa_record and mfa_record.mfa_enabled
        )
    }


async def disable_mfa(
    db: AsyncSession,
    user_id: UUID,
    code: str
) -> dict:
    """
    Disable MFA after verifying the user's current TOTP code.

    The encrypted secret and pending enrollment data
    are removed after successful verification.
    """

    result = await db.execute(
        select(UserMFA)
        .where(UserMFA.user_id == user_id)
        .with_for_update()
    )

    mfa_record = result.scalar_one_or_none()

    if not mfa_record or not mfa_record.mfa_enabled:
        raise ValueError(
            "MFA is not enabled for this account."
        )

    # Decrypt the existing TOTP secret.
    secret = decrypt_secret(
        mfa_record.mfa_secret_encrypted
    )

    # Verify the current authenticator code.
    matched_step = verify_totp_code(
        secret,
        code,
        last_used_step=mfa_record.mfa_last_used_step
    )

    if matched_step is None:
        await db.rollback()

        raise ValueError(
            "Invalid authentication code."
        )

    # Disable MFA and clear all stored MFA secrets.
    mfa_record.mfa_enabled = False
    mfa_record.mfa_secret_encrypted = None
    mfa_record.mfa_pending_secret_encrypted = None
    mfa_record.mfa_pending_expires_at = None
    mfa_record.mfa_enabled_at = None
    mfa_record.mfa_last_used_step = None

    await db.execute(
        delete(UserMFARecoveryCode)
        .where(UserMFARecoveryCode.user_id == user_id)
    )

    await db.commit()

    return {
        "status": "disabled",
        "message": "Multi-factor authentication disabled successfully."
    }

async def admin_reset_mfa(
    db: AsyncSession,
    user_id: UUID
) -> dict:
    """
    Reset a user's MFA configuration through an administrator action.

    Clears active and pending TOTP secrets, enrollment state,
    and all recovery codes.
    """

    try:
        result = await db.execute(
            select(UserMFA)
            .where(UserMFA.user_id == user_id)
            .with_for_update()
        )

        mfa_record = result.scalar_one_or_none()

        if not mfa_record:
            raise MFAConfigurationNotFoundError(
                "MFA configuration was not found for this user."
            )

        if not mfa_record.mfa_enabled:
            raise MFANotEnabledError(
                "MFA is not enabled for this user. No reset is necessary."
            )

        # Clear active MFA configuration.
        mfa_record.mfa_enabled = False
        mfa_record.mfa_secret_encrypted = None

        # Clear any pending enrollment.
        mfa_record.mfa_pending_secret_encrypted = None
        mfa_record.mfa_pending_expires_at = None

        # Clear MFA enrollment and replay-prevention state.
        mfa_record.mfa_enabled_at = None
        mfa_record.mfa_last_used_step = None

        # Invalidate all existing recovery codes.
        await db.execute(
            delete(UserMFARecoveryCode)
            .where(UserMFARecoveryCode.user_id == user_id)
        )

        await db.commit()

        return {
            "status": "reset",
            "message": "User MFA configuration reset successfully."
        }

    except (MFAConfigurationNotFoundError, MFANotEnabledError):
        await db.rollback()
        raise

    except Exception:
        await db.rollback()
        raise

def _format_recovery_code(code: str) -> str:
    """
    Format a recovery code into five groups of four characters.
    """

    return "-".join(
        code[index:index + 4]
        for index in range(0, len(code), 4)
    )


async def generate_recovery_codes(
    db: AsyncSession,
    user_id: UUID,
    code: str,
) -> list[str]:
    """
    Generate 10 new one-time recovery codes.

    A fresh TOTP code is required before regeneration.

    Existing recovery codes are invalidated only after
    successful TOTP verification.

    TOTP verification, recovery-code replacement, and
    replay-prevention updates happen in one transaction.

    Plaintext recovery codes are returned only once.
    """

    try:
        # Lock the user's MFA record.
        result = await db.execute(
            select(UserMFA)
            .where(UserMFA.user_id == user_id)
            .with_for_update()
        )

        mfa_record = result.scalar_one_or_none()

        if not mfa_record or not mfa_record.mfa_enabled:
            raise ValueError(
                "MFA must be enabled before generating recovery codes."
            )

        # Decrypt the user's existing TOTP secret.
        secret = decrypt_secret(
            mfa_record.mfa_secret_encrypted
        )

        # Verify a fresh authenticator code.
        matched_step = verify_totp_code(
            secret,
            code,
            last_used_step=mfa_record.mfa_last_used_step
        )

        if matched_step is None:
            raise ValueError(
                "Invalid or previously used authentication code."
            )

        # Generate new random recovery codes.
        recovery_codes = [
            secrets.token_hex(10).upper()
            for _ in range(RECOVERY_CODE_COUNT)
        ]

        # Invalidate previously generated recovery codes.
        await db.execute(
            delete(UserMFARecoveryCode)
            .where(UserMFARecoveryCode.user_id == user_id)
        )

        # Store only Argon2 hashes.
        recovery_code_records = [
            UserMFARecoveryCode(
                user_id=user_id,
                code_hash=recovery_code_hash.hash(code)
            )
            for code in recovery_codes
        ]

        db.add_all(recovery_code_records)

        # Prevent the TOTP code from being reused.
        mfa_record.mfa_last_used_step = matched_step

        # Commit all changes together.
        await db.commit()

        # Return plaintext codes only once.
        return [
            _format_recovery_code(code)
            for code in recovery_codes
        ]

    except Exception:
        await db.rollback()
        raise


async def verify_recovery_code(
    db: AsyncSession,
    user_id: UUID,
    code: str,
) -> bool:
    """
    Verify and consume a one-time recovery code.

    Returns True if a valid unused code is found.
    Returns False if the code is invalid or already used.

    A successfully verified code is immediately marked as used.
    """

    try:
        # Lock the user's MFA record first.
        mfa_result = await db.execute(
            select(UserMFA)
            .where(UserMFA.user_id == user_id)
            .with_for_update()
        )

        mfa_record = mfa_result.scalar_one_or_none()

        if not mfa_record or not mfa_record.mfa_enabled:
            await db.rollback()
            return False

        # Normalize the submitted code.
        normalized_code = (
            (code or "")
            .replace("-", "")
            .replace(" ", "")
            .upper()
        )

        if not re.fullmatch(r"[A-F0-9]{20}", normalized_code):
            await db.rollback()
            return False

        # Retrieve unused recovery codes and lock their rows.
        result = await db.execute(
            select(UserMFARecoveryCode)
            .where(
                UserMFARecoveryCode.user_id == user_id,
                UserMFARecoveryCode.used_at.is_(None),
            )
            .with_for_update()
        )

        recovery_records = result.scalars().all()

        # Compare the submitted code against stored Argon2 hashes.
        for recovery_record in recovery_records:

            if recovery_code_hash.verify(
                normalized_code,
                recovery_record.code_hash
            ):

                # Consume the recovery code.
                recovery_record.used_at = datetime.now(timezone.utc)

                await db.commit()

                return True

        # No matching unused code was found.
        await db.rollback()

        return False

    except Exception:
        await db.rollback()
        raise