# Share holiday offsets between calendar instances

1. Measure: `get_calendar()` returns a new instance each time, and the first `holidays()` call of an instance evaluates all of its rules. On dev that takes 45 ms for the median calendar and over 400 ms for XKRX. With direct evaluation (plan 031) it is 1 to 7 ms for most, but still 400 ms for the lunar holidays of XKRX and 65 ms for the Hebrew ones of XTAE, which pays for it in every `valid_days` call. Complete.
2. Cache the built `CustomBusinessDay` in an LRU cache whose key is the content of the holidays: rules, ad-hoc holidays with their time zone, default bounds and weekmask. Identity does not work as a key, 21 calendars create new rule objects for every instance. Complete.
3. Use it for the older weekmasks of NYSE, TASE and XTAE as well. Complete.
4. Build without the cache, as before, when the content does not tell everything: a holiday calendar with its own `holidays()` method, a rule function from outside of pandas, exchange_calendars and this package, or an attribute that is not hashable. Complete.
5. Test sharing, and every way in which holidays can differ. Complete.
6. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
