from datetime import datetime, timezone
from typing import Literal
import uuid

from pydantic import BaseModel, Field, field_validator


class DevicesModel(BaseModel):
    id: int | None = None
    user_id: uuid.UUID
    push_token: str
    platform: Literal["android", "ios"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DeviceRegistrationRequest(BaseModel):
    push_token: str = Field(min_length=1)
    platform: Literal["android", "ios"]

    @field_validator("push_token")
    @classmethod
    def validate_push_token(cls, push_token: str) -> str:
        token = push_token.strip()
        if not token:
            raise ValueError("Push token must not be empty.")
        return token
