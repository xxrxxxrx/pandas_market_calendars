# Make schedules of night session calendars faster

1. Measure: each schedule for a new range of SHFE, DCE, CZCE and INE products takes 130 ms on pandas 2.3 and 90 ms on 3.0, but 10 ms on 3.1. Before 3.1, pandas steps through all Mondays until 2100 one by one, twice for each range. Then the opens and closes of all these days are converted to UTC, and cut to the range at the end. Complete.
2. List the Mondays as fixed steps of seven days. Complete.
3. Cut long lists of ad-hoc special dates to the range before converting their times. Complete.
4. Add tests for the listed Mondays, and for ad-hoc dates outside of the range. Complete.
5. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
