"""Зависимости FastAPI: подключают конфиг, хранилище и часы к маршрутам."""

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
    """Инъектируемые часы: в тестах переопределяется, чтобы заморозить время."""
    return datetime.now()
