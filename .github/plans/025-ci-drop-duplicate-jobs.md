# Run each Python version once in CI

1. [x] Time the jobs of three recent `test_runner` runs. All 18 use `runs-on: ubuntu-latest`, so the `os` entries repeat the same 6 jobs three times.
2. [x] Remove `os` from the matrix and from the Coveralls flag name.
3. [x] Check the workflow with actionlint.

Windows and macOS were never tested by this workflow. Adding them is a separate decision, because it costs time instead of saving it.
