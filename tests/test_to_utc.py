import re
from zoneinfo import ZoneInfo

import pandas as pd
import pytest
from pandas.testing import assert_series_equal

import pandas_market_calendars as mcal
from pandas_market_calendars import calendar_utils


@pytest.fixture(autouse=True)
def pandas_calls_zoneinfo(monkeypatch):
    # The table gives the same results on every version of pandas, so test it on all of them
    monkeypatch.setattr(calendar_utils, "PANDAS_CALLS_ZONEINFO", True)


def _daily(clock_time, start="1970-01-01", end="2060-12-31"):
    days = pd.date_range(start, end).as_unit("ns")
    return pd.Series(days + pd.Timedelta(clock_time), index=days, name="market_open")


def _with_pandas(times, tz):
    return times.dt.tz_localize(tz).dt.tz_convert("UTC")


@pytest.mark.parametrize("clock_time", ["08:00:00", "16:15:00"])
@pytest.mark.parametrize(
    "tz",
    [
        "UTC",
        "America/New_York",
        "America/Santiago",
        "Europe/London",
        "Africa/Casablanca",  # changes its clocks for every Ramadan
        "Asia/Kolkata",
        "Australia/Lord_Howe",  # moves its clocks by half an hour
        "Pacific/Auckland",
    ],
)
def test_to_utc_matches_pandas(tz, clock_time):
    times = _daily(clock_time)

    actual = calendar_utils.to_utc(times, ZoneInfo(tz))

    assert_series_equal(actual, _with_pandas(times, ZoneInfo(tz)))


@pytest.mark.parametrize("unit", ["s", "ms", "us", "ns"])
def test_to_utc_keeps_the_unit(unit):
    times = _daily("16:00:00").dt.as_unit(unit)

    actual = calendar_utils.to_utc(times, ZoneInfo("America/New_York"))

    assert actual.dt.unit == unit
    assert_series_equal(actual, _with_pandas(times, ZoneInfo("America/New_York")))


def test_to_utc_with_unsorted_and_repeated_days():
    times = pd.concat([_daily("09:30:00", "2020-01-01", "2024-12-31")] * 2).sample(frac=1, random_state=1)

    actual = calendar_utils.to_utc(times, ZoneInfo("America/New_York"))

    assert_series_equal(actual, _with_pandas(times, ZoneInfo("America/New_York")))


@pytest.mark.parametrize("clock_time", ["01:30:00", "02:30:00"], ids=["ambiguous", "nonexistent"])
def test_to_utc_raises_like_pandas(clock_time):
    times = _daily(clock_time)
    with pytest.raises(Exception, match="1970") as expected:
        _with_pandas(times, ZoneInfo("America/New_York"))

    with pytest.raises(type(expected.value), match=re.escape(str(expected.value))):
        calendar_utils.to_utc(times, ZoneInfo("America/New_York"))


@pytest.mark.parametrize(
    "times",
    [
        _daily("09:30:00", "2024-01-01", "2024-12-31").where(lambda s: s.dt.day != 7),
        _daily("09:30:00", "1677-09-23", "1700-12-31"),
        _daily("09:30:00", "2024-03-01", "2024-03-31"),
        _daily("09:30:00", "2024-03-01", "2024-02-28"),
        _daily("13:00:00")[::7],
    ],
    ids=["missing", "earliest", "month", "empty", "sparse"],
)
def test_to_utc_leaves_other_series_to_pandas(times):
    actual = calendar_utils.to_utc(times, ZoneInfo("America/New_York"))

    assert_series_equal(actual, _with_pandas(times, ZoneInfo("America/New_York")))


def test_schedule_stays_the_same(monkeypatch):
    calendar = mcal.get_calendar("NYSE")
    actual = calendar.schedule("1950-01-01", "1954-12-31", start="pre", end="post")

    monkeypatch.setattr(calendar_utils, "PANDAS_CALLS_ZONEINFO", False)
    expected = calendar.schedule("1950-01-01", "1954-12-31", start="pre", end="post")

    pd.testing.assert_frame_equal(actual, expected)
