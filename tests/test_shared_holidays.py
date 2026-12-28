from functools import partial

import numpy as np
import pandas as pd
import pytest
from pandas.tseries.holiday import AbstractHolidayCalendar, Holiday

from pandas_market_calendars import get_calendar, market_calendar
from pandas_market_calendars.calendars.mirror import XTAE_WEEKMASK_NEW, XTAE_WEEKMASK_OLD
from pandas_market_calendars.calendars.sse import lunisolar
from pandas_market_calendars.holidays.cn import sf_mapping
from pandas_market_calendars.market_calendar import HolidayCalendar
from tests.test_market_calendar import FakeCalendar


class _TstHolidaysCalendar(FakeCalendar):
    def __init__(self, regular=None, adhoc=None, weekmask="Mon Tue Wed Thu Fri"):
        self._regular, self._adhoc, self._mask = regular, adhoc or [], weekmask
        super().__init__()

    @property
    def regular_holidays(self):
        return self._regular

    @property
    def adhoc_holidays(self):
        return self._adhoc

    @property
    def weekmask(self):
        return self._mask


def closed_days(calendar, start="2024-01-01", end="2024-01-12"):
    all_days = pd.date_range(start, end, freq="B")
    return [str(day.date()) for day in all_days.difference(calendar.valid_days(start, end, tz=None))]


@pytest.mark.parametrize("name", ["NYSE", "SSE", "XHKG", "XKAR", "TASE", "24/7"])
def test_instances_share_holidays(name):
    # SSE, XHKG and XKAR build new rule objects for every instance, SSE with partial observances
    first, second = get_calendar(name), get_calendar(name)

    assert first is not second
    assert first.holidays() is second.holidays()


def test_weekmask_variants_are_shared_separately():
    nyse, tase, xtae = get_calendar("NYSE"), get_calendar("TASE"), get_calendar("XTAE")

    # each variant is reused by other instances
    assert nyse.holidays_pre_1952() is get_calendar("NYSE").holidays_pre_1952()
    assert tase.holidays_pre_2026() is get_calendar("TASE").holidays_pre_2026()
    old_week = xtae._get_holidays_for_weekmask(XTAE_WEEKMASK_OLD)
    assert old_week is get_calendar("XTAE")._get_holidays_for_weekmask(XTAE_WEEKMASK_OLD)

    # but not for another weekmask
    assert nyse.holidays().weekmask != nyse.holidays_pre_1952().weekmask
    assert tase.holidays().weekmask != tase.holidays_pre_2026().weekmask
    assert old_week.weekmask != xtae._get_holidays_for_weekmask(XTAE_WEEKMASK_NEW).weekmask


def test_different_holidays_are_not_shared():
    new_year = Holiday("New Year", month=1, day=1)
    calendar = AbstractHolidayCalendar(rules=[new_year])
    assert closed_days(_TstHolidaysCalendar(calendar)) == ["2024-01-01"]

    # another ad-hoc holiday
    assert closed_days(_TstHolidaysCalendar(calendar, [pd.Timestamp("2024-01-03")])) == ["2024-01-01", "2024-01-03"]

    # another rule
    second = AbstractHolidayCalendar(rules=[Holiday("New Year", month=1, day=2)])
    assert closed_days(_TstHolidaysCalendar(second)) == ["2024-01-02"]

    # an equal rule with another argument for its observance: the first and second day of the lunar year
    for delta, expected in [(0, "2025-01-29"), (1, "2025-01-30")]:
        observance = partial(lunisolar, mapping=sf_mapping, delta=delta)
        lunar = AbstractHolidayCalendar(rules=[Holiday("Spring Festival", month=1, day=21, observance=observance)])
        assert closed_days(_TstHolidaysCalendar(lunar), "2025-01-27", "2025-01-31") == [expected]

    # a rule object that is changed after it was used
    new_year.day = 5
    changed = AbstractHolidayCalendar(rules=[new_year])
    assert closed_days(_TstHolidaysCalendar(changed)) == ["2024-01-05"]

    # other default bounds
    bounded = HolidayCalendar(rules=[Holiday("New Year", month=1, day=1)], end_date="2020-12-31")
    assert closed_days(_TstHolidaysCalendar(bounded)) == []

    # another weekmask: Tuesday to Friday
    assert closed_days(_TstHolidaysCalendar(weekmask="Tue Wed Thu Fri")) == ["2024-01-01", "2024-01-08"]


def test_same_instant_in_another_time_zone_is_another_holiday():
    utc = pd.Timestamp("2024-01-03", tz="UTC")
    new_york = utc.tz_convert("America/New_York")  # 19:00 on January 2nd
    assert utc == new_york

    assert closed_days(_TstHolidaysCalendar(adhoc=[utc])) == ["2024-01-03"]
    assert closed_days(_TstHolidaysCalendar(adhoc=[new_york])) == ["2024-01-02"]


def test_pandas_default_bounds_are_part_of_the_content(monkeypatch):
    calendar = _TstHolidaysCalendar(AbstractHolidayCalendar(rules=[Holiday("New Year", month=1, day=1)]))
    assert calendar.holidays().holidays[-1] == np.datetime64("2200-01-01")

    monkeypatch.setattr(AbstractHolidayCalendar, "end_date", pd.Timestamp("2050-12-31"))

    calendar = _TstHolidaysCalendar(AbstractHolidayCalendar(rules=[Holiday("New Year", month=1, day=1)]))
    assert calendar.holidays().holidays[-1] == np.datetime64("2050-01-01")


def test_rules_with_custom_functions_are_evaluated_for_each_instance():
    # a function that is not part of pandas or one of the calendar packages can read anything
    announced = {"day": 2}

    def observance(date):
        return date.replace(day=announced["day"])

    def new_calendar():
        rule = Holiday("Announced", month=1, day=1, observance=observance)
        return _TstHolidaysCalendar(AbstractHolidayCalendar(rules=[rule]))

    assert closed_days(new_calendar()) == ["2024-01-02"]
    announced["day"] = 3
    assert closed_days(new_calendar()) == ["2024-01-03"]


def test_holidays_that_cannot_be_compared_are_built_for_each_instance():
    # a holidays() method of its own can depend on anything
    class CountingCalendar(AbstractHolidayCalendar):
        rules = []
        calls = 0

        def holidays(self, start=None, end=None, return_name=False):
            type(self).calls += 1
            return pd.DatetimeIndex([f"2024-01-0{self.calls + 1}"])

    assert closed_days(_TstHolidaysCalendar(CountingCalendar())) == ["2024-01-02"]
    assert closed_days(_TstHolidaysCalendar(CountingCalendar())) == ["2024-01-03"]

    # a rule attribute that is not hashable, with ad-hoc holidays that can only be read once
    rule = Holiday("New Year", month=1, day=1)
    rule.notes = np.array([1, 2])
    before = market_calendar._shared_business_day.cache_info().currsize

    calendar = _TstHolidaysCalendar(AbstractHolidayCalendar(rules=[rule]), [pd.Timestamp("2024-01-03")])

    assert closed_days(calendar) == ["2024-01-01", "2024-01-03"]
    assert market_calendar._shared_business_day.cache_info().currsize == before


def test_cache_clear_rebuilds_holidays():
    before = get_calendar("LSE").holidays()

    market_calendar._shared_business_day.cache_clear()

    after = get_calendar("LSE").holidays()
    assert after is not before
    assert after == before
