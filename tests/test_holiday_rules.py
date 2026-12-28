import warnings
from datetime import date, datetime

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_index_equal, assert_series_equal
from pandas.tseries.holiday import AbstractHolidayCalendar, Holiday, nearest_workday, next_monday
from pandas.tseries.offsets import BDay, CustomBusinessDay, DateOffset, Day, Easter, MonthEnd

from pandas_market_calendars import get_calendar, get_calendar_names, holiday_rules
from pandas_market_calendars.market_calendar import HolidayCalendar, MarketCalendar
from tests.test_market_calendar import FakeCalendar


# 1970 to 2200 are the bounds of a pandas holiday calendar. The others start or end in the middle of holidays
BOUNDS = [("1970-01-01", "2200-12-31"), ("1899-12-25", "1950-01-01"), ("2024-03-29", "2024-05-27"), ("2024-07-04",) * 2]


def assert_same_holidays(rules, bounds=BOUNDS):
    for start, end in bounds:
        expected = AbstractHolidayCalendar(rules=rules).holidays(start, end)
        actual = HolidayCalendar(rules=rules).holidays(start, end)
        assert_index_equal(actual, pd.Index(expected, dtype=expected.dtype), check_names=True)


def test_rules_of_all_calendars_match_pandas():
    start, end = pd.Timestamp("1970-01-01"), pd.Timestamp("2200-12-31")
    names = {MarketCalendar._regmeta_class_registry[name]: name for name in get_calendar_names()}
    rules = {}
    for name in names.values():
        if name.startswith(("_Tst", "Test")):
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # XKRX has discontinued market times
            calendar = get_calendar(name)
        special = [special for time in calendar.market_times for _, special in calendar.get_special_times(time)]
        for holidays in [calendar.regular_holidays, *special]:
            rules |= {id(rule): rule for rule in getattr(holidays, "rules", None) or []}

    known = 0
    for rule in rules.values():
        days = holiday_rules._known_rule_days(rule, start, end)
        if days is not None:
            known += 1
            expected = np.sort(rule.dates(start, end).to_numpy("datetime64[D]"))
            np.testing.assert_array_equal(np.sort(days), expected, err_msg=repr(rule))

    # nearly all of the rules that are not for a single day are evaluated here, not by pandas
    assert known > 0.9 * sum(rule.year is None for rule in rules.values())


