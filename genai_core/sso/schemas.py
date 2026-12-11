from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SSOExchangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(
        min_length=40,
        max_length=256,
    )


class SSOExchangeResponse(BaseModel):
    status: Literal["authenticated", "mfa_required"]
    mfa_required: bool
    token_type: Literal["bearer"] = "bearer"

    access_token: str | None = None
    challenge_token: str | None = None
