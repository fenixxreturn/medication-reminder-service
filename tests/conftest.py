"""Shared fixtures: an app with an isolated database and a frozen clock."""

from datetime import datetime
from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_now
from app.config import Settings
from app.main import create_app


class FrozenClock:
    """Mutable stand-in for the ``get_now`` dependency."""

    def __init__(self, now: datetime) -> None:
        self.now = now


@pytest.fixture
def clock() -> FrozenClock:
    # A weekday mid-morning inside the intake window.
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
