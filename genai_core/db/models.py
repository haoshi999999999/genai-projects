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
    password_hash = Column(String, nullable=False)

    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)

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