# ============================================================
# 1. Imports
# ============================================================

import os

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv
from cryptography.fernet import Fernet


# ============================================================
# 2. Environment Configuration
# ============================================================

# Load the application-level .env file.
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"

load_dotenv(dotenv_path=ENV_FILE)


# ============================================================
# 3. SSO Settings Model
# ============================================================

@dataclass(frozen=True)
class SSOSettings:
    """
    Immutable configuration for the SSO integration.

    Supports multiple OIDC identity providers.
    Keycloak is the default provider for local development.
    """

    enabled: bool
    provider_name: str
    issuer_url: str
    client_id: str
    client_secret: str
    redirect_uri: str
    frontend_callback_url: str
    scopes: tuple[str, ...]


# ============================================================
# 4. Environment Variable Parsing
# ============================================================

def _parse_bool(value: str) -> bool:
    """
    Convert an environment variable into a boolean.

    Accepted true values:
        true, 1, yes, on

    Accepted false values:
        false, 0, no, off
    """

    normalized = value.strip().lower()

    if normalized in {"true", "1", "yes", "on"}:
        return True

    if normalized in {"false", "0", "no", "off"}:
        return False

    raise ValueError(
        "SSO_ENABLED must be a valid boolean value."
    )


# ============================================================
# 5. URL Validation
# ============================================================

def _validate_url(
    value: str,
    setting_name: str,
) -> None:
    """
    Validate an HTTP or HTTPS URL.

    Rules:
    - Only HTTP and HTTPS are accepted.
    - A hostname is required.
    - Embedded usernames and passwords are rejected.
    - URL fragments are rejected.
    - HTTP is permitted only for local development.
    """

    try:
        parsed = urlsplit(value)

        # Accessing .port also validates the port syntax/range.
        _ = parsed.port

    except ValueError as exc:
        raise ValueError(
            f"{setting_name} must be a valid HTTP or HTTPS URL."
        ) from exc

    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.fragment
    ):
        raise ValueError(
            f"{setting_name} must be a valid HTTP or HTTPS URL."
        )

    is_local = parsed.hostname in {
        "localhost",
        "127.0.0.1",
        "::1",
    }

    if parsed.scheme != "https" and not is_local:
        raise ValueError(
            f"{setting_name} must use HTTPS outside local development."
        )


def _validate_issuer_url(value: str) -> None:
    """
    Apply OIDC-specific validation to the issuer URL.

    An OIDC issuer identifier must not contain
    query strings or fragments.
    """

    parsed = urlsplit(value)

    if parsed.query or parsed.fragment:
        raise ValueError(
            "SSO_ISSUER_URL must not contain a query string or fragment."
        )


# ============================================================
# 6. Transaction Encryption Key Validation
# ============================================================

def _validate_transaction_encryption_key() -> None:
    """
    Ensure the dedicated SSO transaction encryption key is valid.

    Fernet requires a URL-safe Base64-encoded 32-byte key.
    This key must remain stable across application restarts.
    """

    encryption_key = os.getenv(
        "SSO_TRANSACTION_ENCRYPTION_KEY"
    )

    if not encryption_key:
        raise ValueError(
            "SSO_TRANSACTION_ENCRYPTION_KEY is required when SSO is enabled."
        )

    try:
        Fernet(encryption_key.encode("utf-8"))

    except (ValueError, TypeError) as exc:
        raise ValueError(
            "SSO_TRANSACTION_ENCRYPTION_KEY is invalid. "
            "Generate a valid Fernet key."
        ) from exc


# ============================================================
# 7. SSO Configuration Loader
# ============================================================

def get_sso_settings() -> SSOSettings:
    """
    Load and validate SSO configuration from environment variables.

    When SSO is disabled, provider credentials are not required.

    When SSO is enabled, all required settings must be valid.
    """

    # --------------------------------------------------------
    # 7.1 Load environment variables
    # --------------------------------------------------------

    settings = SSOSettings(
        enabled=_parse_bool(
            os.getenv("SSO_ENABLED", "false")
        ),

        provider_name=os.getenv(
            "SSO_PROVIDER_NAME", "keycloak"
        ).strip(),

        issuer_url=os.getenv(
            "SSO_ISSUER_URL", ""
        ).strip(),

        client_id=os.getenv(
            "SSO_CLIENT_ID", ""
        ).strip(),

        client_secret=os.getenv(
            "SSO_CLIENT_SECRET", ""
        ),

        redirect_uri=os.getenv(
            "SSO_REDIRECT_URI", ""
        ).strip(),

        frontend_callback_url=os.getenv(
            "SSO_FRONTEND_CALLBACK_URL", ""
        ).strip(),

        scopes=tuple(
            os.getenv(
                "SSO_SCOPES", "openid profile email"
            ).split()
        ),
    )

    # --------------------------------------------------------
    # 7.2 Return early when SSO is disabled
    # --------------------------------------------------------

    if not settings.enabled:
        return settings

    # --------------------------------------------------------
    # 7.3 Validate required settings
    # --------------------------------------------------------

    required_values = {
        "SSO_PROVIDER_NAME": settings.provider_name,
        "SSO_ISSUER_URL": settings.issuer_url,
        "SSO_CLIENT_ID": settings.client_id,
        "SSO_CLIENT_SECRET": settings.client_secret,
        "SSO_REDIRECT_URI": settings.redirect_uri,
        "SSO_FRONTEND_CALLBACK_URL": settings.frontend_callback_url,
    }

    missing = [
        name
        for name, value in required_values.items()
        if not value.strip()
    ]

    if missing:
        raise ValueError(
            "Missing required SSO settings: "
            + ", ".join(missing)
        )

    # --------------------------------------------------------
    # 7.4 Validate OIDC scopes
    # --------------------------------------------------------

    if not settings.scopes or "openid" not in settings.scopes:
        raise ValueError(
            "SSO_SCOPES must include the openid scope."
        )

    # --------------------------------------------------------
    # 7.5 Reject placeholder client secrets
    # --------------------------------------------------------

    placeholder_values = {
        "replace-with-keycloak-client-secret",
        "your-client-secret",
        "changeme",
        "placeholder",
    }

    if settings.client_secret.strip().lower() in placeholder_values:
        raise ValueError(
            "SSO_CLIENT_SECRET still contains a placeholder value."
        )

    # --------------------------------------------------------
    # 7.6 Validate transaction encryption key
    # --------------------------------------------------------

    _validate_transaction_encryption_key()

    # --------------------------------------------------------
    # 7.7 Validate issuer URL
    # --------------------------------------------------------

    _validate_url(
        settings.issuer_url,
        "SSO_ISSUER_URL",
    )

    _validate_issuer_url(settings.issuer_url)

    # --------------------------------------------------------
    # 7.8 Validate callback URLs
    # --------------------------------------------------------

    _validate_url(
        settings.redirect_uri,
        "SSO_REDIRECT_URI",
    )

    _validate_url(
        settings.frontend_callback_url,
        "SSO_FRONTEND_CALLBACK_URL",
    )

    # --------------------------------------------------------
    # 7.9 Return validated settings
    # --------------------------------------------------------

    return settings
