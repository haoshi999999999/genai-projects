import os

from cryptography.fernet import Fernet, InvalidToken


def _get_fernet() -> Fernet:
    """
    Create a Fernet encryption instance using
    the persistent MFA encryption key.
    """

    encryption_key = os.getenv("MFA_ENCRYPTION_KEY")

    if not encryption_key:
        raise RuntimeError(
            "MFA_ENCRYPTION_KEY is missing from the environment."
        )

    try:
        return Fernet(
            encryption_key.encode("utf-8")
        )

    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "MFA_ENCRYPTION_KEY is invalid."
        ) from exc


def encrypt_secret(plaintext: str) -> str:
    """
    Encrypt a plaintext MFA secret.
    Returns the encrypted value as a string.
    """

    if not plaintext:
        raise ValueError(
            "Cannot encrypt an empty secret."
        )

    encrypted = _get_fernet().encrypt(
        plaintext.encode("utf-8")
    )

    return encrypted.decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """
    Decrypt a previously encrypted MFA secret.
    """

    if not ciphertext:
        raise ValueError(
            "Cannot decrypt an empty secret."
        )

    try:
        decrypted = _get_fernet().decrypt(
            ciphertext.encode("utf-8")
        )

        return decrypted.decode("utf-8")

    except InvalidToken as exc:
        raise ValueError(
            "Unable to decrypt MFA secret."
        ) from exc