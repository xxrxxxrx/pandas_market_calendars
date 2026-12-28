# Install CI dependencies with uv

1. [x] Time the pip steps against uv with an empty cache.
2. [x] Replace setup-python and pip with setup-uv, which the release workflow and the developer guide already use.
3. [x] Leave the cache off. Every dependency is a wheel, and uv does not store wheels in the CI cache by default.
