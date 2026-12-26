import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from authlib.integrations.httpx_client import AsyncOAuth2Client
from authlib.oidc.core import CodeIDToken
from joserfc import jwt
from joserfc.jwk import KeySet
from joserfc.jws import JWSRegistry
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sso.config import SSOSettings
from sso.crypto import (
    decrypt_code_verifier,
    encrypt_code_verifier,
    generate_pkce_pair,
    generate_random_token,
    hash_token,
)
from sso.repository import (
    DefaultRoleNotFoundError,
    EmailAlreadyExistsError,
    IdentityAlreadyLinkedError,
    LinkTargetUnavailableError,
    SSORepository,
)


logger = logging.getLogger(__name__)

TRANSACTION_LIFETIME = timedelta(minutes=10)
EXCHANGE_CODE_LIFETIME = timedelta(seconds=90)
HTTP_TIMEOUT_SECONDS = 10.0

# Deliberately exclude "none" and symmetric algorithms.
# Keycloak's default RS256 is supported.
ALLOWED_ID_TOKEN_ALGORITHMS = {
    "RS256",
    "RS384",
    "RS512",
    "PS256",
    "PS384",
    "PS512",
    "ES256",
    "ES384",
    "ES512",
}


class SSOAuthenticationError(Exception):
    """Raised when an SSO authentication attempt cannot be completed."""


class OIDCProviderError(SSOAuthenticationError):
    """Raised when OIDC discovery or provider communication fails."""


