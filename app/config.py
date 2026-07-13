"""Конфигурация сервиса, читается из переменных окружения (или файла .env)."""

from datetime import time

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.i18n import t


class Settings(BaseSettings):
    """Все настройки сервиса.

    Имена переменных окружения совпадают с именами полей в верхнем регистре:
    ``DATABASE_URL``, ``INTAKE_WINDOW_START``, ``INTAKE_WINDOW_END``,
    ``NEXT_TAKINGS_WINDOW_MINUTES``.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./medication_reminder.db"
    intake_window_start: time = time(8, 0)
    intake_window_end: time = time(22, 0)
    next_takings_window_minutes: int = Field(default=60, ge=1)

    @model_validator(mode="after")
    def _validate_window(self) -> "Settings":
        if self.intake_window_start >= self.intake_window_end:
            raise ValueError(t("window_order"))
        return self
