# Tasks

Read design.md first. `tests/test_api.py` and `tests/test_run.py` fail from task 3.1 until 4.1 and 4.2 are done. The browser game does not work on this branch until #19.

## 1. Database and migration

- [x] 1.1 Add `Token` to `app/db/models.py` and write migration `0002_tokens.py` as in design.md; update the table list in `test_migrations_upgrade_and_downgrade`; verify that test and `test_migrations_match_the_models` pass
- [x] 1.2 Add `app/db/accounts.py` with its five functions and `UsernameTaken`, and export them, `Token` and `Session` from `app/db`; verify `tests/test_architecture.py` passes
- [x] 1.3 Test in `tests/test_db.py` that the username index is the same in migration and model, once from SQLite and once from the Postgres SQL (decision 14); verify both tests fail when `lower(username)` is changed to `username` in the migration, then undo that change

## 2. Auth

- [x] 2.1 Add `argon2-cffi` with `uv add`, and write `app/auth/passwords.py`; verify in a Python shell that 64 Hebrew letters hash and verify, and that a different last letter does not
- [x] 2.2 Write `app/auth/accounts.py` and the exports; verify `tests/test_architecture.py` passes, so there is no import cycle and no sqlalchemy import in `app/auth`

## 3. Routes and run ownership

- [x] 3.1 Add `user_id` to `Run` in `app/game/run.py`, and require it in `RunStore.get` and `update`; verify `tests/test_architecture.py` passes, so `app/game` is still pure
- [x] 3.2 Add the four schemas, `app/api/accounts.py` with the three routes and `current_user`, and the router in `app/main.py`; verify `/docs` lists the routes and shows the "Authorize" button
- [x] 3.3 Add `CurrentUser` to the three run routes and pass `user.id` on; add 401 to their documented answers; verify that starting a run without a token gives 401 and that the story list still answers
- [x] 3.4 Add the 422 handler in `app/api/errors.py` and register it in `app/main.py`; verify that a 7-character password gives 422 without the password

## 4. Tests

- [x] 4.1 Add the fast-hashing fixture to `tests/conftest.py`, move `engine` there and `at_the_same_moment` to `tests/helpers.py`; verify `tests/test_db.py` passes
- [x] 4.2 Update `tests/test_api.py` and `tests/test_run.py` for `user_id` and the `current_user` override; verify every existing test passes with its assertions unchanged
- [x] 4.3 Write the account tests in a new `tests/test_auth.py`; verify each row passes:

  | Scenario (`accounts`) | Test |
  |---|---|
  | Check 1 | A new name gives 201, the same name again gives 409, and the first account still logs in with its password |
  | Check 1, same moment | Two registrations of one name at once give one 201 and one 409, and one user |
  | Invalid username or password | Names of 2 and 21 characters, with a space, a Hebrew letter or a final newline, and passwords of 7 and 65 characters give 422 and no user; names of 3 and 20 and passwords of 8 and 64 are accepted |
  | Username in different case | `dana` is a duplicate of `Dana`; both spellings log in, and the answer says `Dana` |
  | Password of 64 Hebrew letters | It logs in; a different last letter gives 401 |
  | Spaces in a password | Login fails without the spaces and works with them |
  | Check 2 | The stored hash verifies, and the password is in no column of the record |
  | Check 3 | A wrong password gives 401 and no token, then the correct one gives a token |
  | Unknown username | Same status, body and headers as a wrong password, and one hash check runs in both cases; a name with a NUL character gives the same 401 |

- [x] 4.4 Add the token and error tests to `tests/test_auth.py`; verify each row passes:

  | Scenario (`accounts`) | Test |
  |---|---|
  | Expired token | A login 24 hours and one second ago gives 401 |
  | Token that has not expired | A login one second less than 24 hours ago works |
  | Missing or invalid token | No header, an unknown token and a `Basic` header each give 401 with `WWW-Authenticate: Bearer` |
  | Server restarts after login | The token works after the app starts again on the same database |
  | Token after logout | Logout gives 204, then the token gives 401 |
  | Logged in twice | After one logout, the other token works |
  | Logout without login | 401 |
  | Password too short | 422 names the password field, and the answer does not contain it |
  | Another field is missing | The same, for register and for login |
  | Password that is not valid text | `\ud800` in the password gives 422, not 500, and the answer has no part of it |
  | None (design.md) | A deleted user's token gives 401; a login removes that user's expired tokens and no others; the stored token is not the token itself; the real hasher uses Argon2id with 19 MiB, 2 passes and 1 thread |

- [x] 4.5 Add the run tests, with real tokens for two users; verify each row passes:

  | Scenario (`runs`) | Test |
  |---|---|
  | Check 4 | Starting without a token gives 401, and the store is empty |
  | Reading or continuing without login | Both give 401, and the owner sees the run unchanged |
  | Story list without login | 200 |
  | Another user's run in progress | Reading and choosing give the same status and body as an unknown run, and the owner sees the run unchanged |

  Check 6 is not tested here: My runs comes with #17.
- [x] 4.6 Verify that `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` pass, and write down the number of tests and the time next to the old 314 in 1.3 seconds

## 5. Check on a real server

Use a new SQLite file outside the repo through `DATABASE_URL`, and commit nothing from it. Write down the real answers for the PR.

- [x] 5.1 Run the migration, start uvicorn, and send all 10 requests of the worked example with curl; verify each status and body against design.md
- [x] 5.2 Restart the server; verify that a token from before the restart still works, and that the old run gives 404
- [x] 5.3 Look at the server's output and the database file after 5.1; verify that neither contains a password or a token as plain text

## 6. Docs

- [x] 6.1 Write `docs/adr/0009-random-tokens-in-the-database.md` (decisions 3 and 4) and add it to `docs/adr/README.md`, including the line about dates; verify the link works
- [x] 6.2 Correct ADR 0007: there is login now, but a logged-in user can still push out other players' runs; verify it no longer says "There is no login yet"
- [x] 6.3 Add accounts to `docs/how-it-works.md`: the routes, the new statuses, the Dana and Omer example, and the "Where it is" table; remove "There is no login yet" and say that the browser game needs #19; verify the example matches 5.1
- [x] 6.4 Update `docs/architecture.md`: `app/auth`, `app/api`, the login step in the diagram, the `tokens` table, and the lines that say no route uses the database; verify it no longer calls `app/auth` empty
- [x] 6.5 Update `SECURITY.md`: how passwords and tokens are stored, and that there is no limit on login attempts; verify it matches design.md
- [x] 6.6 Update `README.md` (status, and that the migration is required) and the status in `CLAUDE.md`; verify neither says that no route uses the database
- [x] 6.7 Update `docs/roadmap.md` (#16 Done, M2 at 1 of 7 issues closed, the date) and the "do not exist yet" text in `docs/intent.md`; verify the count matches the M2 table

## 7. Full check

- [x] 7.1 Verify that every new or changed scenario in the spec changes has a passing test, except Check 6 (#17), and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-register-and-login --strict` all pass

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
- Do not merge the PR alone: build #19 on a branch from this one, then merge the two one after the other.
- Before #31, run the migrations once on a real Neon branch.
