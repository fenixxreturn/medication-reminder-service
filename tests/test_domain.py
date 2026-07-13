"""Юнит-тесты чистой логики расписания (без приложения, без БД)."""

from datetime import datetime, time

import pytest

from app.domain.schedule import (
    ceil_to_slot,
    compute_intake_times,
    intakes_due,
    is_active,
    max_intakes_per_day,
)

WINDOW_START = time(8, 0)
WINDOW_END = time(22, 0)


class TestCeilToSlot:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (time(17, 7), time(17, 15)),  # пример из ТЗ: округление ВВЕРХ
            (time(8, 0), time(8, 0)),  # точный слот не меняется
            (time(17, 15), time(17, 15)),
            (time(9, 1), time(9, 15)),
            (time(21, 46), time(22, 0)),
        ],
    )
    def test_rounds_up_to_quarter_hour(self, raw: time, expected: time) -> None:
        assert ceil_to_slot(raw) == expected


class TestComputeIntakeTimes:
    def test_single_intake_at_window_start(self) -> None:
        assert compute_intake_times(1, WINDOW_START, WINDOW_END) == [time(8, 0)]

    def test_two_intakes_hit_both_window_endpoints(self) -> None:
        assert compute_intake_times(2, WINDOW_START, WINDOW_END) == [
            time(8, 0),
            time(22, 0),
        ]

    def test_three_intakes_evenly_spread(self) -> None:
        assert compute_intake_times(3, WINDOW_START, WINDOW_END) == [
            time(8, 0),
            time(15, 0),
            time(22, 0),
        ]

    def test_four_intakes_rounded_up_to_slots(self) -> None:
        # Сырые времена 08:00, 12:40, 17:20, 22:00 -> округление вверх до 15-мин слотов.
        assert compute_intake_times(4, WINDOW_START, WINDOW_END) == [
            time(8, 0),
            time(12, 45),
            time(17, 30),
            time(22, 0),
        ]

    def test_hourly_is_fifteen_slots(self) -> None:
        assert max_intakes_per_day(WINDOW_START, WINDOW_END) == 15
        assert compute_intake_times(15, WINDOW_START, WINDOW_END) == [
            time(hour, 0) for hour in range(8, 23)
        ]

    @pytest.mark.parametrize("periodicity", range(1, 16))
    def test_all_times_inside_window_and_slot_aligned(self, periodicity: int) -> None:
        times = compute_intake_times(periodicity, WINDOW_START, WINDOW_END)
        assert times == sorted(set(times))
        for t in times:
            assert WINDOW_START <= t <= WINDOW_END
            assert t.minute % 15 == 0

    @pytest.mark.parametrize("periodicity", [0, -1, 16, 100])
    def test_out_of_range_periodicity_rejected(self, periodicity: int) -> None:
        with pytest.raises(ValueError):
            compute_intake_times(periodicity, WINDOW_START, WINDOW_END)

    def test_inverted_window_rejected(self) -> None:
        with pytest.raises(ValueError):
            compute_intake_times(2, WINDOW_END, WINDOW_START)


class TestIsActive:
    CREATED = datetime(2026, 1, 1, 9, 0)

    def test_permanent_treatment_never_expires(self) -> None:
        far_future = datetime(2036, 1, 1, 9, 0)
        assert is_active(self.CREATED, None, far_future)

    def test_fixed_treatment_active_within_duration(self) -> None:
        assert is_active(self.CREATED, 14, datetime(2026, 1, 10, 12, 0))

    def test_fixed_treatment_active_on_last_moment(self) -> None:
        assert is_active(self.CREATED, 14, datetime(2026, 1, 15, 9, 0))

    def test_fixed_treatment_expired_after_duration(self) -> None:
        assert not is_active(self.CREATED, 14, datetime(2026, 1, 15, 9, 1))


class TestIntakesDue:
    TIMES = [time(8, 0), time(11, 0), time(12, 0), time(22, 0)]

    def test_only_times_within_horizon_returned(self) -> None:
        now = datetime(2026, 1, 1, 11, 10)
        assert intakes_due(self.TIMES, now, 60) == [time(12, 0)]

    def test_boundaries_are_inclusive(self) -> None:
        now = datetime(2026, 1, 1, 11, 0)
        assert intakes_due(self.TIMES, now, 60) == [time(11, 0), time(12, 0)]

    def test_past_times_excluded(self) -> None:
        now = datetime(2026, 1, 1, 22, 30)
        assert intakes_due(self.TIMES, now, 60) == []
