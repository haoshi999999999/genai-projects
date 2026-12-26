"""
Generate or rotate the GenAI Core emergency administrator recovery code.

The raw recovery code is displayed only once, after the database transaction
commits successfully. Only its SHA-256 hash is stored in the database.
"""

import argparse
import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from db.database import async_session, engine
from db.models import EmergencyRecoveryCredential, SecurityAuditEvent


def generate_recovery_code() -> str:
    """Generate a cryptographically secure 256-bit recovery code."""
    return secrets.token_urlsafe(32)


def hash_recovery_code(code: str) -> str:
    """Return the SHA-256 digest of the recovery code."""
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


async def rotate_recovery_code(valid_days: int = 90) -> tuple[str, datetime]:
    """
    Create or rotate the singleton emergency recovery credential.

    The previous credential is replaced and therefore becomes invalid.
    The raw recovery code is never stored in the database.
    """
    if not 1 <= valid_days <= 365:
        raise ValueError("valid_days must be between 1 and 365.")

    recovery_code = generate_recovery_code()
    code_hash = hash_recovery_code(recovery_code)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=valid_days)

    async with async_session() as db:
        result = await db.execute(
            select(EmergencyRecoveryCredential)
            .where(EmergencyRecoveryCredential.credential_id == 1)
            .with_for_update()
        )

        credential = result.scalar_one_or_none()

        if credential is None:
            credential = EmergencyRecoveryCredential(
                credential_id=1,
                code_hash=code_hash,
                expires_at=expires_at,
                consumed_at=None,
            )
            db.add(credential)
        else:
            credential.code_hash = code_hash
            credential.expires_at = expires_at
            credential.consumed_at = None

        db.add(
            SecurityAuditEvent(
                event_type="emergency_recovery_code_rotated",
                outcome="success",
                target_user_id=None,
                client_ip=None,
                details={
                    "valid_days": valid_days,
                    "expires_at": expires_at.isoformat(),
                },
            )
        )

        await db.commit()

    # Return the raw code only after the database commit succeeds.
    return recovery_code, expires_at


async def main(valid_days: int) -> None:
    try:
        recovery_code, expires_at = await rotate_recovery_code(valid_days)

        print()
        print("=" * 72)
        print("EMERGENCY ADMIN RECOVERY CODE GENERATED")
        print("=" * 72)
        print()
        print("Recovery code:")
        print(recovery_code)
        print()
        print(f"Expires at: {expires_at.isoformat()}")
        print()
        print("IMPORTANT:")
        print("- This code is displayed only once.")
        print("- Store it securely outside the application.")
        print("- Do not commit it to Git or put it in a source file.")
        print("- Rotating the code invalidates the previous code.")
        print("- Only the SHA-256 hash is stored in the database.")
        print()
        print("=" * 72)

    finally:
        await engine.dispose()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate or rotate the emergency administrator recovery code."
    )

    parser.add_argument(
        "--valid-days",
        type=int,
        default=90,
        help="Number of days before the recovery code expires (default: 90).",
    )

    args = parser.parse_args()

    if not 1 <= args.valid_days <= 365:
        parser.error("--valid-days must be between 1 and 365.")

    return args


if __name__ == "__main__":
    arguments = parse_args()
    asyncio.run(main(arguments.valid_days))