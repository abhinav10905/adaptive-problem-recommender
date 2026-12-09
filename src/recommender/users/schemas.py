
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
)


# -------------------------
# Authentication schemas
# -------------------------

class UserRegister(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


class UserLogin(BaseModel):
    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128
    )


class UserResponse(BaseModel):
    id: UUID
    username: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# -------------------------
# User profile schemas
# -------------------------

class UserProfileUpdate(BaseModel):
    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=50
    )

    email: EmailStr | None = None


# -------------------------
# User preference schemas
# -------------------------

class UserPreferenceUpdate(BaseModel):
    daily_goal_minutes: int = Field(
        ge=5,
        le=600
    )

    preferred_language: str = Field(
        min_length=2,
        max_length=50
    )


class UserPreferenceResponse(BaseModel):
    id: UUID
    daily_goal_minutes: int
    preferred_language: str

    model_config = ConfigDict(from_attributes=True)
