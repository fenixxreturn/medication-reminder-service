"""SQLAlchemy ORM models."""

from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Schedule(Base):
    """A prescription: one medication taken N times a day, optionally time-boxed."""

    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    medication_name: Mapped[str]
    periodicity: Mapped[int]
    duration_days: Mapped[int | None]  # None = permanent treatment
    created_at: Mapped[datetime]
