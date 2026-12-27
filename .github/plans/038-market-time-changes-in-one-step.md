# Look up market time changes in one step

1. Measure: `days_at_time` makes a pass over all days for every date on which a market time changed. The close of XSGO changes twice a year, 140 times in total, so each of its schedules takes 24 ms and each `close_time_on` 21 ms on pandas 3.1. Complete.
2. Find the change that applies to each day with one sorted search. The docs require the dates to be in ascending order. Market times without changes take the same path as before. Complete.
3. Add a test for days before, on and after changes, in any order, and for no days. Complete.
4. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
