# Run the tests on every core in CI

1. [x] Time the suite in one process and spread over workers, with each pytest-xdist distribution mode.
2. [x] Set `-n auto --dist loadfile` for the workflow. Tests of one file share calendars that are slow to build, so files stay whole.
3. [x] Collect coverage with pytest-cov, which also measures the worker processes. The total matches the old command.
4. [x] Add pytest-xdist to the dev group, as the developer guide already describes.
5. [x] Run the suite this way on Python 3.10 to 3.15.
