# Design

## Context

See proposal.md for motivation and `specs/` for the exact behavior. This file repeats what the survey found, because the build runs in a session that has not seen it.

What exists now:
- `app/db` has `User` (`id`, `username` as typed, `password_hash` up to 255 characters) and a finished-run `Run`. The unique index `uq_users_username_lower` on `lower(username)` makes `Dana` and `dana` the same name. `get_session` is a FastAPI dependency that gives one session per request. No route uses the database yet.
- `app/game/run.py` has the frozen, in-memory `Run`, a different class from the `Run` in `app/db`. `app/api/store.py` keeps these runs in memory (ADR 0007).
- `app/api/routes.py` has the four game routes, with no login. `app/auth` is empty.
- The page sends a strict Content-Security-Policy (`app/web/routes.py`). It does not change here.
- Tests run on SQLite only. `tests/conftest.py` sets `DATABASE_URL=sqlite://`, an empty in-memory database without tables.

Two problems found in the survey, both confirmed by running code:
- **The default 422 answer repeats the input.** `{"type": "string_too_short", ..., "input": "secret7"}` sends the password back. If the username is missing, `input` is the whole body, password included. A password with a broken Unicode character (`"\ud800"` in JSON) even gives a 500, because the echoed input cannot be encoded.
- **`alembic check` passes on SQLite when the username index is missing.** Alembic cannot read an index on an expression there and skips it with a warning. `test_migrations_match_the_models` therefore does not protect it.

## Goals / Non-Goals

**Goals:**
- #17, #18, #19 and #26 can use the logged-in user without changing this code.
- No route can forget to check who owns a run.
- The test suite stays fast (314 tests in 1.3 seconds before this change).

**Non-Goals:**
- Any change in `app/web`. The browser game does not work on this branch until #19.
- A limit on login attempts, a "log out everywhere" button, and changing or deleting an account.
- Running the tests on Postgres.

## Routes

| Method and path | Needs login | Request | Success | Errors |
|---|---|---|---|---|
| `POST /api/register` | no | `{username, password}` | 201 `{username}` | 409 name taken, 422 |
| `POST /api/login` | no | `{username, password}` | 200 `{token, username, expires_at}` | 401 wrong name or password, 422 |
| `POST /api/logout` | yes | none | 204, empty | 401 |
| `GET /api/stories` | no | none | 200, as now | none |
| `POST /api/runs` | yes | as now | 201, as now | 401, 404 story, 422 |
| `GET /api/runs/{run_id}` | yes | none | 200, as now | 401, 404 run, 422 malformed ID |
| `POST /api/runs/{run_id}/choices` | yes | as now | 200, as now | 401, 404 run, 409, 422 |

`/`, `/static`, `/health` and FastAPI's `/docs` stay public.

| Status | `detail` |
|---|---|
| 401, on routes that need login | `not logged in`, with the header `WWW-Authenticate: Bearer` |
| 401, on login | `wrong username or password` |
| 404 | `run not found` or `story not found`, as now |
| 409, on register | `username is taken` |
| 422 | A list of `{type, loc, msg}` |

- **Order of checks:** a missing or bad token gives 401 before a malformed run ID, a wrong field or a run that is not theirs. The exception is a body that is not valid JSON: FastAPI reads the body first, so that gives 422 even without a token.
- **A body that is not UTF-8** gives FastAPI's own 400, `There was an error parsing the body`. It does not repeat the input.
- **`username`** in the register and login answers is the name as typed at registration, so logging in as `dana` returns `Dana`.
- **`expires_at`** is a UTC time with its zone.
- **Register rules:** the username matches `^[A-Za-z0-9_]{3,20}$`, and the password has 8-64 characters. Pydantic counts Unicode characters, not bytes, and does not remove spaces. Unexpected fields are rejected, as in the other requests.
- **Login rules:** both fields are plain strings, with no length or character rules in the schema. A name or password that cannot belong to any account gives the normal 401, not 422.

## Files and functions

Import direction: `app/api` → `app/auth` → `app/db`. `app/api` also imports `app/db` for `get_session`, `Session` and `User`. `app/auth` never imports `app/api`, and `app/db` imports neither. Only `app/db` imports sqlalchemy.

**`app/db`**

| Where | What |
|---|---|
| `models.py` | `Token`, see below |
| `migrations/versions/0002_tokens.py` | Creates and drops the table |
| `accounts.py` (new) | `add_user(session, username, password_hash) -> User`, raises `UsernameTaken` |
| | `find_user(session, username) -> User \| None`, in any letter case |
| | `add_token(session, user_id, token_hash, expires_at, now)`: also deletes this user's expired tokens |
| | `find_token_user(session, token_hash, now) -> User \| None`: only if `expires_at > now` |
| | `delete_token(session, token_hash)` |
| `__init__.py` | Exports the above, and `Session` from sqlalchemy, so other packages can use it in type hints |

The functions that write also commit.

**`app/auth`**

