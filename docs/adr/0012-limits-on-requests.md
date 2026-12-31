# 0012: Limits on requests, and no waiting while holding one

**Context:** about 55 requests at once with a slow database stopped the whole server for 30 seconds. 15 of them held a database connection and waited for a thread, and 40 held a thread and waited for a connection. Clients that never read their answer could do the same with 15 connections. One body of 300 MB raised the memory to about 1 GB, without a login. Live AI (#23 to #25) adds calls that take many seconds.

**Decision:**
- **Database places:** at most 15 requests use the database at once, one for each connection of the pool. A request waits for its place before it has a thread or a connection. After 5 seconds it gets 503 with `Retry-After: 5`, and nothing was changed. The place is free again before the answer is sent.
- **Largest body:** 16 KB, or 300 KB for a picture upload. `BodyLimit` checks this for every address, before the login and before any route, and answers 413.
- **The rule for live AI: no AI call while holding a database place, a thread or a run's lock.**
  - Place: `CurrentUser` and `DbSession` keep their place until the route returns, so a route that waits for the AI could not use them.
  - Thread: the call is async.
  - Lock: a request that waits for a run's lock holds a place and a thread, so a lock held during a call would block more than its own run.

**Why these numbers:** 15 is the size of the pool. It leaves 25 of the 40 threads for `GET /health` and the page files, and fits Neon's smallest size. 5 seconds of waiting and at most 10 to connect stay within the 15 seconds after which the browser gives up. The largest valid body of a normal request is about 1 KB.

**Alternatives** (tried with 70 requests at once and 0.5 seconds per query, where not said otherwise):
- A pool of 40, like the threads: all requests worked, but `/health` took up to 4.9 seconds.
- At most 40 API requests at once: slow AI calls would use up the 40.
- FastAPI's own `max_concurrency`: the wait has no end. With 200 requests, the last answer came after 28.6 seconds, when the browser had long given up.
- uvicorn's `--limit-concurrency`: it counts idle connections too, and would also refuse `/health` and the page.
- FastAPI's own `max_body_size`: it answers in plain text, and a large body without a length wrote an error trace to the log.
- Checking the login before the size: strangers could then use database places with huge requests.

**Consequences:**
- With 70 requests at once and 0.1 seconds per query, all succeed within about 2 seconds, and `/health` answers at once. With 0.5 seconds per query, 45 succeed and 25 get 503.
- `DbSession` in `app/api/limits.py` is the only way for a route to reach the database. A route that opens its own session skips the limit.
- A 503 can take the place of another answer, such as 401.
- With 20 pretend AI calls of 8 seconds beside 40 offline requests, all 40 got 503 when the calls kept their place, and all 40 worked within 0.3 seconds when they did not.
- This record first planned a short login check for a route that waits for the AI. #23 did not need it: no route waits, because turns are written in the background and the page asks for them ([ADR 0014](0014-live-turns-in-the-background.md)). `tests/test_live.py` tests the rule with 20 live runs whose AI never answers.
- Both numbers were measured on a Mac. They are single constants, and are checked again on Render (#31).
- What the limits do not cover is in [SECURITY.md](../../SECURITY.md#server-load).
