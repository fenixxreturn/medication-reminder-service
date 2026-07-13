"""Двуязычные строки, видимые пользователю (тексты ошибок и /docs).

Язык выбирается переменной окружения ``LANGUAGE`` (``ru`` по умолчанию,
``en`` для английского) и фиксируется на весь процесс.

ponytail: язык на весь процесс, не на запрос. Одно развёртывание = один язык.
Если понадобится язык на каждый запрос (мобильные клиенты с разной локалью),
заменить модульный ``LANG`` на чтение заголовка ``Accept-Language`` в
зависимости FastAPI и прокинуть его в ``t``.
"""

import os

LANG = os.getenv("LANGUAGE", "ru").strip().lower()
if LANG not in ("ru", "en"):
    LANG = "ru"

MESSAGES: dict[str, dict[str, str]] = {
    # Ошибки домена (превращаются в 400 detail)
    "window_align": {
        "ru": "границы окна приёма должны быть кратны 15 минутам",
        "en": "intake window bounds must be aligned to 15 minutes",
    },
    "window_order": {
        "ru": "начало окна приёма должно быть раньше конца",
        "en": "intake window start must precede its end",
    },
    "periodicity_min": {
        "ru": "периодичность должна быть не меньше 1 приёма в день",
        "en": "periodicity must be at least 1 intake per day",
    },
    "periodicity_max": {
        "ru": "периодичность не должна превышать {limit} приёмов в день (почасово)",
        "en": "periodicity must not exceed {limit} intakes per day (hourly)",
    },
    "medication_blank": {
        "ru": "medication_name не должен быть пустым",
        "en": "medication_name must not be blank",
    },
    "schedule_not_found": {
        "ru": "расписание не найдено",
        "en": "schedule not found",
    },
    # Тексты /docs: заголовок и описание приложения
    "app_title": {
        "ru": "Сервис напоминаний о приёме лекарств",
        "en": "Medication Reminder Service",
    },
    "app_description": {
        "ru": (
            "Хранит расписания приёма лекарств и рассчитывает времена приёма "
            "на день для мобильного приложения-напоминания."
        ),
        "en": (
            "Stores medication schedules and computes daily intake times "
            "for a mobile reminder app."
        ),
    },
    # Тексты /docs: краткие описания эндпоинтов
    "sum_create": {
        "ru": "Создать расписание приёма на день",
        "en": "Create a daily intake schedule",
    },
    "sum_list": {
        "ru": "Список id расписаний пользователя",
        "en": "List a user's schedule ids",
    },
    "sum_get": {
        "ru": "Получить расписание с рассчитанными временами приёма на день",
        "en": "Get one schedule with its computed daily intake times",
    },
    "sum_next": {
        "ru": "Приёмы в пределах ближайшего окна из конфигурации",
        "en": "Intakes due within the configured upcoming window",
    },
    # Тексты /docs: описания полей
    "desc_periodicity": {
        "ru": "Количество приёмов в день",
        "en": "Number of intakes per day",
    },
    "desc_duration": {
        "ru": "Длительность курса в днях; 0 или null означает постоянный",
        "en": "Treatment length in days; 0 or null means permanent",
    },
    "desc_userid": {
        "ru": "Номер медицинского полиса",
        "en": "Medical policy number",
    },
    "desc_intake_times": {
        "ru": 'Времена приёма за день, "ЧЧ:ММ"',
        "en": 'Daily intake times, "HH:MM"',
    },
    "desc_time": {
        "ru": 'Время приёма, "ЧЧ:ММ"',
        "en": 'Intake time, "HH:MM"',
    },
}


def t(key: str, **params: object) -> str:
    """Строка ``key`` на текущем языке ``LANG``, с подстановкой ``params``."""
    text = MESSAGES[key][LANG]
    return text.format(**params) if params else text
