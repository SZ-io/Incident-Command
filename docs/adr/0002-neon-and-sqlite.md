# 0002: Neon Postgres, with SQLite locally

**Context:** the project needs Postgres, but development and tests should work without a database server.

**Decision:** use Neon for Postgres. When `DATABASE_URL` is empty, use a local SQLite file. `uv run pytest` uses SQLite. The tests that use the database also run on Postgres 18, the version of Neon, in a throwaway Docker container: `sh scripts/test_postgres.sh`, in CI and locally.

**Why:** Neon is hosted Postgres with a free plan, and the data survives app restarts. SQLite keeps tests and local work simple.

**Consequences:**
- A new clone works without a database account.
- The same models and Alembic migrations serve both databases.
- The code handles some differences: it turns on foreign keys in SQLite, stores times as UTC, and checks a connection before use because Neon drops idle ones.
- A Postgres-only problem is found in CI, not in a plain `uv run pytest`.
- Tests can never reach a real database. They ignore `DATABASE_URL`, and stop before the first test if `TEST_POSTGRES_URL` is not a local database named `ic_test`.
- The Postgres version is set by hand in the script. To check Neon's, run `SELECT version();` in its SQL editor. If the major version has changed, change the tag and the digest of the image together.
