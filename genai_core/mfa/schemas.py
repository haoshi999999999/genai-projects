from pydantic import BaseModel, ConfigDict, Field


# ==========================================
# MFA ENROLLMENT
# ==========================================

class ConfirmMFAEnrollmentRequest(BaseModel):
    code: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )


class MFAEnrollmentResponse(BaseModel):
    provisioning_uri: str
    expires_at: str


class MFAEnrollmentStatusResponse(BaseModel):
    status: str
    message: str


# ==========================================
# MFA STATUS
# ==========================================

class MFAStatusResponse(BaseModel):
    mfa_enabled: bool


# ==========================================
# MFA DISABLE
# ==========================================

class DisableMFARequest(BaseModel):
    code: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )


# ==========================================
# RECOVERY CODES
# ==========================================

class RegenerateRecoveryCodesRequest(BaseModel):
    code: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )


class RecoveryCodesResponse(BaseModel):
    recovery_codes: list[str]


# ==========================================
# MFA LOGIN
# ==========================================

class MFALoginRequest(BaseModel):
    challenge_token: str
    code: str = Field(
        min_length=6,
        max_length=32
    )


class MFAChallengeResponse(BaseModel):
    status: str
    mfa_required: bool
    challenge_token: str
    token_type: str = "bearer"


class MFAAccessTokenResponse(BaseModel):
    status: str
    access_token: str
    token_type: str = "bearer"