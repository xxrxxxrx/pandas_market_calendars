# Make open_at_time faster

1. Measure: one `open_at_time` or `is_open_now` call takes about 1.2 ms on pandas 3.1, whatever the length of the schedule. It runs about 30 small pandas operations to look at one row of two to eight times, and it is usually called in a loop. Complete.
2. Keep the search for the row vectorized, and evaluate the times of that row in plain python. Complete.
3. Add a test for missing times and column order. The existing tests cover breaks, interruptions, offsets and errors. Complete.
4. Compare old and new results for random timestamps on all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
