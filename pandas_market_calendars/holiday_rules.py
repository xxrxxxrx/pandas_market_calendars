"""
Direct evaluation of the holiday rules of pandas.

A holiday calendar covers the years from 1970 to 2200. pandas evaluates each of its rules by stepping from year to year
with a DateOffset, and adds the offset of the rule to every date in python, which takes 3 to 5 ms per rule. The functions
here calculate the same days with numpy for the kinds of rules that calendars consist of, in about 0.1 ms, or 0.2 ms with
an observance function. They leave every other rule to pandas.
"""

from contextlib import suppress
from datetime import datetime
from functools import lru_cache, partial
from typing import Any

import numpy as np
import pandas as pd
from dateutil.easter import easter
from dateutil.relativedelta import MO
from pandas.tseries.holiday import Holiday
from pandas.tseries.offsets import DateOffset, Day, Easter


DAY = "datetime64[D]"
# Resolution that pandas gives to dates, nanoseconds before 3.0 and microseconds from then on
UNIT = pd.DatetimeIndex([datetime(2000, 1, 1)]).unit
# Years for which Easter is known, the Gregorian calendar starts in 1583
EASTER_YEARS = range(1583, 2400)
# Packages with observance functions that are known to work with a datetime
RULE_PACKAGES = ("pandas", "exchange_calendars", "pandas_market_calendars")


@lru_cache
def _easter_sundays() -> np.ndarray:
    return np.array([easter(year) for year in EASTER_YEARS], dtype=DAY)


def to_days(dates: Any) -> np.ndarray:
    """
    Convert dates to days, the same as pandas does for the holidays of a CustomBusinessDay.

    :param dates: timestamps, datetimes, dates, numpy datetimes or ISO strings. With a time zone, the local date counts
    :return: datetime64[D] array
    """
    days = [date.date() if isinstance(date, datetime) else np.datetime64(date).astype(DAY) for date in dates]
    return np.array(days, dtype=DAY)


def _day_of_week(days: np.ndarray) -> np.ndarray:
    return (days.astype(int) + 3) % 7  # Monday is 0, and 1970-01-01 was a Thursday


def _add_offset(days: np.ndarray, offset: Any) -> np.ndarray | None:
    """
    Add the offset of a holiday rule to each day.

    :param days: datetime64[D] array
    :param offset: pandas offset
    :return: datetime64[D] array, or None for an offset that is not known here
    """
    if type(offset) is Day and offset == Day(offset.n):
        return days + np.timedelta64(offset.n, "D")

    if type(offset) is Easter and offset == Easter():
        # The next Easter Sunday, which is in the following year for a day on or after this year's
        year = days.astype("datetime64[Y]").astype(int) + 1970 - EASTER_YEARS.start
        if len(year) and (year.min() < 0 or year.max() + 1 >= len(EASTER_YEARS)):
            return None
        this_year, next_year = _easter_sundays()[year], _easter_sundays()[year + 1]
        return np.where(days < this_year, this_year, next_year)

    weekday = offset.kwds.get("weekday") if type(offset) is DateOffset else None
    if isinstance(weekday, type(MO)) and offset == DateOffset(weekday=weekday):
        # weekday=MO(2) is the second Monday on or after the day, MO(-1) the last one on or before it
        nth = weekday.n or 1
        if nth > 0:
            shift = (weekday.weekday - _day_of_week(days)) % 7 + 7 * (nth - 1)
        else:
            shift = 7 * (nth + 1) - (_day_of_week(days) - weekday.weekday) % 7
        return days + shift.astype("timedelta64[D]")

    return None


def _observe(days: np.ndarray, observance: Any) -> pd.DatetimeIndex:
    """
    Get the days on which a holiday is observed.

    pandas documents an observance as a function of a datetime, and calls it with a Timestamp, on which the same function
    takes several times as long. Functions from elsewhere may depend on getting a Timestamp, so those still get one.

    :param days: datetime64[D] array
    :param observance: observance function of a holiday rule
    :return: observed days, without the ones that the function leaves out
    """
    function = observance.func if isinstance(observance, partial) else observance
    if str(function.__module__).partition(".")[0] in RULE_PACKAGES:
        with suppress(AttributeError, TypeError):  # it uses something that only a Timestamp has
            return pd.DatetimeIndex([observance(day) for day in days.astype("datetime64[us]").tolist()]).dropna()
    return pd.DatetimeIndex([observance(day) for day in pd.DatetimeIndex(days).as_unit(UNIT)]).dropna()


def _known_rule_days(rule: Holiday, start: pd.Timestamp, end: pd.Timestamp) -> np.ndarray | None:
    """
    Calculate the days of a rule from start to end.

    :param rule: holiday rule
    :param start: first possible day, without time zone
    :param end: last possible day, without time zone
    :return: datetime64[D] array, or None for a rule that is not known here
    """
    is_leap_day = (rule.month, rule.day) == (2, 29)
    bounds = [bound for bound in (rule.start_date, rule.end_date) if bound is not None]
    if (
        type(rule) is not Holiday
        or rule.year is not None
        or is_leap_day
        or getattr(rule, "exclude_dates", None) is not None
        or any(bound.tz is not None for bound in bounds)
    ):
        return None

    # Like pandas, take one more year on each side, for days that the rule moves into another year
    first, last = rule.start_date or start, rule.end_date or end
    years = np.arange(first.year - 1, last.year + 2) - 1970
    days = (years.astype("datetime64[Y]").astype("datetime64[M]") + np.timedelta64(rule.month - 1, "M")).astype(DAY)
    days = days + np.timedelta64(rule.day - 1, "D")

    if rule.observance is not None:
        observed = _observe(days, rule.observance)
        # Without a single day, pandas gives an index of another dtype
        if observed.empty or observed.tz is not None or not observed.is_normalized:
            return None
        days = observed.to_numpy(DAY)
    elif rule.offset is not None:
        for offset in rule.offset if isinstance(rule.offset, list) else [rule.offset]:
            days = _add_offset(days, offset)
            if days is None:
                return None

    if rule.days_of_week is not None:
        days = days[np.isin(_day_of_week(days), rule.days_of_week)]
    for bound in (start, rule.start_date):
        days = days if bound is None else days[days >= bound.to_datetime64()]
    for bound in (end, rule.end_date):
        days = days if bound is None else days[days <= bound.to_datetime64()]
    return days


def evaluate(rules: list[Holiday], start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex | None:
    """
    Get the holidays of all rules from start to end, the same as ``AbstractHolidayCalendar.holidays`` gives.

    :param rules: holiday rules, at least one
    :param start: first possible day, without time zone
    :param end: last possible day, without time zone
    :return: DatetimeIndex in ascending order, a day is repeated when it is a holiday by several rules. None when a rule
        gives more than days, such as times or a time zone
    """
    days = []
    for rule in rules:
        rule_days = _known_rule_days(rule, start, end)
        if rule_days is None:
            dates = rule.dates(start, end)
            if not isinstance(dates, pd.DatetimeIndex) or dates.tz is not None or not dates.is_normalized:
                return None
            rule_days = dates.to_numpy(DAY)
        days.append(rule_days)
    return pd.DatetimeIndex(np.sort(np.concatenate(days))).as_unit(UNIT)
