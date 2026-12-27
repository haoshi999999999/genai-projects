# GenAI Core â€” Authentication and Security

## 1. Security model

GenAI Core combines application authentication, authorization, and stronger authentication methods. The backend validates access tokens and applies user- and administrator-level dependencies to protected endpoints.

```mermaid
flowchart TD
    Client[Browser client]
    Login[Password / SSO / Passkey authentication]
    MFA{MFA challenge required?}
    Verify[Verify TOTP or recovery code]
    JWT[Issue application access token]
    API[Protected FastAPI endpoint]
    AuthZ[User ownership / RBAC checks]
    Resource[Application resource]

    Client --> Login --> MFA
    MFA -- Yes --> Verify --> JWT
    MFA -- No --> JWT
    JWT --> API --> AuthZ --> Resource
```

## 2. Password authentication and JWT

The application supports local password authentication and issues application JWT access tokens after successful authentication. Password verification uses the configured password-hashing implementation, with compatibility handling for older password hashes in the authentication path.

The JWT is an application credential. It is distinct from an identity provider's OIDC tokens. Protected frontend API calls include the application authorization header through the shared API service.

Security considerations:
- Use a strong, unique JWT signing secret.
- Keep secrets out of source control.
- Use TLS outside localhost development.
- Define token expiration and rotation/revocation behavior.
- Apply rate limiting to authentication endpoints.
- Do not log passwords, raw tokens, recovery codes, or private key material.

## 3. RBAC and account controls

Roles are represented relationally and users reference a role. The backend has an administrator dependency that checks the authenticated user's role.

Administrative safeguards include protections against self-disable, self-delete, and self-demotion, as well as protection against demoting the last active administrator.

Session ownership is checked before chat data is accessed. Authorization should be enforced server-side; hiding a frontend control is not an authorization boundary.

## 4. OpenID Connect SSO

The application integrates with an OIDC identity provider such as Keycloak. External identities are associated with local users using issuer and subject identifiers.

The SSO flow includes transaction state, nonce, PKCE, browser binding, and a backend exchange-code step. The browser receives an application exchange code rather than using the identity provider's access token as the application's own session credential.

The user model supports SSO access policy flags:
- SSO allowed: the user may use the linked SSO identity.
- SSO required: password login is not offered as an alternative under the configured policy.

The application distinguishes login and account-linking transactions. Account linking must ensure that the authenticated local user is the intended owner of the identity being linked.

SSO availability depends on application configuration, the user's policy, and whether an external identity is linked. Local development commonly uses a Keycloak realm and client configured through environment variables.

## 5. TOTP MFA and recovery codes

The MFA implementation supports time-based one-time passwords (TOTP). The documented configuration uses six-digit codes with a 30-second time step and a narrow verification window.

The MFA secret is encrypted at rest. Recovery codes are stored as hashes and are intended for one-time use. Recovery codes provide an alternate verification method when the authenticator device is unavailable; they should be generated and stored securely before the user loses access to the authenticator.

The login flow distinguishes the authentication method used before the MFA challenge (password or SSO). The challenge token carries its purpose and authentication-method context, and verification checks that context rather than treating every MFA challenge as interchangeable.

Administrative MFA reset is a separate privileged operation and should be audited.

## 6. WebAuthn passkeys

The passkey feature uses WebAuthn registration and authentication ceremonies. The relying-party ID, display name, and allowed origin are configured through environment settings.

Registration stores credential metadata and the public key. Authentication verifies the signed challenge and credential properties. The server maintains challenge state with a limited lifetime and validates the expected origin and relying-party context.

A passkey is a public-key credential. The private key remains with the authenticator; the application stores the public key and related credential metadata.

## 7. Rate limiting and fail-closed behavior

Redis is used by the authentication rate-limiting implementation. The configured behavior is fail-closed when the rate-limit dependency is unavailable: authentication requests can be rejected rather than silently bypassing the control.

This improves protection but makes Redis availability part of the authentication service's operational dependency. Production deployments need health checks, alerting, capacity planning, and a documented recovery procedure.

## 8. Audit and account lifecycle

The schema includes security audit events for recording security-relevant actions and outcomes. Sensitive values should not be placed in audit details.

Account deletion is designed to remove local application data associated with the account, including linked authentication records and private application data. It does not delete the corresponding account at the external identity provider.

## 9. Production-hardening checklist

Before production use, review:
- TLS and secure cookie settings.
- JWT lifetime, rotation, revocation, and signing-key management.
- Password policy and legacy hash migration.
- Login, MFA, passkey, and SSO rate limits.
- CSRF and browser-origin protections where applicable.
- OIDC issuer, audience, redirect URI, nonce, state, PKCE, and account-linking validation.
- MFA secret encryption-key storage and rotation.
- Recovery-code display, storage, regeneration, and audit behavior.
- Passkey challenge expiration, origin validation, and credential revocation.
- Administrator action auditing and alerting.
- Backup and recovery of authentication data.
- Dependency patching and security testing.

This document describes implemented design elements and review areas; it is not a claim of formal security certification or penetration-test completion.
