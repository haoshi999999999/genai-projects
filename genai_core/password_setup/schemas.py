from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PasswordSetupLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    setup_url: str
    expires_at: datetime


class PasswordSetupCompleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=1, max_length=256)
    password: str = Field(min_length=1)


class PasswordSetupCompleteResponse(BaseModel):
    message: str
