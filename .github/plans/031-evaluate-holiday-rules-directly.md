# Evaluate holiday rules directly

1. Measure: the first `holidays()` call of a calendar takes 45 ms (median of all calendars) and 69 ms for NYSE on pandas 3.1. pandas evaluates each rule by stepping through the years from 1970 to 2200 with a DateOffset, adds its offset to each date in python, and then converts and sorts all holidays one by one. Complete.
2. Calculate the days of a rule with numpy: fixed dates, `Day`, `Easter` and `DateOffset(weekday=...)` offsets, and observance functions. Leave all other rules to pandas. Complete.
3. Give pandas the sorted holidays as a numpy busdaycalendar, which it takes as it is. Complete.
4. Use both for `holidays()` and the older weekmasks of NYSE and XTAE. Complete.
5. Test every rule of every registered calendar against pandas, and each kind of offset, bound and observance. Complete.
6. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