| Where | What |
|---|---|
| `passwords.py` (new) | `HASHER`, `hash_password(password) -> str`, `verify_password(password_hash, password) -> bool`, `verify_nothing()` |
| `accounts.py` (new) | `USERNAME_PATTERN`, `PASSWORD_MIN`, `PASSWORD_MAX`, `TOKEN_LIFE` (24 hours) |
| | `register(session, username, password) -> User` |
| | `login(session, username, password, now=None) -> Login`, raises `LoginRejected`. `Login` is a frozen dataclass: `token`, `username`, `expires_at` |
| | `user_for_token(session, token, now=None) -> User \| None` |
| | `logout(session, token)` |
| `__init__.py` | Exports what `app/api` uses, `UsernameTaken` included |

`now` is the current UTC time when it is not given. Tests pass it in instead of waiting.

**`app/api`, `app/game` and `app/main.py`**

| Where | What |
|---|---|
| `app/api/accounts.py` (new) | The three account routes, and the dependency `current_user` with its type `CurrentUser` |
| `app/api/schemas.py` | `RegisterRequest`, `LoginRequest`, `RegisteredView`, `LoginView` |
| `app/api/routes.py` | `CurrentUser` on the three run routes; passes `user.id` to `Run` and to the store |
| `app/api/store.py` | `get(run_id, user_id)` and `update(run_id, user_id, change)`; another user's run raises `RunNotFound` |
| `app/api/errors.py` (new) | `invalid_request`, the handler for `RequestValidationError` |
| `app/api/__init__.py` | Also exports the accounts router, `current_user` and `invalid_request` |
| `app/game/run.py` | `user_id: int` on `Run`, right after `id` |
| `app/main.py` | Includes the accounts router and registers the handler |

`current_user` uses `HTTPBearer(auto_error=False)` from FastAPI, so `/docs` gets an "Authorize" button and the app sends its own 401 text.

## The `tokens` table

Migration `0002`, after `0001`. `users` and `runs` do not change.

| Column | Type | Notes |
|---|---|---|
| `token_hash` | `String(64)` | Primary key `pk_tokens`. SHA-256 of the token, in hex |
| `user_id` | `Integer` | `fk_tokens_user_id_users` to `users.id`, `ON DELETE CASCADE`; index `ix_tokens_user_id` |
| `expires_at` | `UtcDateTime` in the model, `DateTime(timezone=True)` in the migration | Login time plus 24 hours |

All three are required. The survey's prototype of this table passed upgrade and `alembic check`, deleted a user's tokens with the user, and rejected a token at exactly `expires_at`.

## Main flows

**Register:** check the rules (schema), hash the password, insert the user, commit. If the insert raises `IntegrityError`, roll back and raise `UsernameTaken` with `from None`, so the error text with the row's values is not logged.

**Login:**
1. If the name does not match `USERNAME_PATTERN` or the password is not 8-64 characters or has a broken Unicode character (which JSON allows but Argon2 cannot hash), call `verify_nothing()` and raise `LoginRejected`. There is no query, so a NUL character never reaches Postgres, which does not accept it in text. A very long password is never hashed.
2. Find the user. If there is none, call `verify_nothing()` and raise `LoginRejected`.
3. Verify the password. If it is wrong, raise `LoginRejected`.
4. Create `secrets.token_urlsafe(32)`, store its SHA-256 and return the token.

Use `re.fullmatch` for the name: `$` with `re.match` would allow a final newline.

**A request that needs login:** read the bearer token, hash it with SHA-256, and find the user whose token has not expired.

## Decisions

All 16 were approved after the survey.

1. **Argon2id with `argon2-cffi`.** bcrypt reads at most 72 bytes, and 64 Hebrew letters are 128 bytes: bcrypt 5 raises `ValueError`, and older versions silently cut the password. Hashing twice works around this, but OWASP warns about its pitfalls and keeps bcrypt for legacy systems. Python's standard library has no Argon2.
2. **19 MiB of memory, 2 passes, 1 thread, and at most 4 hashes at once.** `PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)` is the OWASP minimum. It took about 10 ms on the development Mac, against 20 ms and 64 MiB for the library default. A `threading.BoundedSemaphore(4)` around hashing and verifying keeps the memory near 76 MiB. Without it, a burst of logins could fill a small free host.
3. **A random token, stored hashed in the database.** Logout works at once, a deleted user's token stops working, a restart does not end logins, and there is no secret to manage. A signed JWT was rejected: it needs a secret and another dependency, and logout would only delete the browser's copy. SHA-256 is enough for the stored copy, because the token is random and cannot be guessed. The cost is one short query per request.
4. **The token travels in the `Authorization: Bearer` header.** The browser never sends it by itself, so there is no CSRF. An HttpOnly cookie was rejected: scripts could not read it, but injected code could still act as the user, and it needs CSRF protection and a `Secure` flag that differs between local HTTP and production. The page's policy already blocks outside and inline scripts and HTML writing. #19 keeps the token in `sessionStorage`, like the run: it survives a refresh, and a new tab needs a new login.
5. **A logout route now.** It is small, and #19 needs it.
6. **No "who am I" route.** The login answer has the name and the expiry. #48 can add a profile route.
7. **Registering returns no token.** The spec gives tokens at login only, so the browser calls login next.
8. **Validation errors never repeat the input, on any route.** One app-wide handler returns only `type`, `loc` and `msg`. A handler for the account routes alone was rejected: a new route could forget it. `ctx` is left out too, because nothing uses it.
9. **No limit on login attempts.** The slow hash and the limit of 4 slow guessing down. Locking a username would let anyone lock out Dana, and a limit per IP depends on the host's proxy. SECURITY.md records this, and #31 looks at it again.
10. **Another user's run gives 404, with the same text as an unknown run.** 403 would confirm that the run exists.
11. **The owner is `user_id` on the in-memory `Run`, and the store requires it.** It is plain data, so `app/game` stays pure, and #17 needs it when saving. `get` and `update` cannot be called without a user.
12. **The story list is public.** It has only titles and intros.
13. **Hold this PR and merge it right before #19.** #19 is built on a branch from this one, so `main` is unplayable only for minutes. A switch that turns login off was rejected: it is a security bypass that someone must remember to remove.
14. **Two tests compare the username index in the migration and the model.** On SQLite, the index SQL in `sqlite_master` after the migration must equal the one after `Base.metadata.create_all`. For Postgres, the line from `alembic upgrade head --sql` must equal `CreateIndex(index)` compiled for Postgres. Neither needs a Postgres server. Both match today. A run on a real Neon branch comes before #31.
15. **Fix the spec gaps in this change:** logout, reading a run, another user's run, password characters and the public story list. ADR 0007 is corrected too: login does not stop a logged-in user from pushing other players' runs out of the newest 1,000.
16. **ADR 0009 records the token and header choice.** #19 and #31 depend on it.

