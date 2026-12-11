# ============================================================
# 1. Imports
# ============================================================

import pytest

from cryptography.fernet import Fernet

from sso.config import get_sso_settings


# ============================================================
# 2. Test Fixtures
# ============================================================

@pytest.fixture(autouse=True)
def clear_sso_environment(monkeypatch):
    """
    Prevent the real .env settings from affecting individual tests.
    """

    variables = [
        "SSO_ENABLED",
        "SSO_PROVIDER_NAME",
        "SSO_ISSUER_URL",
        "SSO_CLIENT_ID",
        "SSO_CLIENT_SECRET",
        "SSO_REDIRECT_URI",
        "SSO_FRONTEND_CALLBACK_URL",
        "SSO_SCOPES",
        "SSO_TRANSACTION_ENCRYPTION_KEY",
    ]

    for variable in variables:
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def valid_sso_environment(monkeypatch):
    """
    Provide a complete, valid local Keycloak configuration.
    """

    settings = {
        "SSO_ENABLED": "true",
        "SSO_PROVIDER_NAME": "keycloak",
        "SSO_ISSUER_URL": "http://localhost:8081/realms/genai-core",
        "SSO_CLIENT_ID": "genai-core-web",
        "SSO_CLIENT_SECRET": "test-client-secret",
        "SSO_REDIRECT_URI": "http://localhost:8000/auth/sso/callback",
        "SSO_FRONTEND_CALLBACK_URL": "http://localhost:5173/sso/callback",
        "SSO_SCOPES": "openid profile email",
        "SSO_TRANSACTION_ENCRYPTION_KEY": Fernet.generate_key().decode("utf-8"),
    }

    for key, value in settings.items():
        monkeypatch.setenv(key, value)

    return settings


# ============================================================
# 3. Default Configuration Tests
# ============================================================

def test_sso_disabled_by_default():
    settings = get_sso_settings()

    assert settings.enabled is False
    assert settings.provider_name == "keycloak"


def test_provider_name_defaults_to_keycloak(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.delenv("SSO_PROVIDER_NAME")

    settings = get_sso_settings()

    assert settings.provider_name == "keycloak"


def test_disabled_sso_does_not_require_encryption_key():
    settings = get_sso_settings()

    assert settings.enabled is False


# ============================================================
# 4. Valid Configuration Tests
# ============================================================

def test_valid_enabled_configuration(valid_sso_environment):
    settings = get_sso_settings()

    assert settings.enabled is True
    assert settings.provider_name == "keycloak"
    assert settings.issuer_url == "http://localhost:8081/realms/genai-core"
    assert settings.client_id == "genai-core-web"
    assert settings.scopes == ("openid", "profile", "email")


def test_local_http_issuer_allowed(valid_sso_environment):
    settings = get_sso_settings()

    assert settings.issuer_url.startswith("http://localhost")


def test_valid_transaction_encryption_key_accepted(
    valid_sso_environment,
):
    settings = get_sso_settings()

    assert settings.enabled is True


# ============================================================
# 5. Required Configuration Tests
# ============================================================

@pytest.mark.parametrize(
    "missing_variable",
    [
        "SSO_CLIENT_ID",
        "SSO_CLIENT_SECRET",
        "SSO_ISSUER_URL",
        "SSO_REDIRECT_URI",
        "SSO_FRONTEND_CALLBACK_URL",
    ],
)
def test_missing_required_setting(
    valid_sso_environment,
    monkeypatch,
    missing_variable,
):
    monkeypatch.delenv(missing_variable)

    with pytest.raises(ValueError, match=missing_variable):
        get_sso_settings()


def test_placeholder_client_secret_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv(
        "SSO_CLIENT_SECRET",
        "replace-with-keycloak-client-secret",
    )

    with pytest.raises(ValueError, match="placeholder"):
        get_sso_settings()


def test_missing_transaction_encryption_key_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.delenv("SSO_TRANSACTION_ENCRYPTION_KEY")

    with pytest.raises(
        ValueError,
        match="SSO_TRANSACTION_ENCRYPTION_KEY",
    ):
        get_sso_settings()


def test_invalid_transaction_encryption_key_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv(
        "SSO_TRANSACTION_ENCRYPTION_KEY",
        "not-a-valid-fernet-key",
    )

    with pytest.raises(
        ValueError,
        match="SSO_TRANSACTION_ENCRYPTION_KEY is invalid",
    ):
        get_sso_settings()


# ============================================================
# 6. OIDC Scope Validation Tests
# ============================================================

def test_openid_scope_is_required(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv("SSO_SCOPES", "profile email")

    with pytest.raises(ValueError, match="openid"):
        get_sso_settings()


# ============================================================
# 7. URL Validation Tests
# ============================================================

def test_invalid_issuer_scheme_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv(
        "SSO_ISSUER_URL",
        "ftp://localhost:8081/realms/genai-core",
    )

    with pytest.raises(ValueError, match="SSO_ISSUER_URL"):
        get_sso_settings()


def test_external_http_issuer_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv(
        "SSO_ISSUER_URL",
        "http://identity.example.com/realms/genai-core",
    )

    with pytest.raises(ValueError, match="HTTPS"):
        get_sso_settings()


def test_issuer_query_string_rejected(
    valid_sso_environment,
    monkeypatch,
):
    monkeypatch.setenv(
        "SSO_ISSUER_URL",
        "http://localhost:8081/realms/genai-core?tenant=123",
    )

    with pytest.raises(ValueError, match="SSO_ISSUER_URL"):
        get_sso_settings()


# ============================================================
# 8. Boolean Validation Tests
# ============================================================

def test_invalid_boolean_rejected(monkeypatch):
    monkeypatch.setenv("SSO_ENABLED", "sometimes")

    with pytest.raises(ValueError, match="SSO_ENABLED"):
        get_sso_settings()