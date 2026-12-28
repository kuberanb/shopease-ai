

from datetime import UTC, datetime, time, timedelta, timezone
from typing import Literal

# India has no daylight saving time. ZoneInfo would need the tzdata package on Windows.
STORE_TIME = timezone(timedelta(hours=5, minutes=30))

Period = Literal[
    "today",
    "this_week",
    "this_month",
    "last_month",
    "this_year",
    "all_time",
]


def to_store_time(value: str | datetime) -> datetime:
    """Convert a datetime into Indian Standard Time."""

    if isinstance(value, str):
        value = datetime.fromisoformat(value)

    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return value.astimezone(STORE_TIME)


def period_range(
    period: Period,
    now: datetime,
) -> tuple[datetime, datetime]:
    """Return the start and exclusive end of a spending period."""

    now = now.astimezone(STORE_TIME)

    today = now.date()

    if period == "today":
        start_date = today
        end_date = today + timedelta(days=1)

    elif period == "this_week":
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=7)

    elif period == "this_month":
        start_date = today.replace(day=1)

        if today.month == 12:
            end_date = today.replace(
                year=today.year + 1,
                month=1,
                day=1,
            )
        else:
            end_date = today.replace(
                month=today.month + 1,
                day=1,
            )

    elif period == "last_month":
        end_date = today.replace(day=1)

        if today.month == 1:
            start_date = end_date.replace(
                year=today.year - 1,
                month=12,
            )
        else:
            start_date = end_date.replace(
                month=today.month - 1,
            )

    elif period == "this_year":
        start_date = today.replace(month=1, day=1)
        end_date = today.replace(
            year=today.year + 1,
            month=1,
            day=1,
        )

    elif period == "all_time":
        start_date = datetime(1970, 1, 1).date()
        end_date = today + timedelta(days=1)

    else:
        raise ValueError(f"Unsupported period: {period}")

    start = datetime.combine(
        start_date,
        time.min,
        tzinfo=STORE_TIME,
    )

    end = datetime.combine(
        end_date,
        time.min,
        tzinfo=STORE_TIME,
    )

    return start, end
