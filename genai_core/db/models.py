import uuid

from sqlalchemy import (
    Column,
    String,
    Text,
    ForeignKey,
    DateTime,
    Integer,
    BigInteger,
    Boolean,
    LargeBinary,
    JSON,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import UUID


Base = declarative_base()


class Role(Base):
    __tablename__ = "roles"

    role_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=True)

    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    sso_access_allowed = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    sso_required = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    role_id = Column(
        Integer,
        ForeignKey("roles.role_id"),
        nullable=False,
    )

    role = relationship("Role", back_populates="users")

    sessions = relationship(
        "Session",
        back_populates="user",
        foreign_keys="Session.user_id",
    )

    mfa = relationship(
        "UserMFA",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    mfa_recovery_codes = relationship(
        "UserMFARecoveryCode",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    passkeys = relationship(
        "PasskeyCredential",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    external_identities = relationship(
        "ExternalIdentity",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserMFA(Base):
    __tablename__ = "user_mfa"

    user_mfa_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # MFA configuration
    mfa_enabled = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    mfa_secret_encrypted = Column(Text, nullable=True)

    mfa_pending_secret_encrypted = Column(Text, nullable=True)

    mfa_pending_expires_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    mfa_enabled_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    mfa_last_used_step = Column(BigInteger, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="mfa",
    )

class UserMFARecoveryCode(Base):
    __tablename__ = "user_mfa_recovery_codes"

    recovery_code_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code_hash = Column(
        String(255),
        nullable=False,
    )

    used_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="mfa_recovery_codes",
    )


class PasskeyCredential(Base):
    __tablename__ = "passkey_credentials"

    passkey_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # WebAuthn credential IDs and public keys are binary values.
    credential_id = Column(
        LargeBinary,
        nullable=False,
        unique=True,
    )
    public_key = Column(
        LargeBinary,
        nullable=False,
    )
    sign_count = Column(
        BigInteger,
        nullable=False,
        default=0,
        server_default="0",
    )

    name = Column(String(80), nullable=False)
    transports = Column(JSON, nullable=False, default=list)
    device_type = Column(String(32), nullable=True)
    backed_up = Column(Boolean, nullable=False, default=False, server_default="false")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_used_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship(
        "User",
        back_populates="passkeys",
    )

class ExternalIdentity(Base):
    __tablename__ = "external_identities"

    __table_args__ = (
        UniqueConstraint(
            "issuer",
            "subject",
            name="uq_external_identities_issuer_subject",
        ),
    )

    identity_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Exact OIDC issuer identifier (iss claim).
    issuer = Column(
        String(500),
        nullable=False,
    )

    # Stable external identity identifier (sub claim).
    subject = Column(
        String(255),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="external_identities",
    )

class SSOTransaction(Base):
    __tablename__ = "sso_transactions"

    __table_args__ = (
        UniqueConstraint(
            "state_hash",
            name="uq_sso_transactions_state_hash",
        ),
    )

    transaction_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Identifies the configured OIDC provider.
    provider_name = Column(
        String(100),
        nullable=False,
    )

    # Exact issuer associated with this authorization attempt.
    issuer = Column(
        String(500),
        nullable=False,
    )

    # Purpose of this OIDC transaction: login or link.
    purpose = Column(
        String(20),
        nullable=False,
        default="login",
        server_default="login",
    )

    # Local account initiating an authenticated SSO identity-linking flow.
    # NULL for normal SSO login transactions.
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # SHA-256 hash of the original OAuth state.
    state_hash = Column(
        String(64),
        nullable=False,
    )

    # Original OIDC nonce, required for ID-token validation.
    nonce = Column(
        String(255),
        nullable=False,
    )

    # Encrypted PKCE verifier, needed during code exchange.
    code_verifier_encrypted = Column(
        Text,
        nullable=False,
    )

    # Hash of the browser-binding cookie.
    browser_binding_hash = Column(
        String(64),
        nullable=False,
    )

    # Exact redirect URI used in the authorization request.
    redirect_uri = Column(
        String(1000),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )



class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # New UUID-based ownership relationship.
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id"),
        nullable=False,
    )

    # Retained temporarily for application compatibility.
    user_email = Column(
        String,
        ForeignKey("users.email"),
        nullable=False,
    )

    title = Column(String, default="New Chat")
    persona = Column(String, default="default")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="sessions",
        foreign_keys=[user_id],
    )

    messages = relationship("Message", back_populates="session")


class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"))
    role = Column(String)
    content = Column(Text)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    session = relationship("Session", back_populates="messages")
class SSOExchangeCode(Base):
    """
    Short-lived, single-use code exchanged for a GenAI Core session.

    The raw exchange code is never stored in the database.
    Only its SHA-256 hash is persisted.
    """
    __tablename__ = "sso_exchange_codes"
    __table_args__ = (
        UniqueConstraint(
            "code_hash",
            name="uq_sso_exchange_codes_code_hash",
        ),
    )

    exchange_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code_hash = Column(
        String(64),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

# ==================================================
# PASSWORD SETUP TOKENS
# ==================================================

class PasswordSetupToken(Base):
    __tablename__ = "password_setup_tokens"

    token_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # SHA-256 digest only. The original token is never persisted.
    token_hash = Column(
        String(64),
        nullable=False,
        unique=True,
    )

    # Distinguishes initial password setup from an administrator reset.
    purpose = Column(
        String(20),
        nullable=False,
        default="setup",
        server_default="setup",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

# ==================================================
# EMERGENCY ADMINISTRATOR RECOVERY
# ==================================================

class EmergencyRecoveryCredential(Base):
    """
    Stores the hash of the currently active emergency
    administrator recovery code.

    Only one credential is active at a time.
    The raw recovery code is never stored.
    """

    __tablename__ = "emergency_recovery_credentials"

    __table_args__ = (
        CheckConstraint(
            "credential_id = 1",
            name="ck_emergency_recovery_singleton",
        ),
    )

    credential_id = Column(
        Integer,
        primary_key=True,
        default=1,
    )

    code_hash = Column(
        String(64),
        nullable=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )


# ==================================================
# SECURITY AUDIT EVENTS
# ==================================================

class SecurityAuditEvent(Base):
    """
    Records security-sensitive operations without
    storing passwords, recovery codes, or reset tokens.
    """

    __tablename__ = "security_audit_events"

    event_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    event_type = Column(
        String(100),
        nullable=False,
        index=True,
    )

    outcome = Column(
        String(30),
        nullable=False,
    )

    target_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    client_ip = Column(
        String(45),
        nullable=True,
    )

    details = Column(
        JSON,
        nullable=False,
        default=dict,
        server_default="{}",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )