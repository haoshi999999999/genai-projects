"""Relying-party settings for WebAuthn ceremonies."""

import os


CHALLENGE_TTL_SECONDS = 300


def get_passkey_config() -> tuple[str, str, str]:
    """Read settings at request time, after server.py loads the .env file."""
    return (
        os.getenv("PASSKEY_RP_ID", "localhost"),
        os.getenv("PASSKEY_RP_NAME", "GenAI Core"),
        os.getenv("PASSKEY_ORIGIN", "http://localhost:5173"),
    )
