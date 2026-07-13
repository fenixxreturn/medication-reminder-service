"""Pure scheduling logic.

This module has zero framework or database imports so the core rules of the
service (intake windows, even spreading, 15-minute rounding, treatment
expiry) can be unit-tested in isolation.
"""

from __future__ import annotations

import math
from datetime import datetime, time, timedelta
from fractions import Fraction
from typing import Sequence

SLOT_MINUTES = 15


def _to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _from_minutes(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def ceil_to_slot(t: time) -> time:
    """Round a time up to the next 15-minute slot: 17:07 -> 17:15, 08:00 -> 08:00."""
    minutes = math.ceil(_to_minutes(t) / SLOT_MINUTES) * SLOT_MINUTES
    return _from_minutes(minutes)


def max_intakes_per_day(window_start: time, window_end: time) -> int:
    """The maximum allowed periodicity: one intake per hour of the window.

    For the default 08:00-22:00 window this is 15 (08:00, 09:00, ..., 22:00).
    """
    return (_to_minutes(window_end) - _to_minutes(window_start)) // 60 + 1


def compute_intake_times(
    periodicity: int, window_start: time, window_end: time
) -> list[time]:
    """Spread ``periodicity`` daily intakes evenly across the intake window.

    Convention:
    - ``periodicity == 1`` -> a single intake at the window start.
    - ``periodicity == N >= 2`` -> the window is divided into ``N - 1`` equal
      gaps, so the first intake lands on the window start and the last on the
      window end (2 -> 08:00, 22:00; 3 -> 08:00, 15:00, 22:00).
    - Each time is then rounded UP to a 15-minute slot and duplicates are
      dropped, so the result may contain fewer than ``periodicity`` entries.

    Raises ``ValueError`` for a periodicity below 1 or above hourly, or for a
    malformed window.
    """
    start, end = _to_minutes(window_start), _to_minutes(window_end)
    if start % SLOT_MINUTES or end % SLOT_MINUTES:
        raise ValueError("intake window bounds must be aligned to 15 minutes")
    if start >= end:
        raise ValueError("intake window start must precede its end")
    if periodicity < 1:
        raise ValueError("periodicity must be at least 1 intake per day")
    limit = max_intakes_per_day(window_start, window_end)
    if periodicity > limit:
        raise ValueError(
            f"periodicity must not exceed {limit} intakes per day (hourly)"
        )

    if periodicity == 1:
        return [window_start]

    # Fraction keeps the gap arithmetic exact, so rounding is deterministic.
    gap = Fraction(end - start, periodicity - 1)
    slots = {
        math.ceil((start + i * gap) / SLOT_MINUTES) * SLOT_MINUTES
        for i in range(periodicity)
    }
    return [_from_minutes(m) for m in sorted(slots)]


def is_active(created_at: datetime, duration_days: int | None, now: datetime) -> bool:
    """Whether a treatment is still running at ``now``.

    Permanent treatments (``duration_days is None``) never expire; fixed ones
    last ``duration_days`` from their creation moment, end inclusive.
    """
    if duration_days is None:
        return True
    return now <= created_at + timedelta(days=duration_days)


def intakes_due(
    intake_times: Sequence[time], now: datetime, horizon_minutes: int
) -> list[time]:
    """Today's intake times falling within ``[now, now + horizon_minutes]``."""
    horizon = now + timedelta(minutes=horizon_minutes)
    # ponytail: horizons crossing midnight ignore the next day's intakes;
    # irrelevant while the window ends at 22:00 and the horizon is short.
    return [
        t
        for t in intake_times
        if now <= datetime.combine(now.date(), t) <= horizon
    ]
