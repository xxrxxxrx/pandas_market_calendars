# Skip test runs that cannot change the result

1. [x] Count the pushes to dev in the last 30 days that only touch documentation: 51 of 105, mostly "Add PR # to change log".
2. [x] Check that no test reads `docs/`, `examples/`, Markdown or reStructuredText files.
3. [x] Ignore those paths on push only. Pull requests always run, so a required check never stays pending.
4. [x] Stop the run of a pull request's previous commit when a new one arrives.
