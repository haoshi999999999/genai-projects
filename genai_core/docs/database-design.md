# GenAI Core â€” Database Design

## 1. Overview

PostgreSQL stores the application's relational records, including users, roles, chat sessions, messages, authentication credentials, SSO transactions, setup tokens, and security audit events.

Document vector indexes and source documents are stored separately in the document-store filesystem/FAISS layout. They are not represented as the primary document-content store in the relational schema described here.

## 2. Entity relationship overview

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigns
    USERS ||--o{ SESSIONS : owns
    SESSIONS ||--o{ MESSAGES : contains
    USERS ||--o| USER_MFA : configures
    USERS ||--o{ USER_MFA_RECOVERY_CODES : has
    USERS ||--o{ PASSKEY_CREDENTIALS : registers
    USERS ||--o{ EXTERNAL_IDENTITIES : links
    USERS ||--o{ SSO_TRANSACTIONS : initiates
    USERS ||--o{ SSO_EXCHANGE_CODES : receives
    USERS ||--o{ PASSWORD_SETUP_TOKENS : receives
    USERS ||--o{ SECURITY_AUDIT_EVENTS : targets

    ROLES {
        int id PK
        string name
    }
    USERS {
        uuid id PK
        string email UK
        string password_hash
        string role_id FK
        boolean is_active
        boolean sso_access_allowed
        boolean sso_required
    }
    SESSIONS {
        uuid id PK
        uuid user_id FK
        string user_email FK
        string title
        string persona
        datetime created_at
    }
    MESSAGES {
        uuid id PK
        uuid session_id FK
        string role
        text content
        datetime created_at
    }
    USER_MFA {
        uuid user_id PK,FK
        text encrypted_secret
        text pending_secret
        boolean enabled
    }
    USER_MFA_RECOVERY_CODES {
        uuid id PK
        uuid user_id FK
        string code_hash
        datetime used_at
    }
    PASSKEY_CREDENTIALS {
        uuid id PK
        uuid user_id FK
        bytes credential_id UK
        bytes public_key
        int sign_count
    }
    EXTERNAL_IDENTITIES {
        uuid id PK
        uuid user_id FK
        string issuer
        string subject
    }
```

The diagram is a conceptual summary. Consult `db/models.py` and Alembic migrations for exact column types, nullability, constraints, and indexes.

## 3. Core application tables

### roles and users

`roles` stores role definitions. `users` stores local application identities and references a role. The user primary key is a UUID; email is unique. The password hash is nullable to support identity configurations where a local password is not present.

The user record also contains account-active and SSO policy fields.

### sessions and messages

`sessions` belongs to a user and stores conversation-level attributes such as title, persona, and creation time. `messages` belongs to a session and stores the message role, content, and timestamp.

The session model retains a legacy `user_email` foreign-key relationship for compatibility alongside the UUID `user_id` relationship. Treat this as a compatibility detail when designing future schema changes.

## 4. Authentication and security tables

| Table | Purpose |
|---|---|
| `user_mfa` | Encrypted TOTP secret, pending enrollment secret, enabled state, and related verification state |
| `user_mfa_recovery_codes` | Hashed, one-time recovery codes and usage timestamps |
| `passkey_credentials` | WebAuthn credential ID, public key, signature counter, transports, device metadata, and timestamps |
| `external_identities` | Links local users to external OIDC issuer/subject identities |
| `sso_transactions` | Short-lived OIDC login/link transaction state, nonce, encrypted PKCE verifier, browser-binding hash, and consumption state |
| `sso_exchange_codes` | One-time backend exchange codes used to complete application login |
| `password_setup_tokens` | Hashed, expiring, consumable, and revocable password-setup tokens |
| `emergency_recovery_credentials` | Singleton emergency recovery credential with hash and lifecycle fields |
| `security_audit_events` | Security event type, outcome, target user, client IP, JSON details, and timestamp |

Sensitive credentials are stored as hashes or encrypted values where appropriate. Plaintext secrets and tokens should not be persisted.

## 5. Important integrity rules

The model and migration layer define important relationships and constraints, including:
- Unique user email.
- User-to-role foreign key.
- Session-to-user and message-to-session foreign keys.
- Unique OIDC issuer/subject identity pairing.
- Unique passkey credential identifiers.
- One-to-one user MFA relationship.
- One-time/consumption state for recovery and exchange credentials.
- A check constraint enforcing the singleton emergency recovery record.

The exact `ON DELETE` behavior and index definitions should be verified in the current Alembic migration history before modifying schema behavior.

## 6. Transaction boundaries in chat

The non-streaming chat endpoint follows this sequence:
1. Resolve the authenticated user.
2. Verify that the requested session belongs to that user.
3. Insert and commit the user message.
4. Run the agent.
5. Insert and commit the assistant message.
6. Update and commit the session title.
7. Return the assistant reply.

Because user-message persistence happens before agent execution, an agent failure can leave the user message stored without a corresponding successful assistant response. The endpoint currently catches agent errors and returns a fallback assistant message.

## 7. Database access

The backend uses SQLAlchemy's asynchronous engine and `AsyncSession`. FastAPI receives a database session through the `get_db` dependency. Alembic manages schema migrations.

Keep database credentials in environment configuration. Do not commit local `.env` files or production connection strings.

## 8. Schema change workflow

For schema changes:
1. Update the SQLAlchemy model.
2. Generate or write an Alembic migration.
3. Review the generated migration carefully, including data migration and downgrade behavior.
4. Apply it to a disposable/test database.
5. Run the test suite.
6. Verify constraints and indexes against the resulting database.
7. Back up production data before applying migrations in a production environment.

Do not rely on ORM model definitions alone as a complete description of the deployed schema; migration history determines how existing databases reached their current state.
