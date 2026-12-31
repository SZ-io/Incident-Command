# M2 Accounts and data: verification

Checked on 2026-12-30, on the code of branch `fix/review-1`: `main` at `e2607eb` plus the fixes of review 1. Only docs changed after the checks.

## Delivered

| PR | Issue | What | Merged |
|---|---|---|---|
| [#52](https://github.com/SZ-io/Incident-Command/pull/52) | #16 | Register and login, login tokens, runs that belong to a user | 2026-12-29 |
| [#53](https://github.com/SZ-io/Incident-Command/pull/53) | #19 | Login screen | 2026-12-29 |
| [#54](https://github.com/SZ-io/Incident-Command/pull/54) | #17 | Saved runs and My runs | 2026-12-29 |
| [#55](https://github.com/SZ-io/Incident-Command/pull/55) | #18 | Leaderboard, menu and login look | 2026-12-29 |
| [#56](https://github.com/SZ-io/Incident-Command/pull/56) | #48 | Medals, profile and pictures | 2026-12-29 |
| [#57](https://github.com/SZ-io/Incident-Command/pull/57) | #49 | Points, store, frames and secrets | 2026-12-30 |
| The PR that adds this file | #20 | Fixes of review 1, this file | merge date: see PR |

## Review 1

Part 1 covered the changes of M2 (`7c9b912..e2607eb`). Part 2 covered the M1 code that M2 left unchanged: the turn rules, scoring, runs, stories, and the M1 parts of the API and the UI.

| # | Part | Finding | Result |
|---|---|---|---|
| 1 | M2 | After an update, a browser could run old JavaScript, because `/` and `/static` sent no `Cache-Control` | Fixed |
| 2 | M2 | When the database failed during registration, the username and the password hash were written to the server log | Fixed |
| 3 | M2 | About 70 requests at once with a slow database stop the whole server for 30 seconds | Moved to M4 (#30) |
| 4 | M2 | A 300 MB JSON body, sent without a login, raised the memory from 116 MB to 1.37 GB | Moved to M4 (#30) |
| 5 | M2 | No automated test runs on Postgres | Moved to M4 (#30) |
| 6 | M1 | The validator accepted half of a surrogate pair (a broken emoji). The choice was counted, but this answer and every later one for the run was a 500 | Fixed |
| 7 | M1 | The validator accepted a text or log message of invisible characters only, and two options with the same text if one had an invisible character | Fixed |
| 8 | M1 | The validator accepted forbidden addresses with an invisible character, full-width digits or other dots, and IPv6 after a label, such as `src:2001:db8::1` | Fixed |
| 9 | M1 | The validator accepts a title that is one word of a million characters, because only words are counted | Open: needs a new rule in the validation spec, decided in the plan of #22 |
| 10 | M1 | The validator accepts addresses written with other separators, such as `ip-10-0-3-17` or `185 dot 220 dot 101 dot 44` | Open: the spec must say which forms count, decided in the plan of #22 |

Findings 1, 2 and 6-8 have tests that fail without the fix ([bug report](../bug-report.md)). Findings 6-10 cannot reach a player now, because the only turns are those of the stored story.

The scoring had no findings: all 27 paths of the story, played through the API, gave the same meters, score and rank as a separate calculation from the story file.

## Checks run locally

All in a fresh copy of the branch (macOS, Python 3.12), with no `.env` and no API key.

| Check | Result |
|---|---|
| Setup commands from `CLAUDE.md`, without the pre-commit hook | All work; the migrations ran on SQLite, and `/health` returned 200 |
| `uv run pytest` | 604 passed, 216 warnings |
| `uv run ruff check .` and `uv run ruff format --check .` | Clean |
| `openspec validate --specs --strict` (OpenSpec 2.2.0, as in CI) | 7 passed |
| gitleaks 8.30.1 over the full git history, and over the changed `app` and `tests` | No leaks found |

**Postgres 17:** run by hand in part 1 of the review, on `e2607eb`, not repeated after the fixes. The seven database and API test files passed, except four tests that read SQLite's own schema table.

## Checks in the browser

Played in headless Chrome 159 with empty profiles, by a script that sends real mouse and key events, at widths of 1280 and 360 px. Every check passed at both widths.

| Check | Result |
|---|---|
| Register | Logs in and opens the story list |
| Path A, A, C with clicks | Score 90, rank S, +90 points |
| Path A, B, B with keys, as the second user | Score 58, rank C |
| Refresh | Turn 2 keeps the meter movement and the "You chose" line; the debrief and an opened saved run stay the same |
| Log out during a run | "You are logged out.", nothing left in `sessionStorage`, and the old token gets 401 |
| Switch user | The second user starts at the story list, has no runs, and gets "This run is not available" for the first user's saved run |
| My runs | Lists the run; the opened run shows score 90 and three lessons |
| Profile and upload | A medal and a ready-made picture can be chosen; an uploaded PNG is shown at 256 px; a false PNG is refused by the page and the old picture stays |
| Leaderboard | Best score first, with the medal, the upload and later the bought picture and frame |
| Buying | The first press only asks, the second buys: 90 points become 70. The picture and the frame can be used |
| Lost reply to a purchase | "The server did not answer in time, but you own Neon frame."; charged once, also after a refresh |
| Unchanged files | After a reload, all 17 files from `/static` got a 304 |
| Changed file | After a change to `style.css` on the server, a normal reload used the new file |
| Width | No screen that was opened scrolls sideways |
| Requests and errors | Requests only to the local server. No errors, except the lost reply and the 404 for the other user's run |

## "Done" checks

The 12 checks are scenarios in `openspec/specs/`. Checks 1-7 and 10 are new in M2; 8, 9 and 12 still pass; 11 belongs to M3.

| Check | Tests |
|---|---|
| 1: new and duplicate usernames | `test_check_1_register_and_duplicate`, `test_check_1_two_registrations_at_the_same_moment` (`tests/test_auth.py`) |
| 2: passwords are hashed | `test_check_2_password_is_stored_as_a_hash` (`tests/test_auth.py`) |
| 3: wrong and correct passwords | `test_check_3_wrong_then_correct_password` (`tests/test_auth.py`) |
| 4: starting without login | `test_check_4_start_without_login` (`tests/test_auth.py`) |
| 5: one complete record | `test_check_5_one_complete_record`, `test_check_5_last_choice_sent_twice`, `test_check_5_last_choice_twice_at_the_same_moment` (`tests/test_saved_runs.py`) |
| 6: my runs | `test_check_6_my_runs_shows_only_my_own`, `test_check_6_another_users_saved_run_looks_unknown`, `test_check_6_my_runs_without_login` (`tests/test_saved_runs.py`) |
| 7: leaderboard order | `test_check_7_leaderboard_order` (`tests/test_leaderboard.py`) |
| 8: same path, same score | `test_check_8_same_path_same_score` (`tests/test_scoring.py`), `test_check_8_same_path_same_result` (`tests/test_api.py`) |
| 9: bad AI turns are rejected | `test_check_9_bad_ai_turns`, 6 cases (`tests/test_turn_validator.py`). No AI turns exist until M3 |
| 10: offline run without a key | `test_check_10_a_a_c_without_a_key` (`tests/test_api.py`), `test_check_10_offline_run_is_saved_without_a_key` (`tests/test_saved_runs.py`) |
| 12: stored stories are valid | `test_check_12_every_stored_story_loads` (`tests/test_stories.py`), for the one stored story |

## CI on GitHub

PR #57 was merged before its checks ran, because GitHub gave the jobs no runner on 2026-12-30. The same checks passed locally, as listed above.

The [CI run of this PR](https://github.com/SZ-io/Incident-Command/actions/runs/52814250612) (#58), on commit `d136095`, is green: `test`, `secrets` and `specs` passed.

## Open

- About 70 requests at once with a slow database stop the server for 30 seconds, because requests hold a database connection while they wait for a thread (finding 3). Fix idea: at most 40 requests at once.
- A huge request body fills the memory, also without a login (finding 4). Fix idea: refuse large bodies before reading them, also when no length is sent.
- No automated test runs on Postgres (finding 5). Fix idea: a CI job with the database tests on Postgres, and an update of [ADR 0002](../adr/0002-neon-and-sqlite.md).
- The validator has no limit on characters and accepts some hidden forms of addresses (findings 9 and 10). Both are decided in the plan of #22, before live turns.
- A server restart loses every run in progress ([ADR 0007](../adr/0007-runs-in-memory.md)).
- There is no limit on login attempts.
- Nobody checks what an uploaded picture shows.
- The behavior of the screens is checked by hand or by script, not in CI.
- There is one offline story; the spec asks for 2-3 (#28).
