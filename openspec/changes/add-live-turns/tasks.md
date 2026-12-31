# Tasks

Read design.md first: it holds the tested code, the numbers and the reasons. Work on `feat/live-turns`, which already has this change, not committed. Two sessions: groups 1 to 4, then groups 5 to 11. Temporary scripts and databases stay outside the repo. Never start the app or a migration without `DATABASE_URL` set to a temporary database, because `.env` points to the real one. No task makes a real AI call, except 10.4, which needs the user's approval first. Commit or push only when the user asks.

**First half: the client and the prompt. Nothing changes for players.**

## 1. Validator

- [x] 1.1 Add the character limits of the design to `app/game/validator.py`, and change the test of the longest turn; verify with a test at and one above each limit, and that all three stories load
- [x] 1.2 Reject joined addresses and addresses in words; verify with every example of the spec, accepted and rejected, and that no text of the three stories is rejected
- [x] 1.3 Add T1566 Phishing and change the test of the list; verify that T1566 passes and T1566.002 fails
- [x] 1.4 Export the rules and limits from `app/game`, and update the table of rules in `docs/how-it-works.md` and the number of techniques in `docs/how-it-works.md` and `docs/intent.md`; verify with `uv run pytest tests/test_turn_validator.py tests/test_stories.py tests/test_architecture.py`

## 2. OpenRouter client

- [x] 2.1 Move httpx from the development tools to the app with uv; verify that `uv sync --locked` works and that no other version changed in `uv.lock`
- [x] 2.2 In `tests/conftest.py`, set `OPENROUTER_API_KEY` to empty before any app code, and add the guard against real connections; verify with a test that opens one through a real client, whose hidden error is still noticed, and that the Postgres tests still run
- [x] 2.3 Write `load_settings()` with `Settings`; verify that a missing, empty and malformed key give None and one warning without the key, that the default model is used for an empty setting, and that `repr` hides the key
- [x] 2.4 Write `AIClient`, `Answer` and `AIError`; verify the body of the request, a good answer, the time limit, a cancelled call, and that no redirect or proxy is used
- [x] 2.5 Test every row of the error table in design decision 1; verify kind, `can_retry`, status and `retry_after`, and that for each one the key and the prompt are not in the text, `repr`, traceback with local values, `__context__`, `__cause__` or the log at DEBUG
- [x] 2.6 Write `app/llm/__main__.py`, the manual command; verify with a pretend client that it prints model, time, tokens and cost or the kind of error, and that it stops before any request if `CI` is set

## 3. Prompt

- [x] 3.1 Write `app/prompts/turns.py` from appendix A; verify that the rule texts have the keys of the validator's rules, that every limit, technique and setting is in the prompt, and that the temperature is from 0.3 to 0.5
- [x] 3.2 Test the prompts of Turn 1, 2 and 3 and of a retry; verify the scenarios of "Constrained prompt" and "What the prompt asks for", and that at most 10 errors of at most 200 characters are added
- [x] 3.3 Test the themes; verify that the lists cover every setting and technique, that no company or incident is that of a stored story, that a fixed random source gives a fixed theme, and that no run has the same letter three times
- [x] 3.4 Test the schema; verify that its fields are those of `Turn`, and that all 39 stored turns fit it

## 4. Docs and check of the first half

