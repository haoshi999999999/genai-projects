from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EmergencyRecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    recovery_code: str = Field(min_length=20, max_length=256)


class EmergencyRecoveryResponse(BaseModel):
    message: str
    reset_url: str
    expires_at: datetime