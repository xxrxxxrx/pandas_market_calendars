from datetime import time

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal, assert_series_equal
from pandas.tseries.holiday import AbstractHolidayCalendar

from pandas_market_calendars import get_calendar
from pandas_market_calendars.calendars.nyse import NYSEExchangeCalendar
from tests.test_market_calendar import FakeCalendar


@pytest.mark.parametrize("name", ["NYSE", "CME_Equity", "HKEX", "TASE", "XTAE", "TAIFEX"])
def test_special_dates_are_the_same_for_any_range_of_a_year(name):
    calendar = get_calendar(name)
    whole_year = {
        market_time: calendar.special_dates(market_time, "2024-01-01", "2024-12-31")
        for market_time in ("market_open", "market_close")
    }

    for start, end in [("2024-01-01", "2024-01-31"), ("2024-07-03", "2024-07-03"), ("2024-10-02", "2024-12-31")]:
        for market_time, expected in whole_year.items():
            # a new instance only evaluates this range
            actual = get_calendar(name).special_dates(market_time, start, end)
            assert_series_equal(actual, expected.loc[start:end], check_freq=False)
            # and an instance that was used before gives the same
            assert_series_equal(calendar.special_dates(market_time, start, end), actual, check_freq=False)


def test_special_dates_range_over_two_years():
    calendar = get_calendar("NYSE")

    special = calendar.special_dates("market_close", "2023-11-25", "2024-11-28")

    # Christmas Eve 2023 was a Sunday; the day after Thanksgiving is outside the range in both years
    assert special.index.astype(str).to_list() == ["2024-07-03"]


def test_special_dates_cache_does_not_grow_with_the_number_of_ranges():
    calendar = get_calendar("NYSE")

    for day in calendar.valid_days("2024-01-01", "2024-12-31"):
        calendar.close_time_on(day)
        calendar.schedule(day, day)

    # market_open and market_close of 2024 for the schedule, and market_close without holidays for close_time_on
    assert len(calendar._special_dates_cache) == 3


def test_special_dates_result_can_be_changed():
    calendar = get_calendar("NYSE")
    expected = calendar.schedule("2024-07-01", "2024-07-05")

    special = calendar.special_dates("market_close", "2024-07-03", "2024-07-03", filter_holidays=False)
    special.iloc[0] = pd.Timestamp("2024-07-03 12:00", tz="UTC")

    assert_frame_equal(calendar.schedule("2024-07-01", "2024-07-05"), expected)


def test_special_dates_follow_a_changed_market_time():
    # XKRX opens an hour late on the day of the college entrance exam, relative to the regular open
    with pytest.warns(UserWarning):
        calendar = get_calendar("XKRX")
    seoul = calendar.tz
    assert calendar.open_time_on("2024-11-14") == time(10, tzinfo=seoul)

    calendar.change_time("market_open", time(8))

    assert calendar.open_time_on("2024-11-14") == time(9, tzinfo=seoul)
    schedule = calendar.schedule("2024-11-13", "2024-11-14", tz=seoul)
    assert schedule["market_open"].dt.time.to_list() == [time(8), time(9)]


@pytest.mark.parametrize("start, end", [("1677-09-23", "1677-12-31"), ("2262-01-01", "2262-04-09")])
def test_special_dates_in_the_first_and_last_year_of_nanosecond_timestamps(start, end):
    # these years cannot be widened to January 1st and December 31st
    schedule = get_calendar("NYSE").schedule(start, end)

    assert len(schedule) > 60


def test_special_dates_of_a_calendar_from_elsewhere_are_evaluated_for_each_range():
    ranges = []

    class LimitedHolidays(AbstractHolidayCalendar):
        def holidays(self, start=None, end=None, return_name=False):
            ranges.append((str(start.date()), str(end.date())))
            if start < pd.Timestamp("2024-06-01"):
                raise ValueError("no data")
            return pd.DatetimeIndex(["2024-07-05"])

    class _TstSpecialTimesCalendar(FakeCalendar):
        announced = ["2024-07-08"]

        @property
        def special_closes(self):
            return [(time(11, 30), LimitedHolidays(rules=[]))]

        @property
        def special_closes_adhoc(self):
            return [(time(11, 40), self.announced)]

    calendar = _TstSpecialTimesCalendar()

    # only the requested range is evaluated, the data does not cover the whole year
    special = calendar.special_dates("market_close", "2024-07-01", "2024-07-12")
    assert special.index.astype(str).to_list() == ["2024-07-05", "2024-07-08"]
    assert ranges == [("2024-07-01", "2024-07-12")]

    # and special times that are announced later are used for another range
    calendar.announced = ["2024-07-08", "2024-07-10"]
    special = calendar.special_dates("market_close", "2024-07-01", "2024-07-11")
    assert special.index.astype(str).to_list() == ["2024-07-05", "2024-07-08", "2024-07-10"]


def test_special_dates_by_year_for_subclasses_with_other_market_times():
    class _TstLateNYSE(NYSEExchangeCalendar):
        aliases = ["_TstLateNYSE"]
        regular_market_times = {"market_open": ((None, time(11)),), "market_close": ((None, time(16)),)}

        @property
        def special_opens(self):
            return []

    calendar = _TstLateNYSE()

    # the special closes are still the ones of this package, the special opens are not
    assert calendar._has_fixed_special_times("market_close")
    assert not calendar._has_fixed_special_times("market_open")
    # there is no definition of special times for this one
    assert calendar._has_fixed_special_times("lunch")
