import base64
import hashlib

import pytest

from cryptography.fernet import Fernet

from sso.crypto import (
    generate_random_token,
    hash_token,
    generate_pkce_pair,
    encrypt_code_verifier,
    decrypt_code_verifier,
)


@pytest.fixture
def sso_encryption_key(monkeypatch):
    """
    Generate an isolated encryption key for each test.
    Never use the real application key in tests.
    """
    key = Fernet.generate_key().decode("utf-8")

    monkeypatch.setenv(
        "SSO_TRANSACTION_ENCRYPTION_KEY",
        key
    )

    return key


def test_random_tokens_are_unique():
    token_one = generate_random_token()
    token_two = generate_random_token()

    assert token_one
    assert token_two
    assert token_one != token_two


def test_hash_token_is_consistent():
    token = "example-state-token"

    first_hash = hash_token(token)
    second_hash = hash_token(token)

    assert first_hash == second_hash
    assert len(first_hash) == 64


def test_hash_token_rejects_empty_input():
    with pytest.raises(ValueError):
        hash_token("")


def test_pkce_pair_is_valid():
    verifier, challenge = generate_pkce_pair()

    expected_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(
            verifier.encode("ascii")
        ).digest()
    ).decode("ascii").rstrip("=")

    assert 43 <= len(verifier) <= 128
    assert challenge == expected_challenge
    assert "=" not in challenge


def test_encrypt_and_decrypt_verifier(sso_encryption_key):
    verifier = "example-pkce-verifier"

    encrypted = encrypt_code_verifier(verifier)
    decrypted = decrypt_code_verifier(encrypted)

    assert encrypted != verifier
    assert decrypted == verifier


def test_encryption_produces_different_ciphertext(
    sso_encryption_key
):
    verifier = "example-pkce-verifier"

    encrypted_one = encrypt_code_verifier(verifier)
    encrypted_two = encrypt_code_verifier(verifier)

    assert encrypted_one != encrypted_two


def test_decryption_rejects_invalid_ciphertext(
    sso_encryption_key
):
    with pytest.raises(ValueError):
        decrypt_code_verifier("invalid-ciphertext")


def test_decryption_rejects_wrong_key(
    sso_encryption_key,
    monkeypatch
):
    verifier = "example-pkce-verifier"

    encrypted = encrypt_code_verifier(verifier)

    different_key = Fernet.generate_key().decode("utf-8")

    monkeypatch.setenv(
        "SSO_TRANSACTION_ENCRYPTION_KEY",
        different_key
    )

    with pytest.raises(ValueError):
        decrypt_code_verifier(encrypted)


def test_encryption_rejects_empty_input(
    sso_encryption_key
):
    with pytest.raises(ValueError):
        encrypt_code_verifier("")


def test_decryption_rejects_empty_input(
    sso_encryption_key
):
    with pytest.raises(ValueError):
        decrypt_code_verifier("")