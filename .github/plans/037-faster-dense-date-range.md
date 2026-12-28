# Make long intraday date_range calls faster

1. Measure: `date_range` with 1 minute bars from 1990 to 2035 takes 0.6 s on NYSE (4.5 million bars) and 3 s on CME_Equity (16 million bars), and needs 545 MB and 1.7 GB for results of 36 MB and 130 MB. Over 90% of the time is one `sort_values` and one `drop_duplicates`, on values that are already in order. Complete.
2. Build the bars in plain datetime64 arrays. With `force_close=True`, move the first bar on or after each session end back onto the end instead of appending the ends and sorting. Drop duplicates by comparing neighbours when the bars are in order. Complete.
3. Keep sorting or hashing for overlapping sessions, where the bars are not in order. Complete.
4. Add tests against bars that are built one by one, for every `closed` and `force_close`. Complete.
5. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