- [x] 4.1 Write `docs/adr/0013-openrouter-client.md` and add it to `docs/adr/README.md`; add `OPENROUTER_MODEL` with the price limit to `.env.example`; verify both against the code
- [x] 4.2 Update the packages in `docs/architecture.md`, the key in `SECURITY.md`, #21 and #22 in `docs/roadmap.md`, and the status and commands in `CLAUDE.md`; verify that no doc says yet that live runs can be played
- [x] 4.3 Run `uv run pytest`, `sh scripts/test_postgres.sh`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-live-turns --strict`; verify that all pass, so this half could be committed

**Second half: live turns, prefetch and the page.**

## 5. Background writing

- [ ] 5.1 Add `Run.waiting`, and write `app/api/live.py` from appendix B; verify with a pretend client in the server's own loop, without real waiting, that a turn is written, retried once with the broken rules, and fails after the second attempt
- [ ] 5.2 Test the errors: one that can't be fixed makes one call, a busy service leads to the pause of the design, a bug and the 60 seconds end in `failed`; verify also that the log has the names of the rules and no text of the AI
- [ ] 5.3 Test `Places`: never more than 12 calls, a needed draft first, and both races of design decision 6; verify that each race test fails when its protection is taken out for a moment
- [ ] 5.4 Create the client and the `Writer` in the lifespan of `app/main.py`, close them at the end, and set up the log; verify that the app starts without a key, that running calls are cancelled at the end, and that the line with model, time, tokens and cost is really shown by uvicorn

## 6. Routes

- [ ] 6.1 Keep `LiveRun` with its run in `RunStore`; verify that a dropped run stops its calls, and that a new offline run can drop a live one
- [ ] 6.2 Add `GET /api/live`, `mode` in the start request, the two statuses and `failure`; verify the scenarios of "When live mode is offered", and that the answers of an offline run differ only in `failure: null`
- [ ] 6.3 Let reading and choosing take over a ready turn; verify the scenarios of "Live turns" and "Turns are written in the background", with eight reads at the same moment
- [ ] 6.4 Add `POST /api/runs/{id}/retry`; verify the scenarios of "Retry" and "Errors that a retry cannot fix", two presses at the same moment, another user's run, an offline run and a finished run
- [ ] 6.5 Save a live run without a story and build its debrief; verify the record on SQLite and Postgres, the lessons, no lowered rank, and points, medals, My runs and the leaderboard
- [ ] 6.6 Test that no answer before the last choice has an effect, a lesson, the letter of the sound option or a sign of the other versions; verify it for every status

## 7. Prefetch

- [ ] 7.1 Test every scenario of "Prefetch" and "Prepared turns do not pile up", with the three answers in each order; verify the exact number of calls: 7 in a normal run and 32 in the worst
- [ ] 7.2 Test the rule of ADR 0012 with 20 calls that never answer and 40 offline requests; verify that all 15 places and every run's lock are free, and that all 40 succeed

## 8. Page

- [ ] 8.1 Add the live card, `GET /api/live` and the live start to `api.js`, `app.js` and `screens.js`; verify with `tests/test_web.py`, and in the browser in 10.2
- [ ] 8.2 Add the loading, waiting and failed states with the texts of the design, and `watch()`; verify that no script writes HTML, and in the browser in 10.2
- [ ] 8.3 Change the places that expect a story or a turn, as listed in design decision 8; verify that a live run survives a reload in every status, and that offline runs behave as before

## 9. Docs

- [ ] 9.1 Write `docs/adr/0014-live-turns-in-the-background.md`, and update ADR 0003, 0004, 0007 and 0012 where they say what is not built; verify that ADR 0012 says why no short login check was needed
- [ ] 9.2 Add the picture of the call flow to `docs/architecture.md`, and the routes, statuses, limits, texts and cost to `docs/how-it-works.md`; verify every number and text against the code
- [ ] 9.3 Update the README (key, model, $5 cap, the manual command, and that live mode isn't ready for a public server until #26) and `SECURITY.md`; verify that a new reader can set it up with these steps alone
- [ ] 9.4 Update `CLAUDE.md` and `docs/roadmap.md` with the new order: #21 to #24, then #25 + #26 + #63, then #27 and #29; verify the numbers of closed issues

## 10. Browser check

Use a temporary database and a script outside the repo that starts the app with a pretend AI. Stop only the servers you started.

- [ ] 10.1 Write the script: answers after a chosen time, fails or breaks a rule on demand, and uses turns with `<script>alert(1)</script>` in every text; verify that it needs no key and no network
- [ ] 10.2 At about 1280 and 360 pixels wide, play a run with ready turns, one with slow turns, and one with failures up to 0 tries left; verify every state against the specs, also by keyboard and with reduced motion
- [ ] 10.3 Try a double click, two tabs, a reload in each state, Back and the menu while waiting, a login that ends, and a restart; verify that no choice is counted twice, no script runs, and the console has no error
- [ ] 10.4 Ask the user first: with the real key and the $5 cap set, run `uv run python -m app.llm` once and play one live run; verify the log lines and the cost, and note how many turns were rejected
- [ ] 10.5 Delete the temporary files; verify that `git status` shows no other new file from the checks

## 11. Full check

- [ ] 11.1 Once at the end, run `uv run pytest`, `sh scripts/test_postgres.sh`, `uv run ruff check .`, `uv run ruff format --check .`, `openspec validate add-live-turns --strict` and `openspec validate --specs --strict`; verify that all pass
- [ ] 11.2 Stage the changed files and run `uv run pre-commit run gitleaks`, which scans only staged changes; verify that it finds nothing

## Workflow follow-up

- Archive the change after the user's approval, so the deltas reach `openspec/specs`, then run `openspec validate --specs --strict`.
- The PR closes #21, #22, #23 and #24.
