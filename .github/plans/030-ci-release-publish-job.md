# Publish a release from its own job

1. [x] Time the jobs of the last release. The matrix runs the same 6 Ubuntu jobs three times, and one of them publishes without waiting for the others.
2. [x] Test each Python version once, on every core.
3. [x] Move the version check, tag, build and publish steps to a `release` job that needs all the tests to pass.
4. [x] Keep the workflow file name, because PyPI trusted publishing is tied to it.
5. [ ] Confirm on the next real release. The publish steps cannot be tried without one.
