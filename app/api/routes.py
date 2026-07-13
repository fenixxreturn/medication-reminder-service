"""HTTP-эндпоинты."""

from datetime import datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_now, get_repository, get_settings
from app.api.schemas import (
    NextTaking,
    ScheduleCreate,
    ScheduleCreated,
    ScheduleDetails,
    ScheduleIds,
)
from app.config import Settings
from app.db.repository import ScheduleRepository
from app.domain.schedule import compute_intake_times, intakes_due, is_active
from app.errors import ValidationError
from app.i18n import t

router = APIRouter()


def _intake_times(periodicity: int, settings: Settings) -> list[time]:
    return compute_intake_times(
        periodicity, settings.intake_window_start, settings.intake_window_end
    )


@router.post(
    "/schedule",
    response_model=ScheduleCreated,
    status_code=status.HTTP_201_CREATED,
    summary=t("sum_create"),
)
def create_schedule(
    payload: ScheduleCreate,
    repo: ScheduleRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
    now: datetime = Depends(get_now),
) -> ScheduleCreated:
    try:
        _intake_times(payload.periodicity, settings)
    except ValidationError as exc:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail=t(exc.code, **exc.params)
        ) from exc

    schedule = repo.add(
        user_id=payload.user_id,
        medication_name=payload.medication_name,
        periodicity=payload.periodicity,
        duration_days=payload.duration_days,
        created_at=now,
    )
    return ScheduleCreated(schedule_id=schedule.id)


@router.get(
    "/schedules",
    response_model=ScheduleIds,
    summary=t("sum_list"),
)
def list_schedules(
    user_id: int = Query(ge=1),
    repo: ScheduleRepository = Depends(get_repository),
) -> ScheduleIds:
    ids = [s.id for s in repo.list_for_user(user_id)]
    return ScheduleIds(user_id=user_id, schedule_ids=ids)


@router.get(
    "/schedule",
    response_model=ScheduleDetails,
    summary=t("sum_get"),
)
def get_schedule(
    user_id: int = Query(ge=1),
    schedule_id: int = Query(ge=1),
    repo: ScheduleRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> ScheduleDetails:
    schedule = repo.get(schedule_id)
    if schedule is None or schedule.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=t("schedule_not_found"))

    times = _intake_times(schedule.periodicity, settings)
    return ScheduleDetails(
        schedule_id=schedule.id,
        user_id=schedule.user_id,
        medication_name=schedule.medication_name,
        periodicity=schedule.periodicity,
        duration_days=schedule.duration_days,
        created_at=schedule.created_at,
        intake_times=[t.strftime("%H:%M") for t in times],
    )


@router.get(
    "/next_takings",
    response_model=list[NextTaking],
    summary=t("sum_next"),
)
def next_takings(
    user_id: int = Query(ge=1),
    repo: ScheduleRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
    now: datetime = Depends(get_now),
) -> list[NextTaking]:
    takings: list[NextTaking] = []
    for schedule in repo.list_for_user(user_id):
        if not is_active(schedule.created_at, schedule.duration_days, now):
            continue
        times = _intake_times(schedule.periodicity, settings)
        for t in intakes_due(times, now, settings.next_takings_window_minutes):
            takings.append(
                NextTaking(
                    schedule_id=schedule.id,
                    medication_name=schedule.medication_name,
                    time=t.strftime("%H:%M"),
                )
            )
    takings.sort(key=lambda taking: (taking.time, taking.schedule_id))
    return takings
