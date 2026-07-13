"""ORM-модели SQLAlchemy."""

from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Декларативная база для всех ORM-моделей."""


class Schedule(Base):
    """Назначение: одно лекарство, принимаемое N раз в день, опционально с ограниченным сроком."""

    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    medication_name: Mapped[str]
    periodicity: Mapped[int]
    duration_days: Mapped[int | None]  # None = постоянный курс
    created_at: Mapped[datetime]
