# Evaluate the rules of special times directly

1. Measure: the first schedule of a year takes 17 ms on CME_Equity, and half of it is pandas evaluating the rules of the early closes. Complete.
2. Use the direct evaluation of plan 031 for them as well. Complete.
3. Test the special times of six calendars against pandas. Complete.
4. Compare old and new output for all registered calendars on pandas 2.3, 3.0 and 3.1, and run the full suite, ruff and ty. Complete.
