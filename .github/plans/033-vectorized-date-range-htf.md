# Vectorize date_range_htf

1. Measure: a two-day stride or a weekly range from 1990 to 2035 takes about 50 ms on pandas 3.1, because pandas creates an offset object and a Timestamp for every element, and steps through the weekly anchors one by one. Complete.
2. Daily strides: list the open days with `np.is_busday` and pick every n-th one. Complete.
3. Week, month, quarter and year: roll all anchors with one `np.busday_offset` call, and generate weekly anchors as fixed seven day steps. Complete.
4. Add tests that build the expected days one at a time and by grouping the open days. Complete.
5. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
