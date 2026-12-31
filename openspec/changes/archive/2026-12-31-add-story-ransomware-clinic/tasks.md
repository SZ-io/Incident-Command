# Tasks

Read design.md first: it holds the whole story plan, and it wins over anything remembered from a chat. Work on `feat/story-ransomware-clinic`, which already has this change, not committed. Temporary scripts and drafts stay outside the repo. Commit or push only when the user asks.

## 1. Story file

Until all 13 turns exist, the story cannot load, and an incomplete file in `app/stories` stops the app. So write the parts in a draft outside the repo, and check each turn with `validate_turn` from `app/game`.

- [x] 1.1 Write the title, the intro, Turn 1 and the three Turn 2s from design sections 1, 2 and 4; verify with a temporary script that the four turns pass the validator and that their titles, option texts and effects equal the tables
- [x] 1.2 Write the Turn 3s after A (`AA`, `AB`, `AC`); verify them with the same script
- [x] 1.3 Write the Turn 3s after B (`BA`, `BB`, `BC`); verify them with the same script, and that `BB` says how the tool was tried: only the file server is on, without the network
- [x] 1.4 Write the Turn 3s after C (`CA`, `CB`, `CC`), with `CA` copied unchanged from design section 8; verify them with the same script
- [x] 1.5 Add the field `money` with the seven paid paths, and save the complete story as `app/stories/ransomware-clinic.json`; verify that `load_stories()` returns three stories with this one last, and that the only failing test in `tests/test_stories.py` is the one that asks for its 27 results (task 4.1)

## 2. Consistency check, then stop

- [x] 2.1 Compare the file with design.md by script; verify that the ID, title, intro, 13 titles and techniques, 39 option texts and effects, 27 results with their ranks, the seven paid paths and the whole turn `CA` match
- [x] 2.2 List every name, address, domain, time and amount per branch by script; verify them against design sections 1 and 6, that amounts are written "60,000 dollars", "40,000 dollars" or "100,000 dollars", and that no currency symbol and no "Pellbrook" appears
- [x] 2.3 Read the nine routes to Turn 3 in order; verify each one against design section 3, that no situation reveals what is "not known yet", and that every lesson names what "Left open" lists
- [x] 2.4 Check the three lesson rules below the table in design section 4 by script and by reading; verify the paid options and all of `BB`, the six A paths, and the five sound choices that use last night's backup
- [x] 2.5 Compare the lessons with the CISA table in design section 7; verify that none contradicts it, and that no text helps someone to carry out an attack
- [x] 2.6 Measure every text by script; verify the limits in design section 7, and that the options of a turn differ by at most 2 words
- [x] 2.7 Give the user all 13 turns to read and **stop here**; verify they approve before group 3 starts, and repeat 2.1 to 2.6 after any fix

## 3. Medal

- [x] 3.1 Add Casebook and the fixed list of its three story IDs to `app/game/medals.py`, between Explorer and You're fired; verify in a Python session that two stories give 2 of 3, three stories earn it, and a live run does not count
- [x] 3.2 Save the drawing from design section 9 as `app/web/static/medals/stories.svg`; verify that `test_every_medal_and_picture_has_a_drawing` passes
- [x] 3.3 Change the text of Legend frame in `app/game/items.py` to "Earn the nine original medals" and leave `LEGEND_MEDALS` as it is; verify with `git diff` that nothing else in the file changed

## 4. Tests

- [x] 4.1 In `tests/test_stories.py`, add the 27 results from design section 5; verify it passes, and that it fails when one effect is changed for a moment
- [x] 4.2 In `tests/test_stories.py`, add the test that the nine harm paths never get more than B; verify it passes, and that it fails when `BCB` gets 4 more points on a meter for a moment
- [x] 4.3 In `tests/test_saved_runs.py`, add that exactly the seven paid paths are `lost`, and that `BBA` gives 79, rank C and "Rank lowered from A to C because the money was lost.", also from the saved record, in My runs and on the leaderboard; verify they pass
- [x] 4.4 In `tests/test_saved_runs.py`, add one full run of path C, A, B through the API; verify score 90, rank S, the title, the three lessons and the entry in My runs
- [x] 4.5 Add the Casebook tests to `tests/test_medals.py` and `tests/test_profile.py`; verify that each scenario of "Casebook counts offline stories" in the `profile` delta has a test
- [x] 4.6 In `tests/test_items.py`, test that Casebook does not count for Legend frame, in both directions; verify that each new scenario of "Secret frame" in the `store` delta has a test here or in `tests/test_store.py`
- [x] 4.7 Change the tests that assume nine medals or the old Legend text, as listed in design section 10; verify that `uv run pytest` passes

## 5. Docs

- [x] 5.1 Update `docs/how-it-works.md`; verify the rank counts, the paid paths and the medal table against design sections 5 and 9
- [x] 5.2 Update `docs/architecture.md`, `docs/adr/0004-live-and-offline-modes.md` and the text of `README.md`; verify with a search that no current doc still says that there are two stories
- [x] 5.3 Update `docs/roadmap.md`: #28 is Done, M3 is in progress with 1 of 9 issues closed, and #28 leaves the order of work; verify against the open issues on GitHub, where #28 closes with the merge
- [x] 5.4 Update the status in `CLAUDE.md`; verify that "story 3 is open" is gone

## 6. Browser check

Set `DATABASE_URL` to a new SQLite file outside the repo for the migration and for the server, for example `DATABASE_URL=sqlite:////tmp/<new folder>/story3.db`. A variable that is set wins over `.env`, which points to the real database, so never start either command without it. Stop only the server you started. Check everything at about 1280 and 375 pixels wide.

- [x] 6.1 Run the migration and the server on the temporary file, and register a user; verify that the user is in that file before playing
- [x] 6.2 Open the story list; verify that three stories are readable, the new one comes last, and nothing overflows
- [x] 6.3 Play BCA, BBA and CAC; verify 90 S, 79 C with "Rank lowered from A to C because the money was lost.", and 73 B without such a line, each with the right three lessons
- [x] 6.4 Finish one run of each of the other two stories; verify that the second one shows "Medal earned" with Casebook, and that the profile shows ten medals, with Casebook earned before the secret one
- [x] 6.5 Earn the nine original medals, or add runs for them to the temporary file; verify that the store shows Legend frame with "Earn the nine original medals"
- [x] 6.6 Take a new `docs/images/profile.png` and update its description in `README.md`; verify that the description matches the picture
- [x] 6.7 Stop the server and delete the temporary file; verify that `git status` shows no other new file from the check

## 7. Full check

- [x] 7.1 Once at the end, run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `openspec validate add-story-ransomware-clinic --strict` and `openspec validate --specs --strict`; verify that all pass
- [x] 7.2 Stage the changed files and run `uv run pre-commit run gitleaks`, which scans only staged changes; verify that it finds nothing

## Workflow follow-up

- Archive the change after the user's approval, so the deltas reach `openspec/specs/profile` and `openspec/specs/store`, then run `openspec validate --specs --strict`.
- The PR says "Closes #28", because this is the last part of the issue.
