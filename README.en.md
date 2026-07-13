# Medication Reminder Service

*[Русский](README.md) | English*

A small HTTP backend for a pill-intake reminder app. A doctor prescribes a
medication with a daily intake frequency and an optional treatment length;
the service computes the daily intake times and tells the mobile client what
to take soon.

Stack: **FastAPI + Pydantic + SQLAlchemy (SQLite) + Uvicorn**.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

Run the tests:

```bash
pytest
```

## Language (Russian / English)

User-facing text (error messages and `/docs`) is bilingual. The language is
chosen by the `LANGUAGE` environment variable and fixed for the whole process
(one language per deployment — set it before start):

```bash
uvicorn app.main:app                    # Russian (default)
LANGUAGE=en uvicorn app.main:app        # English
```

Strings live in `app/i18n.py`. Code comments are in Russian.

## Configuration

All settings come from environment variables (or a `.env` file):

| Variable | Default | Meaning |
|---|---|---|
| `LANGUAGE` | `ru` | Language of error text and `/docs`: `ru` or `en` |
| `DATABASE_URL` | `sqlite:///./medication_reminder.db` | SQLAlchemy database URL |
| `INTAKE_WINDOW_START` | `08:00` | First moment of the day an intake may happen |
| `INTAKE_WINDOW_END` | `22:00` | Last moment of the day an intake may happen |
| `NEXT_TAKINGS_WINDOW_MINUTES` | `60` | Horizon for `GET /next_takings` |

## API

| Method & path | Purpose |
|---|---|
| `POST /schedule` | Create a schedule, returns its id |
| `GET /schedules?user_id=` | Ids of all the user's schedules |
| `GET /schedule?user_id=&schedule_id=` | One schedule plus its computed daily intake times |
| `GET /next_takings?user_id=` | Intakes due within the next `NEXT_TAKINGS_WINDOW_MINUTES` |

### Example requests

```bash
# Create: aspirin, 3 times a day, for 14 days, for policy number 1001
curl -s -X POST http://127.0.0.1:8000/schedule \
  -H 'Content-Type: application/json' \
  -d '{"medication_name": "Aspirin", "periodicity": 3, "duration_days": 14, "user_id": 1001}'
# -> {"schedule_id": 1}

curl -s 'http://127.0.0.1:8000/schedules?user_id=1001'
# -> {"user_id": 1001, "schedule_ids": [1]}

curl -s 'http://127.0.0.1:8000/schedule?user_id=1001&schedule_id=1'
# -> {..., "intake_times": ["08:00", "15:00", "22:00"]}

curl -s 'http://127.0.0.1:8000/next_takings?user_id=1001'
# -> [{"schedule_id": 1, "medication_name": "Aspirin", "time": "12:00"}]  (at 11:10)
```

## Design decisions

The problem statement leaves a few things open; here is what this service
does and why.

### Periodicity = number of intakes per day

"Periodicity" is modelled as an **integer number of intakes per day**
(`1 <= periodicity <= 15`), not as an interval between doses. It maps
directly onto how prescriptions are phrased ("three times a day") and avoids
interval-vs-window remainder ambiguity.

### Spreading intakes across the day

Intakes happen only inside the daytime window `[08:00, 22:00]` (inclusive,
configurable). The spreading convention:

- `periodicity == 1` — a single intake at the window start: `[08:00]`.
- `periodicity == N >= 2` — the window is divided into `N - 1` equal gaps,
  so the first intake lands on the window start and the last on the window
  end:
  - `2 -> 08:00, 22:00`
  - `3 -> 08:00, 15:00, 22:00`
  - `15 -> 08:00, 09:00, ..., 22:00` (exactly hourly — the allowed maximum)

Anything more frequent than hourly (`periodicity > 15` for the default
window) is rejected with **400**: the schedule physically cannot fit.

### Rounding: minutes ceil to a multiple of 15

Every computed time has its minutes rounded **up** to the next quarter-hour
(`17:07 -> 17:15`; `17:15` stays `17:15`), per the spec's example. After
rounding, duplicate times are dropped — so a schedule may legitimately
contain fewer entries than its periodicity. The window bounds themselves must
be 15-minute-aligned, which guarantees rounding never pushes an intake past
the window end.

### Treatment duration and "active"

`duration_days` is the treatment length in days; `0` or `null` means a
permanent prescription. A schedule is **active** at moment `t` when it is
permanent or `t <= created_at + duration_days` (end-inclusive). Only active
schedules contribute to `/next_takings`.

### `/next_takings` semantics

Returns intakes with time in `[now, now + NEXT_TAKINGS_WINDOW_MINUTES]`,
both boundaries inclusive, sorted by time. Only today's intakes are
considered: with the window ending at 22:00 and a short horizon, a horizon
crossing midnight has nothing to find anyway.

### Testability of time

Nothing deep in the logic calls `datetime.now()`. The current time enters
through a single FastAPI dependency (`get_now`), which tests override with a
frozen clock; the domain functions receive `now` as an argument.

### No authentication

Per the requirements, there is no auth layer: `user_id` (the medical policy
number) acts as the access key.

## Project layout

```
app/
  api/          HTTP layer: routes, request/response schemas, DI wiring
  domain/       Pure scheduling logic — no framework or DB imports
  db/           SQLAlchemy models and the repository (persistence gateway)
  config.py     Settings from environment variables
  errors.py     Domain validation error (carries a message code)
  i18n.py       Bilingual strings (ru/en), selected by LANGUAGE
  main.py       Application factory + ASGI entry point
tests/
  test_domain.py  Unit tests for the pure logic
  test_api.py     Full-stack API tests with a frozen clock
```

The layering is strict: the API layer never touches SQLAlchemy directly
(only the repository), and `app/domain/` imports nothing but the standard
library (and `app/errors.py`), so the core rules are unit-testable in
isolation.
