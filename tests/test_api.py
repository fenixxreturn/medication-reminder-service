"""Тесты API через весь стек (HTTP -> домен -> SQLite)."""

from datetime import timedelta

from fastapi.testclient import TestClient

from tests.conftest import FrozenClock


def create_schedule(client: TestClient, **overrides: object) -> int:
    payload: dict[str, object] = {
        "medication_name": "Aspirin",
        "periodicity": 3,
        "duration_days": 14,
        "user_id": 1001,
    }
    payload.update(overrides)
    response = client.post("/schedule", json=payload)
    assert response.status_code == 201, response.text
    return response.json()["schedule_id"]


class TestCreateAndGetSchedule:
    def test_round_trip_returns_stored_data_and_computed_times(
        self, client: TestClient
    ) -> None:
        schedule_id = create_schedule(client)

        response = client.get(
            "/schedule", params={"user_id": 1001, "schedule_id": schedule_id}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["schedule_id"] == schedule_id
        assert body["medication_name"] == "Aspirin"
        assert body["periodicity"] == 3
        assert body["duration_days"] == 14
        assert body["intake_times"] == ["08:00", "15:00", "22:00"]

    def test_zero_duration_is_stored_as_permanent(self, client: TestClient) -> None:
        schedule_id = create_schedule(client, duration_days=0)
        body = client.get(
            "/schedule", params={"user_id": 1001, "schedule_id": schedule_id}
        ).json()
        assert body["duration_days"] is None

    def test_unknown_schedule_is_404(self, client: TestClient) -> None:
        response = client.get(
            "/schedule", params={"user_id": 1001, "schedule_id": 999}
        )
        assert response.status_code == 404

    def test_other_users_schedule_is_404(self, client: TestClient) -> None:
        schedule_id = create_schedule(client, user_id=1001)
        response = client.get(
            "/schedule", params={"user_id": 2002, "schedule_id": schedule_id}
        )
        assert response.status_code == 404


class TestValidation:
    def test_zero_periodicity_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/schedule",
            json={"medication_name": "X", "periodicity": 0, "user_id": 1},
        )
        assert response.status_code == 400

    def test_more_than_hourly_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/schedule",
            json={"medication_name": "X", "periodicity": 16, "user_id": 1},
        )
        assert response.status_code == 400
        # Предел почасовой = 15; число присутствует в тексте на любом языке.
        assert "15" in response.json()["detail"]

    def test_blank_medication_name_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/schedule",
            json={"medication_name": "   ", "periodicity": 1, "user_id": 1},
        )
        assert response.status_code == 400

    def test_missing_fields_rejected(self, client: TestClient) -> None:
        response = client.post("/schedule", json={"medication_name": "X"})
        assert response.status_code == 400

    def test_negative_duration_rejected(self, client: TestClient) -> None:
        response = client.post(
            "/schedule",
            json={
                "medication_name": "X",
                "periodicity": 1,
                "duration_days": -1,
                "user_id": 1,
            },
        )
        assert response.status_code == 400


class TestListSchedules:
    def test_lists_only_that_users_ids(self, client: TestClient) -> None:
        first = create_schedule(client, user_id=1001)
        second = create_schedule(client, user_id=1001)
        create_schedule(client, user_id=2002)

        response = client.get("/schedules", params={"user_id": 1001})
        assert response.status_code == 200
        assert response.json() == {
            "user_id": 1001,
            "schedule_ids": [first, second],
        }

    def test_unknown_user_gets_empty_list(self, client: TestClient) -> None:
        response = client.get("/schedules", params={"user_id": 777})
        assert response.status_code == 200
        assert response.json()["schedule_ids"] == []


class TestNextTakings:
    def test_returns_only_intakes_within_window(
        self, client: TestClient, clock: FrozenClock
    ) -> None:
        # Почасовое расписание: приёмы в 08:00, 09:00, ..., 22:00.
        schedule_id = create_schedule(client, periodicity=15)

        # now = 11:10, окно = 60 мин -> подходит только приём 12:00.
        response = client.get("/next_takings", params={"user_id": 1001})
        assert response.status_code == 200
        assert response.json() == [
            {
                "schedule_id": schedule_id,
                "medication_name": "Aspirin",
                "time": "12:00",
            }
        ]

    def test_window_boundaries_are_inclusive(
        self, client: TestClient, clock: FrozenClock
    ) -> None:
        create_schedule(client, periodicity=15)
        clock.now = clock.now.replace(hour=11, minute=0)

        times = [t["time"] for t in client.get(
            "/next_takings", params={"user_id": 1001}
        ).json()]
        assert times == ["11:00", "12:00"]

    def test_expired_schedule_is_excluded(
        self, client: TestClient, clock: FrozenClock
    ) -> None:
        create_schedule(client, duration_days=1, periodicity=15)
        clock.now += timedelta(days=3)

        response = client.get("/next_takings", params={"user_id": 1001})
        assert response.json() == []

    def test_permanent_schedule_never_expires(
        self, client: TestClient, clock: FrozenClock
    ) -> None:
        create_schedule(client, duration_days=None, periodicity=15)
        clock.now += timedelta(days=365)

        response = client.get("/next_takings", params={"user_id": 1001})
        assert [t["time"] for t in response.json()] == ["12:00"]

    def test_results_sorted_across_schedules(
        self, client: TestClient, clock: FrozenClock
    ) -> None:
        create_schedule(client, medication_name="Hourly", periodicity=15)
        create_schedule(client, medication_name="TwiceDaily", periodicity=2)
        clock.now = clock.now.replace(hour=21, minute=30)

        takings = client.get("/next_takings", params={"user_id": 1001}).json()
        assert [(t["medication_name"], t["time"]) for t in takings] == [
            ("Hourly", "22:00"),
            ("TwiceDaily", "22:00"),
        ]
