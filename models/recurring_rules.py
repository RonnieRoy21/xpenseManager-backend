from pydantic import BaseModel
from datetime import datetime, timezone, date
from typing import Literal
import uuid


class RecurringRulesModel(BaseModel):
    id: int | None
    user_id: uuid.UUID
    category_id: int
    type: Literal["expenses", "income"]
    amount: int
    note: str = ""
    frequency: str  # either "daily" | "weekly " | "monthly"
    start_date: date
    end_date: date | None  # has to be ge start date
    next_run_date: date  # calculate from frequency
    active: bool = True
    created_at: datetime = datetime.now(timezone.utc)
    updated_at: datetime = datetime.now(timezone.utc)
