# Cache special dates by year

1. Measure: `special_dates` for a single day takes as long as for 46 years, 11 ms on NYSE and 12 ms on CME_Equity, and the result is only reused for exactly the same range. A loop over days (`close_time_on`, `schedule(day, day)`) evaluates everything again for each day, and the cache keeps about 3 kB for each of them. Complete.
2. Evaluate and cache whole years, and take the requested range from them. pandas evaluates holiday rules from the year before a range to the year after it, so this does not evaluate anything new. Complete.
3. Keep evaluating only the requested range when the special times are defined outside of this package, because those can change between calls or be limited to some dates. Complete.
4. Clear the cache when a market time changes. XKRX has special times relative to the regular times, and kept the old ones. Complete.
5. Add tests for ranges, cache size, changed market times and the first and last year pandas supports. Complete.
6. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
