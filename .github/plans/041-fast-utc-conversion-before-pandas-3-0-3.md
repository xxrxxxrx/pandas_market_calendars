# Convert session times to UTC fast on pandas before 3.0.3

1. Measure: until 3.0.3, pandas calls the ZoneInfo object several times for every value that it localizes, over 3 us per value. `schedule_from_days` for the days from 1990 to 2035 takes 80 to 160 ms on pandas 2.3, over 80% of it for this. Python 3.10 cannot install a newer pandas than 2.3. Complete.
2. Add `calendar_utils.to_utc`, which looks up the UTC offset of each day in a table on these versions. Leave short series, sparse days, days next to a clock change, and with them all errors for ambiguous and nonexistent times to pandas. Complete.
3. Let NYSE move the close of Saturdays only when there are any. That conversion was as slow. Complete.
4. Test it against pandas for all time zones, and add tests for clock changes, errors and other kinds of series. Complete.
5. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