class SSOService:
    def __init__(
        self,
        db: AsyncSession,
        settings: SSOSettings,
    ):
        self.db = db
        self.settings = settings
        self.repository = SSORepository(db)

    # ---------------------------------------------------------
    # OIDC discovery and endpoint validation
    # ---------------------------------------------------------

    @staticmethod
    def _validate_endpoint_url(value: str, setting_name: str) -> None:
        try:
            parsed = urlsplit(value)
            _ = parsed.port
        except ValueError as exc:
            raise OIDCProviderError(
                f"The identity provider returned an invalid {setting_name}."
            ) from exc

        if (
            parsed.scheme not in {"https", "http"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.fragment
        ):
            raise OIDCProviderError(
                f"The identity provider returned an invalid {setting_name}."
            )

        is_local = parsed.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }

        if parsed.scheme != "https" and not is_local:
            raise OIDCProviderError(
                f"The identity provider returned an insecure {setting_name}."
            )

    async def _get_discovery_document(self) -> dict[str, Any]:
        issuer = self.settings.issuer_url.rstrip("/")
        discovery_url = (
            f"{issuer}/.well-known/openid-configuration"
        )

        try:
            async with httpx.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS
            ) as client:
                response = await client.get(discovery_url)
                response.raise_for_status()
                metadata = response.json()

        except Exception as exc:
            logger.warning(
                "OIDC discovery request failed for provider %s.",
                self.settings.provider_name,
            )
            raise OIDCProviderError(
                "Unable to contact the configured identity provider."
            ) from exc

        if not isinstance(metadata, dict):
            raise OIDCProviderError(
                "The identity provider returned invalid discovery metadata."
            )

        # OIDC issuer comparison is exact. Do not normalize this value.
        if metadata.get("issuer") != self.settings.issuer_url:
            raise OIDCProviderError(
                "The identity provider issuer does not match configuration."
            )

        required_endpoints = (
            "authorization_endpoint",
            "token_endpoint",
            "jwks_uri",
        )

        for endpoint_name in required_endpoints:
            endpoint = metadata.get(endpoint_name)

            if not isinstance(endpoint, str) or not endpoint:
                raise OIDCProviderError(
                    f"The identity provider is missing {endpoint_name}."
                )

            self._validate_endpoint_url(endpoint, endpoint_name)

        return metadata

    # ---------------------------------------------------------
    # Start authorization-code flow
    # ---------------------------------------------------------

    async def begin_login(
        self,
        browser_binding: str,
        force_reauthentication: bool = False,
        purpose: str = "login",
        user_id: UUID | None = None,
    ) -> str:
        if not self.settings.enabled:
            raise SSOAuthenticationError("SSO is disabled.")

        # Validate transaction purpose before performing any
        # browser-binding checks or contacting the identity provider.
        if purpose not in {"login", "link"}:
            raise SSOAuthenticationError(
                "Invalid SSO transaction purpose."
            )

        if purpose == "link" and user_id is None:
            raise SSOAuthenticationError(
                "An authenticated user is required for account linking."
            )

        if purpose == "login" and user_id is not None:
            raise SSOAuthenticationError(
                "Invalid login transaction."
            )

        if not browser_binding:
            raise SSOAuthenticationError(
                "A browser binding is required."
            )

        metadata = await self._get_discovery_document()

        state = generate_random_token()
        nonce = generate_random_token()
        code_verifier, code_challenge = generate_pkce_pair()

        oauth_client = AsyncOAuth2Client(
            client_id=self.settings.client_id,
            client_secret=self.settings.client_secret,
            scope=" ".join(self.settings.scopes),
            redirect_uri=self.settings.redirect_uri,
            token_endpoint_auth_method="client_secret_basic",
            timeout=HTTP_TIMEOUT_SECONDS,
        )

        authorization_params = {}

        if force_reauthentication:
            authorization_params["prompt"] = "login"

        try:
            authorization_url, returned_state = (
                oauth_client.create_authorization_url(
                    metadata["authorization_endpoint"],
                    state=state,
                    nonce=nonce,
                    redirect_uri=self.settings.redirect_uri,
                    scope=" ".join(self.settings.scopes),
                    code_challenge=code_challenge,
                    code_challenge_method="S256",
                    **authorization_params,
                )
            )
        finally:
            await oauth_client.aclose()

        if returned_state != state:
            raise SSOAuthenticationError(
                "Unable to initialize the SSO authorization request."
            )

        await self.repository.create_transaction(
            provider_name=self.settings.provider_name,
            issuer=self.settings.issuer_url,
            state_hash=hash_token(state),
            nonce=nonce,
            code_verifier_encrypted=encrypt_code_verifier(
                code_verifier
            ),
            browser_binding_hash=hash_token(browser_binding),
            redirect_uri=self.settings.redirect_uri,
            expires_at=(
                datetime.now(timezone.utc)
                + TRANSACTION_LIFETIME
            ),
            purpose=purpose,
            user_id=user_id,
        )

        # The authorization transaction must be durable before
        # the browser leaves GenAI Core for the identity provider.
        await self.db.commit()

        return str(authorization_url)

    async def begin_link(
        self,
        user_id: UUID,
        browser_binding: str,
    ) -> str:
        """
        Start an authenticated external-identity linking flow.

        The target user ID comes from the authenticated backend
        dependency, never from browser-provided request data.
        """

        return await self.begin_login(
            browser_binding=browser_binding,
            force_reauthentication=True,
            purpose="link",
            user_id=user_id,
        )

    # ---------------------------------------------------------
    # Consume a failed/cancelled provider authorization
    # ---------------------------------------------------------

    async def cancel_login(
        self,
        state: str,
        browser_binding: str,
    ) -> bool:
        if not state or not browser_binding:
            return False

        transaction = await self.repository.consume_transaction(
            state_hash=hash_token(state),
            browser_binding_hash=hash_token(browser_binding),
            provider_name=self.settings.provider_name,
            issuer=self.settings.issuer_url,
        )

        await self.db.commit()
        return transaction is not None

    # ---------------------------------------------------------
    # Exchange authorization code and validate ID token
    # ---------------------------------------------------------

    async def _exchange_authorization_code(
        self,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        oauth_client = AsyncOAuth2Client(
            client_id=self.settings.client_id,
            client_secret=self.settings.client_secret,
            scope=" ".join(self.settings.scopes),
            redirect_uri=redirect_uri,
            token_endpoint_auth_method="client_secret_basic",
            timeout=HTTP_TIMEOUT_SECONDS,
        )

        try:
            token = await oauth_client.fetch_token(
                metadata["token_endpoint"],
                grant_type="authorization_code",
                code=code,
                redirect_uri=redirect_uri,
                code_verifier=code_verifier,
            )
        except Exception as exc:
            logger.warning(
                "OIDC authorization-code exchange failed for provider %s.",
                self.settings.provider_name,
            )
            raise SSOAuthenticationError(
                "The identity provider could not complete authentication."
            ) from exc
        finally:
            await oauth_client.aclose()

        if not isinstance(token, dict):
            raise SSOAuthenticationError(
                "The identity provider returned an invalid token response."
            )

        return token

    async def _get_jwks(
        self,
        jwks_uri: str,
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS
            ) as client:
                response = await client.get(jwks_uri)
                response.raise_for_status()
                jwks = response.json()

        except Exception as exc:
            logger.warning(
                "Unable to retrieve OIDC signing keys for provider %s.",
                self.settings.provider_name,
            )
            raise OIDCProviderError(
                "Unable to retrieve identity-provider signing keys."
            ) from exc

        if not isinstance(jwks, dict) or not isinstance(
            jwks.get("keys"), list
        ):
            raise OIDCProviderError(
                "The identity provider returned invalid signing keys."
            )

        return jwks

    async def _validate_id_token(
        self,
        token: dict[str, Any],
        nonce: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        encoded_id_token = token.get("id_token")

        if not isinstance(encoded_id_token, str) or not encoded_id_token:
            raise SSOAuthenticationError(
                "The identity provider did not return an ID token."
            )

        supported_algorithms = metadata.get(
            "id_token_signing_alg_values_supported",
            ["RS256"],
        )

        if not isinstance(supported_algorithms, list):
            raise OIDCProviderError(
                "The identity provider returned invalid signing algorithms."
            )

        algorithms = (
            set(supported_algorithms)
            & ALLOWED_ID_TOKEN_ALGORITHMS
        )

        if not algorithms:
            raise OIDCProviderError(
                "The identity provider has no supported secure signing algorithm."
            )

        jwks = await self._get_jwks(metadata["jwks_uri"])
        key_set = KeySet.import_key_set(jwks)

        try:
            decoded = jwt.decode(
                encoded_id_token,
                key=key_set,
                registry=JWSRegistry(
                    algorithms=sorted(algorithms),
                    strict_check_header=True,
                ),
            )

            claims = CodeIDToken(
                decoded.claims,
                decoded.header,
                {
                    "iss": {
                        "values": [self.settings.issuer_url],
                    }
                },
                {
                    "nonce": nonce,
                    "client_id": self.settings.client_id,
                    **(
                        {"access_token": token["access_token"]}
                        if token.get("access_token")
                        else {}
                    ),
                },
            )

            # Validates standard OIDC claims such as issuer, subject,
            # audience, expiry, issued-at and nonce.
            claims.validate(leeway=60)

        except Exception as exc:
            logger.warning(
                "OIDC ID-token validation failed for provider %s.",
                self.settings.provider_name,
            )
            raise SSOAuthenticationError(
                "The identity provider returned an invalid ID token."
            ) from exc

        # Explicit audience and authorized-party checks make the
        # intended client binding clear and independently enforced.
        audience = claims.get("aud")

        if isinstance(audience, str):
            audiences = [audience]
        elif isinstance(audience, list):
            audiences = audience
        else:
            audiences = []

        if self.settings.client_id not in audiences:
            raise SSOAuthenticationError(
                "The ID token was not issued for this application."
            )

        authorized_party = claims.get("azp")

        if authorized_party and authorized_party != self.settings.client_id:
            raise SSOAuthenticationError(
                "The ID token has an unexpected authorized party."
            )

        if len(audiences) > 1 and authorized_party != self.settings.client_id:
            raise SSOAuthenticationError(
                "The ID token is missing the expected authorized party."
            )

        subject = claims.get("sub")

        if not isinstance(subject, str) or not subject.strip():
            raise SSOAuthenticationError(
                "The identity provider returned an invalid subject."
            )

        if claims.get("iss") != self.settings.issuer_url:
            raise SSOAuthenticationError(
                "The ID token issuer is invalid."
            )

        if claims.get("nonce") != nonce:
            raise SSOAuthenticationError(
                "The ID token nonce is invalid."
            )

        return dict(claims)

    # ---------------------------------------------------------
    # Resolve or provision the local GenAI Core user
    # ---------------------------------------------------------

    async def _resolve_local_user(
        self,
        claims: dict[str, Any],
    ):
        issuer = claims["iss"]
        subject = claims["sub"]

        existing_user = (
            await self.repository.get_user_by_external_identity(
                issuer=issuer,
                subject=subject,
            )
        )

        if existing_user is not None:
            if not existing_user.is_active:
                raise SSOAuthenticationError(
                    "This application account is disabled. "
                    "Contact an administrator."
                )

            if not existing_user.sso_access_allowed:
                raise SSOAuthenticationError(
                    "SSO access is disabled for this account. "
                    "Contact an administrator."
                )

            return existing_user

        # Automatic SSO provisioning is disabled.
        # Only explicitly linked GenAI Core accounts can use SSO.
        raise SSOAuthenticationError(
            "No GenAI Core account is linked to this SSO identity. "
            "Contact an administrator."
        )

    # ---------------------------------------------------------
    # OLD SSO AUTO-PROVISIONING LOGIC (temporarily commented out)
    # Retained below for reference.
    # ---------------------------------------------------------

    # async def _resolve_local_user(
    #     self,
    #     claims: dict[str, Any],
    # ):
    #     issuer = claims["iss"]
    #     subject = claims["sub"]

    #     existing_user = (
    #         await self.repository.get_user_by_external_identity(
    #             issuer=issuer,
    #             subject=subject,
    #         )
    #     )

    #     if existing_user is not None:
    #         if not existing_user.is_active:
    #             raise SSOAuthenticationError(
    #                 "This application account is disabled. "
    #                 "Contact an administrator."
    #             )

    #         if not existing_user.sso_access_allowed:
    #             raise SSOAuthenticationError(
    #                 "SSO access is disabled for this account. "
    #                 "Contact an administrator."
    #             )

    #         return existing_user

    #     # A new local account requires a verified email.
    #     # Existing external identities remain resolvable by
    #     # issuer + subject even if the provider later omits email.
    #     email = claims.get("email")

    #     if (
    #         not isinstance(email, str)
    #         or not email.strip()
    #         or claims.get("email_verified") is not True
    #     ):
    #         raise SSOAuthenticationError(
    #             "A new account requires a verified email address."
    #         )

    #     first_name = claims.get("given_name")
    #     last_name = claims.get("family_name")

    #     if not isinstance(first_name, str):
    #         first_name = None

    #     if not isinstance(last_name, str):
    #         last_name = None

    #     try:
    #         user = await self.repository.create_sso_user(
    #             email=email,
    #             issuer=issuer,
    #             subject=subject,
    #             first_name=first_name,
    #             last_name=last_name,
    #         )

    #         await self.db.commit()
    #         return user

    #     except EmailAlreadyExistsError as exc:
    #         await self.db.rollback()
    #         raise SSOAuthenticationError(
    #             "An account with this email already exists. "
    #             "Sign in using that account before linking another identity."
    #         ) from exc

    #     except DefaultRoleNotFoundError as exc:
    #         await self.db.rollback()
    #         logger.error("The local default user role is missing.")
    #         raise SSOAuthenticationError(
    #             "The application is not configured to provision new users."
    #         ) from exc

    #     except IntegrityError as exc:
    #         # Another callback may have created this external identity
    #         # concurrently. Re-resolve it after rolling back.
    #         await self.db.rollback()

    #         existing_user = (
    #             await self.repository.get_user_by_external_identity(
    #                 issuer=issuer,
    #                 subject=subject,
    #             )
    #         )

    #         if existing_user is not None:
    #             if not existing_user.is_active:
    #                 raise SSOAuthenticationError(
    #                     "This application account is disabled. "
    #                     "Contact an administrator."
    #                 )

    #             if not existing_user.sso_access_allowed:
    #                 raise SSOAuthenticationError(
    #                     "SSO access is disabled for this account. "
    #                     "Contact an administrator."
    #                 )

    #             return existing_user

    #         raise SSOAuthenticationError(
    #             "Unable to create the local user account."
    #         ) from exc

    # ---------------------------------------------------------
    # Complete callback and issue one-time exchange code
    # ---------------------------------------------------------

    async def complete_login(
        self,
        code: str,
        state: str,
        browser_binding: str,
    ) -> str | None:
        if not code or not state or not browser_binding:
            raise SSOAuthenticationError(
                "The SSO callback is missing required information."
            )

        transaction = await self.repository.consume_transaction(
            state_hash=hash_token(state),
            browser_binding_hash=hash_token(browser_binding),
            provider_name=self.settings.provider_name,
            issuer=self.settings.issuer_url,
        )

        if transaction is None:
            await self.db.rollback()
            raise SSOAuthenticationError(
                "The SSO transaction is invalid, expired or already used."
            )

        # Copy all required fields before committing. The session may
        # expire ORM attributes on commit, depending on its configuration.
        transaction_nonce = transaction.nonce
        encrypted_verifier = transaction.code_verifier_encrypted
        redirect_uri = transaction.redirect_uri
        transaction_purpose = transaction.purpose
        transaction_user_id = transaction.user_id

        # Consume state before making outbound requests. A callback
        # cannot replay the same authorization transaction.
        await self.db.commit()

        try:
            code_verifier = decrypt_code_verifier(
                encrypted_verifier
            )
        except (ValueError, RuntimeError) as exc:
            raise SSOAuthenticationError(
                "The SSO transaction could not be validated."
            ) from exc

        metadata = await self._get_discovery_document()

        token = await self._exchange_authorization_code(
            code=code,
            redirect_uri=redirect_uri,
            code_verifier=code_verifier,
            metadata=metadata,
        )

        claims = await self._validate_id_token(
            token=token,
            nonce=transaction_nonce,
            metadata=metadata,
        )

        # -----------------------------------------------------
        # Account-linking transaction
        # -----------------------------------------------------

        if transaction_purpose == "link":
            if transaction_user_id is None:
                raise SSOAuthenticationError(
                    "The account-linking transaction is invalid."
                )

            try:
                await self.repository.link_external_identity(
                    user_id=transaction_user_id,
                    issuer=claims["iss"],
                    subject=claims["sub"],
                )

                await self.db.commit()

                logger.info(
                    "An external identity was linked to a local account."
                )

                # Linking is not authentication. Do not issue
                # an exchange code or a new application session.
                return None

            except IdentityAlreadyLinkedError as exc:
                await self.db.rollback()

                raise SSOAuthenticationError(
                    "This identity is already linked to another account."
                ) from exc

            except LinkTargetUnavailableError as exc:
                await self.db.rollback()

                raise SSOAuthenticationError(
                    "The local account is unavailable for linking."
                ) from exc

            except IntegrityError as exc:
                # Protect against concurrent linking attempts.
                await self.db.rollback()

                existing_user = (
                    await self.repository.get_user_by_external_identity(
                        issuer=claims["iss"],
                        subject=claims["sub"],
                    )
                )

                if (
                    existing_user is not None
                    and existing_user.user_id == transaction_user_id
                    and existing_user.is_active
                ):
                    # Another request linked the same identity
                    # to this same account. Treat as idempotent.
                    return None

                raise SSOAuthenticationError(
                    "This identity could not be linked to the account."
                ) from exc

        # -----------------------------------------------------
        # Normal SSO login transaction
        # -----------------------------------------------------

        if transaction_purpose != "login":
            raise SSOAuthenticationError(
                "The SSO transaction purpose is invalid."
            )

        user = await self._resolve_local_user(claims)

        raw_exchange_code = generate_random_token()

        await self.repository.create_exchange_code(
            user_id=UUID(str(user.user_id)),
            code_hash=hash_token(raw_exchange_code),
            expires_at=(
                datetime.now(timezone.utc)
                + EXCHANGE_CODE_LIFETIME
            ),
        )

        await self.db.commit()

        return raw_exchange_code