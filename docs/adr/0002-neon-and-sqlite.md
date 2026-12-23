# 0002: Neon Postgres, with SQLite locally

**Context:** the project needs Postgres, but development and tests should work without a database server.

**Decision:** use Neon for Postgres. When `DATABASE_URL` is empty, use a local SQLite file. Tests and CI use SQLite.

**Why:** Neon is hosted Postgres with a free plan, and the data survives app restarts. SQLite keeps tests and local work simple.

**Consequences:**
- A new clone works without a database account.
- The same models and Alembic migrations serve both databases.
- The code handles some differences: it turns on foreign keys in SQLite, stores times as UTC, and checks a connection before use because Neon drops idle ones.
- The tests do not run on Postgres, so a Postgres-only problem could be missed.
