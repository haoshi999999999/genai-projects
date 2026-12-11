import base64
import hashlib
import os
import secrets

from cryptography.fernet import Fernet, InvalidToken


def generate_random_token() -> str:
    """
    Generate a cryptographically secure random token.

    Used for:
    - OIDC state
    - OIDC nonce
    - Browser binding
    """
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """
    Generate a SHA-256 hash of a token.

    Raw state and browser-binding values should not
    be stored directly in the database.
    """
    if not token:
        raise ValueError("Token cannot be empty.")

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def generate_pkce_pair() -> tuple[str, str]:
    """
    Generate a PKCE verifier and S256 challenge.

    The verifier is kept secret by the client.
    The challenge is sent to the identity provider.
    """
    verifier = secrets.token_urlsafe(64)

    challenge_digest = hashlib.sha256(
        verifier.encode("ascii")
    ).digest()

    challenge = base64.urlsafe_b64encode(
        challenge_digest
    ).decode("ascii").rstrip("=")

    return verifier, challenge


def _get_fernet() -> Fernet:
    """
    Create a Fernet instance using the dedicated
    SSO transaction encryption key.
    """
    encryption_key = os.getenv(
        "SSO_TRANSACTION_ENCRYPTION_KEY"
    )

    if not encryption_key:
        raise RuntimeError(
            "SSO_TRANSACTION_ENCRYPTION_KEY is missing."
        )

    try:
        return Fernet(encryption_key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "SSO_TRANSACTION_ENCRYPTION_KEY is invalid."
        ) from exc


def encrypt_code_verifier(verifier: str) -> str:
    """
    Encrypt a PKCE verifier before database storage.
    """
    if not verifier:
        raise ValueError(
            "Cannot encrypt an empty PKCE verifier."
        )

    encrypted = _get_fernet().encrypt(
        verifier.encode("utf-8")
    )

    return encrypted.decode("utf-8")


def decrypt_code_verifier(ciphertext: str) -> str:
    """
    Decrypt a stored PKCE verifier during callback processing.
    """
    if not ciphertext:
        raise ValueError(
            "Cannot decrypt an empty PKCE verifier."
        )

    try:
        decrypted = _get_fernet().decrypt(
            ciphertext.encode("utf-8")
        )

        return decrypted.decode("utf-8")

    except (InvalidToken, UnicodeDecodeError) as exc:
        raise ValueError(
            "Unable to decrypt PKCE verifier."
        ) from exc