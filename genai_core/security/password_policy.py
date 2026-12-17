"""Shared validation for newly created or changed local passwords."""

from fastapi import HTTPException, status


MIN_PASSWORD_LENGTH = 15
MAX_PASSWORD_LENGTH = 128

# A small local denylist for very common long passwords and passphrases.
# This is a basic safeguard, not a full breached-password corpus.
COMMON_PASSWORDS = frozenset(
    {
        "123456789012345",
        "1234567890123456",
        "12345678901234567890",
        "abcdefghijklmno",
        "abcdefghijklmnop",
        "passwordpassword",
        "password123456789",
        "qwertyuiopasdfgh",
        "qwertyuiopasdfghjkl",
        "letmeinletmein",
        "letmeinletmein123",
        "welcome123456789",
        "adminadminadmin",
        "iloveyouiloveyou",
        "thisisapassword",
        "thisisapassword123",
        "correcthorsebatterystaple",
    }
)


def validate_password(password: str) -> None:
    """Raise HTTP 400 when a new password violates the shared policy."""
    if not password or not password.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password cannot be blank.",
        )

    if len(password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Password must be at least "
                f"{MIN_PASSWORD_LENGTH} characters long."
            ),
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Password must be no more than "
                f"{MAX_PASSWORD_LENGTH} characters long."
            ),
        )

    normalized = password.strip().casefold()
    if (
        normalized in COMMON_PASSWORDS
        or len(set(normalized)) == 1
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a less common password.",
        )