Three smaller choices that follow from these:
- **Insert first, do not look first.** Two registrations at the same moment then take the same path as two in a row: the index rejects one. The survey ran this 20 times with two threads on SQLite, and each time one succeeded and one was rejected.
- **`verify_nothing()`** checks a fixed password against a dummy hash made once with `HASHER`, so a wrong name takes about as long as a wrong password.
- **`verify_password`** returns false only for a wrong password. A damaged hash in the database raises an error, so it is noticed.

## Worked example

| # | Who | Request | Answer |
|---|---|---|---|
| 1 | Dana | register `Dana` / `correct-horse` | 201 `{"username": "Dana"}` |
| 2 | Someone | register `dana` / `other-pass1` | 409 `username is taken`; Dana's account is unchanged |
| 3 | Someone | log in `dana` / `wrong-pass` | 401 `wrong username or password`, no token |
| 4 | Dana | log in `dana` / `correct-horse` | 200, a token, `"username": "Dana"`, `expires_at` 24 hours from now |
| 5 | Visitor | `POST /api/runs` without a token | 401 `not logged in`; no run is created |
| 6 | Dana | `POST /api/runs` with the token | 201, run R at turn 1 |
| 7 | Omer | register, log in, `GET /api/runs/R` | 404 `run not found` |
| 8 | Omer | choose A in R | 404 `run not found` |
| 9 | Dana | `GET /api/runs/R` | 200, still at turn 1 |
| 10 | Dana | log out, then `GET /api/runs/R` | 204, then 401 |

## Tests

- **Fast hashing:** an automatic fixture in `tests/conftest.py` replaces `HASHER` with one that uses argon2's `CHEAPEST` profile (0.01 ms) and returns the real one. One test uses the real one to check its settings.
- **Game tests need no database:** the `client` fixture in `tests/test_api.py` overrides `current_user` with a fixed user. FastAPI then skips the token and the session.
- **Account tests use the real path:** a migrated SQLite file (about 17 ms each) and real tokens. The `engine` fixture moves from `tests/test_db.py` to `tests/conftest.py`, and `at_the_same_moment` from `tests/test_api.py` to `tests/helpers.py`, so both files can use them.

## What later issues use

- **#17:** `run.user_id` when saving, and `CurrentUser` for My runs.
- **#18:** `CurrentUser`.
- **#19:** adds the header and the 401 case in `api.js`, and the login, register and logout screens. On logout it must also clear the saved run, so the next user of the tab does not see it.
- **#26:** counts live runs by `user_id`. One person can register many accounts, so the $5 cap is the real protection.
- **#31:** runs migrations on deploy, serves HTTPS only and keeps one worker. No new secret.

## Risks / Trade-offs

- [The game now needs a working, migrated database, even offline] → README and CLAUDE.md say to run the migration first.
- [Each request that needs login adds one query to Neon] → Accepted; it is one lookup by primary key.
- [Postgres is not tested in CI (ADR 0002)] → The SQL comparison tests, and a run on a Neon branch before #31.
- [`main` is unplayable if this merges and #19 is late] → Decision 13.
- [Registration shows whether a name is taken] → Accepted; the spec requires rejecting duplicates.
- [A script injected into the page could read the token] → The page's policy, plain-text rendering and the 24-hour limit.

## Migration Plan

Run `uv run alembic upgrade head` before starting the new code. Nothing is deployed, so there is no live data. To go back, run `uv run alembic downgrade 0001`, which drops only the tokens: users stay, and everyone has to log in again.
