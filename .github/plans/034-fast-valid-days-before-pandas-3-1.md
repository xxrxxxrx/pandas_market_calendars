# Make valid_days fast on pandas before 3.1

1. Measure: `pd.date_range` with a CustomBusinessDay steps from day to day in python on pandas 2.3 and 3.0, so `valid_days` from 1990 to 2035 takes about 90 ms. It is most of the time of a long `schedule` on pandas 3.0. pandas 3.1 (October 2026) filters a daily range with numpy instead. Complete.
2. Add `calendar_utils.business_days`, which does the same filter on the older versions for ranges of more than a month, and calls `pd.date_range` otherwise. pandas still checks the arguments and chooses the dtype. Complete.
3. Use it in `valid_days` of the base class, NYSE, TASE and XTAE, and for daily `date_range_htf`. Complete.
4. Test it against `pd.date_range`, including freq, dtype, time zones and errors. Complete.
5. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
