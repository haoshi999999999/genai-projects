from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class CeremonyOptionsResponse(BaseModel):
    challenge_id: str
    options: dict[str, Any]


class RegisterPasskeyRequest(BaseModel):
    challenge_id: str = Field(min_length=32, max_length=64)
    credential: dict[str, Any]
    name: str = Field(min_length=1, max_length=80)


class PasskeyLoginOptionsRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)


class AuthenticatePasskeyRequest(BaseModel):
    challenge_id: str = Field(min_length=32, max_length=64)
    credential: dict[str, Any]


class PasskeySummary(BaseModel):
    passkey_id: UUID
    name: str
    created_at: datetime
    last_used_at: datetime | None


class PasskeyListResponse(BaseModel):
    passkeys: list[PasskeySummary]


class PasskeyCreatedResponse(BaseModel):
    status: str
    passkey: PasskeySummary


class PasskeyDeletedResponse(BaseModel):
    status: str
    message: str


class PasskeyLoginResponse(BaseModel):
    status: str = "logged_in"
    access_token: str
    token_type: str = "bearer"
