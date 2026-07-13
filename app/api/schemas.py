"""Request/response models for the HTTP API."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ScheduleCreate(BaseModel):
    """Payload for creating a schedule."""

    medication_name: str = Field(min_length=1, max_length=200)
    periodicity: int = Field(ge=1, description="Number of intakes per day")
    duration_days: int | None = Field(
        default=None,
        ge=0,
        description="Treatment length in days; 0 or null means permanent",
    )
    user_id: int = Field(ge=1, description="Medical policy number")

    @field_validator("medication_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("medication_name must not be blank")
        return value

    @field_validator("duration_days")
    @classmethod
    def _zero_means_permanent(cls, value: int | None) -> int | None:
        return None if value == 0 else value


class ScheduleCreated(BaseModel):
    schedule_id: int


class ScheduleIds(BaseModel):
    user_id: int
    schedule_ids: list[int]


class ScheduleDetails(BaseModel):
    schedule_id: int
    user_id: int
    medication_name: str
    periodicity: int
    duration_days: int | None
    created_at: datetime
    intake_times: list[str] = Field(description='Daily intake times, "HH:MM"')


class NextTaking(BaseModel):
    schedule_id: int
    medication_name: str
    time: str = Field(description='Intake time, "HH:MM"')
