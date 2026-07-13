"""FastAPI dependencies wiring config, persistence and the clock into routes."""

from datetime import datetime
from typing import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.repository import ScheduleRepository


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_repository(session: Session = Depends(get_session)) -> ScheduleRepository:
    return ScheduleRepository(session)


def get_now() -> datetime:
    """Injectable clock: override this dependency in tests to freeze time."""
    return datetime.now()
