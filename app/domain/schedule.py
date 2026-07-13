"""Чистая логика расписания.

Модуль не импортирует ни фреймворк, ни базу данных, поэтому основные правила
сервиса (окно приёма, равномерное распределение, округление до 15 минут,
окончание курса) можно проверять юнит-тестами изолированно.
"""

from __future__ import annotations

import math
from datetime import datetime, time, timedelta
from fractions import Fraction
from typing import Sequence

from app.errors import ValidationError

SLOT_MINUTES = 15


def _to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _from_minutes(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def ceil_to_slot(t: time) -> time:
    """Округлить время вверх до ближайшего 15-минутного слота: 17:07 -> 17:15, 08:00 -> 08:00."""
    minutes = math.ceil(_to_minutes(t) / SLOT_MINUTES) * SLOT_MINUTES
    return _from_minutes(minutes)


def max_intakes_per_day(window_start: time, window_end: time) -> int:
    """Максимально допустимая периодичность: один приём в час окна.

    Для окна по умолчанию 08:00-22:00 это 15 (08:00, 09:00, ..., 22:00).
    """
    return (_to_minutes(window_end) - _to_minutes(window_start)) // 60 + 1


def compute_intake_times(
    periodicity: int, window_start: time, window_end: time
) -> list[time]:
    """Равномерно распределить ``periodicity`` приёмов за день по окну приёма.

    Соглашение:
    - ``periodicity == 1`` -> один приём в начале окна.
    - ``periodicity == N >= 2`` -> окно делится на ``N - 1`` равных
      промежутков, поэтому первый приём попадает на начало окна, а последний
      на конец (2 -> 08:00, 22:00; 3 -> 08:00, 15:00, 22:00).
    - Каждое время затем округляется ВВЕРХ до 15-минутного слота, дубликаты
      отбрасываются, поэтому результат может содержать меньше ``periodicity``
      значений.

    Бросает ``ValidationError`` при периодичности меньше 1, больше почасовой
    или при некорректном окне.
    """
    start, end = _to_minutes(window_start), _to_minutes(window_end)
    if start % SLOT_MINUTES or end % SLOT_MINUTES:
        raise ValidationError("window_align")
    if start >= end:
        raise ValidationError("window_order")
    if periodicity < 1:
        raise ValidationError("periodicity_min")
    limit = max_intakes_per_day(window_start, window_end)
    if periodicity > limit:
        raise ValidationError("periodicity_max", limit=limit)

    if periodicity == 1:
        return [window_start]

    # Fraction держит арифметику промежутка точной, поэтому округление детерминировано.
    gap = Fraction(end - start, periodicity - 1)
    slots = {
        math.ceil((start + i * gap) / SLOT_MINUTES) * SLOT_MINUTES
        for i in range(periodicity)
    }
    return [_from_minutes(m) for m in sorted(slots)]


def is_active(created_at: datetime, duration_days: int | None, now: datetime) -> bool:
    """Идёт ли курс лечения в момент ``now``.

    Постоянные курсы (``duration_days is None``) не заканчиваются; курсы с
    фиксированным сроком длятся ``duration_days`` от момента создания,
    включая последний день.
    """
    if duration_days is None:
        return True
    return now <= created_at + timedelta(days=duration_days)


def intakes_due(
    intake_times: Sequence[time], now: datetime, horizon_minutes: int
) -> list[time]:
    """Сегодняшние времена приёма, попадающие в ``[now, now + horizon_minutes]``."""
    horizon = now + timedelta(minutes=horizon_minutes)
    # ponytail: горизонты через полночь игнорируют приёмы следующего дня;
    # неважно, пока окно кончается в 22:00, а горизонт короткий.
    return [
        t
        for t in intake_times
        if now <= datetime.combine(now.date(), t) <= horizon
    ]
