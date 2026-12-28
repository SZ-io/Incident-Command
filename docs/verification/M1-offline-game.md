# M1 Offline game: verification

Checked on 2026-12-28, on `main` at `456638a`. The docs changes for #14 and #15 came after it and change no code.

## Delivered

| PR | Issue | What | Merged |
|---|---|---|---|
| [#38](https://github.com/SZ-io/Incident-Command/pull/38) | #7 | Turn format and validator | 2026-12-23 |
| [#40](https://github.com/SZ-io/Incident-Command/pull/40) | #39 | Roadmap and docs skeleton | 2026-12-23 |
| [#41](https://github.com/SZ-io/Incident-Command/pull/41) | #8 | Meters, score and rank | 2026-12-23 |
| [#42](https://github.com/SZ-io/Incident-Command/pull/42) | #9 | Story format and loader | 2026-12-23 |
| [#43](https://github.com/SZ-io/Incident-Command/pull/43) | #10 | First offline story, `cicd-token-leak` | 2026-12-23 |
| [#44](https://github.com/SZ-io/Incident-Command/pull/44) | #11 | Game API, with runs in memory | 2026-12-23 |
| [#47](https://github.com/SZ-io/Incident-Command/pull/47) | #12 | War room UI | 2026-12-28 |
| [#50](https://github.com/SZ-io/Incident-Command/pull/50) | #13 | Loading and debrief screens | 2026-12-28 |
| The PR that adds this file | #14, #15 | M1 docs, README screenshots, this file | merge date: see PR |

## Checks run locally

All on a fresh clone of `main` (macOS, Python 3.12), with no `.env` and no API key. The clone was deleted afterwards.

| Check | Result |
|---|---|
| Setup commands from `README.md` | All work; the migration ran on SQLite, and `/health` and `/` returned 200 |
| `uv run pytest` | 314 passed, 3 warnings |
| `uv run ruff check .` and `uv run ruff format --check .` | Clean |
| `openspec validate --specs --strict` (OpenSpec 2.2.0) | 5 passed |
| gitleaks 8.30.1 over the full git history | No leaks found |

One of the warnings says that Alembic cannot compare the unique username index on SQLite, so `test_migrations_match_the_models` does not cover that index.

## Checks in the browser

Played in headless Chrome 159 with an empty profile, by a script that sends real mouse and key events. The Claude browser extension was not connected, so it was not used.

| Check | Result |
|---|---|
| Path A, A, C with clicks | Score 90, rank S; uptime 95, low exposure 100, evidence 95, speed 70 |
| Path A, B, B with keys | Score 58, rank C; uptime 100, low exposure 40, evidence 65, speed 25 |
| Loading screen before turn 1 | Shown in both runs |
| Refresh on the debrief | Same score, rank, results and path, in both runs |
| Server restart in turn 1, then a choice | "This run is no longer available"; "Start a new run" opens turn 1 with the starting meters |
| Requests and errors | Requests only to the local server. No errors, except the expected 404 after the restart |

## CI on GitHub

[The run on `main` at `456638a`](https://github.com/SZ-io/Incident-Command/actions/runs/52329736920) passed: `test`, `secrets` and `specs`.

## "Done" checks

The 12 checks are scenarios in `openspec/specs/`. M1 proves three fully and one partly.

| Check | Proven | Tests |
|---|---|---|
| 8: same path, same score | Fully | `test_check_8_same_path_same_score` (`tests/test_scoring.py`), `test_check_8_same_path_same_result` (`tests/test_api.py`) |
| 9: bad AI turns are rejected | Fully, for the validator. No AI turns exist until M3 | `test_check_9_bad_ai_turns`, 6 cases (`tests/test_turn_validator.py`) |
| 10: offline run without a key | Partly: the run finishes with score, rank and debrief. Login and saving with mode offline come in M2 | `test_check_10_a_a_c_without_a_key`, `test_debrief_follows_the_path` (`tests/test_api.py`) |
| 12: stored stories are valid | Fully, for the one stored story | `test_check_12_every_stored_story_loads` (`tests/test_stories.py`) |

Checks 1-7 belong to M2 and check 11 to M3.

## Open

- A server restart loses every run, because runs live in memory ([ADR 0007](../adr/0007-runs-in-memory.md)).
- There is no login yet, and finished runs are not saved (M2).
- VoiceOver was not run.
- The behavior of the screens is checked by hand or by script, not in CI.
- The tests run on SQLite only, not on Postgres.
- There is one offline story; the spec asks for 2-3 (#28).
