"""Шлюз хранения: единственное место, где выполняется SQL по расписаниям."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Schedule


class ScheduleRepository:
    """CRUD-доступ к строкам ``Schedule``, чтобы SQLAlchemy не проникал в слой API."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(
        self,
        *,
        user_id: int,
        medication_name: str,
        periodicity: int,
        duration_days: int | None,
        created_at: datetime,
    ) -> Schedule:
        schedule = Schedule(
            user_id=user_id,
            medication_name=medication_name,
            periodicity=periodicity,
            duration_days=duration_days,
            created_at=created_at,
        )
        self._session.add(schedule)
        self._session.commit()
        self._session.refresh(schedule)
        return schedule

    def get(self, schedule_id: int) -> Schedule | None:
        return self._session.get(Schedule, schedule_id)

    def list_for_user(self, user_id: int) -> list[Schedule]:
        stmt = (
            select(Schedule)
            .where(Schedule.user_id == user_id)
            .order_by(Schedule.id)
        )
        return list(self._session.scalars(stmt))
