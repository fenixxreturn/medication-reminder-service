"""Модели запросов и ответов HTTP-API."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.i18n import t


class ScheduleCreate(BaseModel):
    """Тело запроса на создание расписания."""

    medication_name: str = Field(min_length=1, max_length=200)
    periodicity: int = Field(ge=1, description=t("desc_periodicity"))
    duration_days: int | None = Field(
        default=None,
        ge=0,
        description=t("desc_duration"),
    )
    user_id: int = Field(ge=1, description=t("desc_userid"))

    @field_validator("medication_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError(t("medication_blank"))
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
    intake_times: list[str] = Field(description=t("desc_intake_times"))


class NextTaking(BaseModel):
    schedule_id: int
    medication_name: str
    time: str = Field(description=t("desc_time"))
