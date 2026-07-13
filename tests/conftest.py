"""Общие фикстуры: приложение с изолированной БД и замороженные часы."""

from datetime import datetime
from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_now
from app.config import Settings
from app.main import create_app


class FrozenClock:
    """Изменяемая замена зависимости ``get_now``."""

    def __init__(self, now: datetime) -> None:
        self.now = now


@pytest.fixture
def clock() -> FrozenClock:
    # Будний день, позднее утро, внутри окна приёма.
    return FrozenClock(datetime(2026, 1, 10, 11, 10))


@pytest.fixture
def client(tmp_path: Path, clock: FrozenClock) -> Iterator[TestClient]:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'schedules.db'}",
        next_takings_window_minutes=60,
    )
    app = create_app(settings)
    app.dependency_overrides[get_now] = lambda: clock.now
    with TestClient(app) as test_client:
        yield test_client
