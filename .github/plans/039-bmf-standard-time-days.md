# Find the late closes of BMF without a loop

1. Measure: `special_closes_adhoc` checks every weekday from 2019 to 2100 for daylight saving time in python, about 100 ms on pandas 3.1. It runs for each new schedule range, more than 90% of the time of a one year schedule. Complete.
2. Compare the UTC offset of all days at once, and do it once per process because these days never change. Filter a daily range by weekday, because `bdate_range` steps day by day before pandas 3.1. Complete.
3. Add a test against `Timestamp.dst()` of each day. Complete.
4. Compare old and new output on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
