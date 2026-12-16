from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CreateUserRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    email: str
    first_name: str | None = None
    last_name: str | None = None
    role: str
    is_active: bool
    sso_access_allowed: bool
    sso_required: bool
    password_configured: bool
    identity_linked: bool
    mfa_enabled: bool = False
    status: str


class UpdateUserRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")
    first_name: str | None = None
    last_name: str | None = None
    password: str | None = None


class DeleteUserResponse(BaseModel):
    email: str
    status: str


class UpdateUserRoleRequest(BaseModel):
    role: str


class UpdateUserStatusRequest(BaseModel):
    is_active: bool



class UpdateUserSSORequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sso_access_allowed: bool
    sso_required: bool
