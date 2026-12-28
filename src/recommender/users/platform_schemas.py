
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


SupportedPlatform = Literal[
    "leetcode",
    "codeforces",
    "codechef",
    "hackerrank",
]


class PlatformAccountCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    platform: SupportedPlatform

    platform_username: str = Field(
        min_length=1,
        max_length=100,
    )

    profile_url: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("platform", mode="before")
    @classmethod
    def normalize_platform(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("platform_username")
    @classmethod
    def normalize_username(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Platform username cannot be empty.")

        return value

    @field_validator("profile_url")
    @classmethod
    def validate_profile_url(cls, value):
        if value is None:
            return None

        value = value.strip()

        if not value:
            return None

        parsed = urlsplit(value)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
        ):
            raise ValueError(
                "Profile URL must be a valid HTTP or HTTPS URL."
            )

        return value


class PlatformAccountUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    platform_username: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    profile_url: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("platform_username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        if value is None:
            raise ValueError(
                "Platform username cannot be null."
            )

        value = value.strip()

        if not value:
            raise ValueError(
                "Platform username cannot be empty."
            )

        return value

    @field_validator("profile_url")
    @classmethod
    def validate_profile_url(cls, value):
        if value is None:
            return None

        value = value.strip()

        if not value:
            return None

        parsed = urlsplit(value)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
        ):
            raise ValueError(
                "Profile URL must be a valid HTTP or HTTPS URL."
            )

        return value


class PlatformAccountResponse(BaseModel):
    id: UUID
    platform: str
    platform_username: str
    external_user_id: str | None
    profile_url: str | None
    is_verified: bool
    is_active: bool
    last_synced_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
