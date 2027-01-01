"""Working days and delivery dates."""

from datetime import date, timedelta

HOLIDAYS = {date(2027, 1, 1), date(2027, 4, 2), date(2027, 12, 25)}


def is_working_day(day: date) -> bool:
    return day.weekday() < 5 and day not in HOLIDAYS


def add_working_days(start: date, days: int) -> date:
    """The day that is `days` working days after `start`."""
    day = start
    while days > 0:
        day += timedelta(days=1)
        if is_working_day(day):
            days -= 1
    return day


def days_late(promised: date, arrived: date) -> int:
    """How many days a parcel was late. Early or on time counts as 0."""
    return max(0, (arrived - promised).days)
