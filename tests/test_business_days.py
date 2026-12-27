import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_index_equal

from pandas_market_calendars import calendar_utils, get_calendar


@pytest.mark.parametrize("tz", [None, "UTC", "America/New_York", "Asia/Tokyo"])
@pytest.mark.parametrize("end", ["2024-01-02", "2024-02-15", "2031-06-30"])
def test_business_days_match_pandas_date_range(end, tz):
    holidays = get_calendar("NYSE").holidays()
    # New Year's Day 2024 is closed, and 2024-02-15 is an open day
    expected = pd.date_range("2024-01-01", end, freq=holidays, tz=tz)

    actual = calendar_utils.business_days("2024-01-01", end, holidays, tz)

    # this also compares the freq and the dtype
    assert_index_equal(actual, expected, exact=True)
    assert actual.freq == holidays
    assert actual.dtype == expected.dtype


def test_business_days_ignore_the_time_of_the_bounds():
    holidays = get_calendar("LSE").holidays()
    expected = pd.date_range("2024-03-04", "2025-03-04", freq=holidays, tz="UTC")

    actual = calendar_utils.business_days("2024-03-04 23:30", "2025-03-04 00:15", holidays, "UTC")
    assert_index_equal(actual, expected)

    start, end = pd.Timestamp("2024-03-04 23:30", tz="UTC"), pd.Timestamp("2025-03-04 00:15", tz="UTC")
    assert_index_equal(calendar_utils.business_days(start, end, holidays, "UTC"), expected)


def test_business_days_without_open_days():
    holidays = get_calendar("LSE").holidays()

    # end before start
    assert calendar_utils.business_days("2024-03-04", "2023-03-04", holidays).empty

    # more than a month without an open day
    closed = pd.offsets.CustomBusinessDay(holidays=pd.date_range("2024-01-01", "2024-12-31").to_list())
    assert calendar_utils.business_days("2024-02-01", "2024-04-30", closed).empty


def test_business_days_keep_the_errors_of_date_range():
    # bounds in another time zone
    holidays = get_calendar("LSE").holidays()
    start, end = pd.Timestamp("2024-01-01", tz="Asia/Tokyo"), pd.Timestamp("2024-12-31", tz="Asia/Tokyo")
    with pytest.raises(AssertionError, match="time zone"):
        calendar_utils.business_days(start, end, holidays, "UTC")

    # in Cairo, daylight saving time skipped midnight on Friday 2005-04-29: only a range that opens on it fails
    fridays = pd.offsets.CustomBusinessDay(weekmask="Fri")
    with pytest.raises(Exception, match="2005-04-29"):  # the type differs between pandas versions
        calendar_utils.business_days("2005-01-01", "2005-12-31", fridays, "Africa/Cairo")
    mondays = pd.offsets.CustomBusinessDay(weekmask="Mon")
    assert len(calendar_utils.business_days("2005-01-01", "2005-12-31", mondays, "Africa/Cairo")) == 52


def test_business_days_with_other_offsets():
    # not what holidays() returns, but these still work
    for offset in [pd.offsets.CustomBusinessDay(2), pd.offsets.BDay(), pd.offsets.Week(weekday=2)]:
        expected = pd.date_range("2024-01-01", "2024-12-31", freq=offset)
        assert_index_equal(calendar_utils.business_days("2024-01-01", "2024-12-31", offset), expected)

    # a busdaycalendar without holidays that is open every day
    every_day = pd.offsets.CustomBusinessDay(calendar=np.busdaycalendar(weekmask="1111111"))
    assert len(calendar_utils.business_days("2024-01-01", "2024-12-31", every_day)) == 366
