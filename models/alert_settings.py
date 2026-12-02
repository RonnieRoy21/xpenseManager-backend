from datetime import datetime, timezone
import uuid

from pydantic import BaseModel, Field, field_validator


class AlertSettingsModel(BaseModel):
    user_id: uuid.UUID
    bill_reminders_enabled: bool = True
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    budget_thresholds: list[int] = Field(default_factory=lambda: [80, 100])


class AlertSettingsUpdateModel(BaseModel):
    bill_reminders_enabled: bool
    budget_thresholds: list[int] = Field(min_length=1)

    @field_validator("budget_thresholds")
    @classmethod
    def validate_budget_thresholds(cls, thresholds: list[int]) -> list[int]:
        if any(threshold < 0 or threshold > 100 for threshold in thresholds):
            raise ValueError("Budget thresholds must be between 0 and 100.")
        if len(set(thresholds)) != len(thresholds):
            raise ValueError("Budget thresholds must not contain duplicates.")
        return thresholds