def test_offsets_match_pandas():
    weekdays = [DateOffset(weekday=pd.tseries.holiday.MO(nth)) for nth in (-5, -2, -1, 1, 2, 4)]
    weekdays += [DateOffset(weekday=pd.tseries.holiday.SA(-1)), DateOffset(weekday=pd.tseries.holiday.TH(3))]
    easter = [Easter(), [Easter(), Day(-2)], [Easter(), Day(39)], [Day(1), Easter()]]
    combined = [Day(3), [DateOffset(weekday=pd.tseries.holiday.MO(1)), Day(1)]]

    for offset in weekdays + easter + combined:
        for month, day in [(1, 1), (3, 31), (5, 24), (12, 31)]:
            rule = Holiday("Holiday", month=month, day=day, offset=offset)
            assert (
                holiday_rules._known_rule_days(rule, pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31")) is not None
            )
            assert_same_holidays([rule])


def test_other_rules_are_left_to_pandas():
    others = [
        Holiday("Once", year=2024, month=7, day=4),
        Holiday("Leap day", month=2, day=29, start_date="2020-02-29", end_date="2020-12-31", observance=next_monday),
        *(Holiday("Offset", month=5, day=1, offset=offset) for offset in (BDay(2), MonthEnd(), DateOffset(days=1))),
        *(Holiday("Offset", month=5, day=1, offset=offset) for offset in (Easter(2), DateOffset(2, months=1))),
        type("OwnHoliday", (Holiday,), {})("Own class", month=5, day=1),
    ]
    start, end = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-12-31")

    for rule in others[2:]:
        assert holiday_rules._known_rule_days(rule, start, end) is None
        assert_same_holidays([rule])
    # with a rule that is evaluated here
    assert_same_holidays([others[0], Holiday("New Year", month=1, day=1), others[-1]])


def test_bounds_and_days_of_week_of_a_rule():
    rules = [
        Holiday("Weekdays", month=7, day=4, days_of_week=(0, 1, 2, 3)),
        Holiday("Bounded", month=7, day=4, start_date="1990-07-04", end_date="2024-07-04"),
        Holiday("Late", month=12, day=31, observance=next_monday, start_date="2000-01-02"),
        Holiday("One day", month=5, day=1, start_date="2024-05-01", end_date="2024-05-01"),
    ]

    for rule in rules:
        assert_same_holidays([rule], BOUNDS[:3])
    # New Year's Eve moves into the next year, and one day can be a holiday twice
    assert_same_holidays([*rules, *rules[:2]])
    assert HolidayCalendar(rules=[rules[1]] * 2).holidays("2024-07-01", "2024-07-31").size == 2


def test_observance_functions():
    arguments = []

    def custom(day):
        # only a Timestamp has day_of_week and to_period
        arguments.append(type(day))
        return day + pd.Timedelta(days=day.day_of_week) if day.to_period("M") else None

    def without_some_years(day):
        return day if day.year % 2 else None

    # a function from elsewhere gets a Timestamp, as from pandas
    assert_same_holidays([Holiday("Custom", month=3, day=1, observance=custom)])
    assert set(arguments) == {pd.Timestamp}

    assert_same_holidays([Holiday("Sometimes", month=3, day=1, observance=without_some_years)], BOUNDS[:2])
    assert_same_holidays([Holiday("Nearest", month=7, day=4, observance=nearest_workday)])

    # one that gives times leaves the whole calendar to pandas
    with_time = Holiday("Noon", month=3, day=1, observance=lambda day: day + pd.Timedelta(hours=12))
    assert_same_holidays([with_time, Holiday("New Year", month=1, day=1)])


def test_holiday_calendar_keeps_its_interface():
    rules = [Holiday("New Year", month=1, day=1), Holiday("Independence", month=7, day=4, observance=nearest_workday)]
    calendar = HolidayCalendar(rules=rules, start_date="2020-01-01", end_date="2021-12-31")

    # default bounds, a part of them, and more than them
    assert calendar.holidays().astype(str).to_list() == ["2020-01-01", "2020-07-03", "2021-01-01", "2021-07-05"]
    assert calendar.holidays("2020-02-01", "2021-01-01").astype(str).to_list() == ["2020-07-03", "2021-01-01"]
    assert calendar.holidays("2019-01-01", "2019-12-31").astype(str).to_list() == ["2019-01-01", "2019-07-04"]

    # names
    expected = pd.Series("New Year", index=calendar.holidays("2020-01-01", "2020-01-31"))
    actual = calendar.holidays("2020-01-01", "2020-01-31", return_name=True)
    assert_series_equal(actual, expected, check_index_type=False, check_dtype=False)

    # other kinds of calendars are not converted
    own = type("OwnCalendar", (AbstractHolidayCalendar,), {"rules": rules, "holidays": lambda self: None})()
    assert HolidayCalendar.from_calendar(own) is own
    assert HolidayCalendar.from_calendar(calendar) is calendar
    assert HolidayCalendar.from_calendar(None) is None


@pytest.mark.parametrize("name", ["NYSE", "LSE", "SSE", "TASE", "XTAE", "XSGO", "24/7"])
def test_business_days_match_pandas(name):
    calendar = get_calendar(name)
    expected = CustomBusinessDay(
        holidays=calendar.adhoc_holidays, calendar=calendar.regular_holidays, weekmask=calendar.weekmask
    )

    actual = calendar.holidays()

    assert actual == expected
    assert hash(actual) == hash(expected)
    assert actual.holidays == expected.holidays
    assert actual.weekmask == expected.weekmask
    np.testing.assert_array_equal(actual.calendar.holidays, expected.calendar.holidays)
    np.testing.assert_array_equal(actual.calendar.weekmask, expected.calendar.weekmask)


def test_adhoc_holidays_of_every_type():
    class _TstAdhocCalendar(FakeCalendar):
        @property
        def adhoc_holidays(self):
            return [
                pd.Timestamp("2024-01-10 23:00", tz="America/New_York"),  # the 11th in UTC
                datetime(2024, 1, 11, 9, 30),
                date(2024, 1, 12),
                np.datetime64("2024-01-16T12:00", "ns"),
                "2024-01-17",
            ]

    closed = pd.bdate_range("2024-01-08", "2024-01-18").difference(
        _TstAdhocCalendar().valid_days("2024-01-08", "2024-01-18", tz=None)
    )

    assert closed.astype(str).to_list() == ["2024-01-10", "2024-01-11", "2024-01-12", "2024-01-16", "2024-01-17"]


@pytest.mark.parametrize("name", ["NYSE", "CME_Equity", "CMEGlobex_FX", "HKEX", "ICE", "SIFMAUS"])
def test_special_times_match_pandas(name, monkeypatch):
    ranges = [("1990-01-01", "2035-12-31"), ("2024-01-01", "2024-12-31"), ("2024-07-03", "2024-07-03")]
    calendar = get_calendar(name)
    actual = {
        (time, *dates): calendar.special_dates(time, *dates)
        for time in ("market_open", "market_close")
        for dates in ranges
    }

    # with the rules evaluated by pandas
    monkeypatch.setattr(HolidayCalendar, "from_calendar", lambda calendar: calendar)
    calendar = get_calendar(name)

    for (time, *dates), special in actual.items():
        assert_series_equal(special, calendar.special_dates(time, *dates), check_freq=False)
