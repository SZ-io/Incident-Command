# Tasks

Read design.md first: it holds the whole story plan, and it wins over anything remembered from a chat. Work on `feat/story-mailbox-takeover`, which already has this change, not committed. Temporary scripts stay outside the repo. Commit or push only when the user asks.

## 1. Story file

Until all 13 turns exist, the story cannot load, and an incomplete file in `app/stories` stops the app. So write the parts in a draft outside the repo, and check each turn with `validate_turn` from `app/game`.

- [x] 1.1 Write the title, the intro, Turn 1 and the three Turn 2s from design sections 1, 2 and 4; verify with a temporary script that the four turns pass the validator and that their titles, option texts and effects equal the tables
- [x] 1.2 Write the Turn 3s after A (`AA`, `AB`, `AC`); verify them with the same script
- [x] 1.3 Write the Turn 3s after B (`BA`, `BB`, `BC`), with `BA` copied unchanged from design section 8; verify them with the same script
- [x] 1.4 Write the Turn 3s after C (`CA`, `CB`, `CC`), and save the complete story as `app/stories/mailbox-takeover.json`; verify that `load_stories()` returns both stories and that `uv run pytest tests/test_stories.py` passes

## 2. Consistency check

- [x] 2.1 Compare the file with design.md by script; verify that the ID, title, intro, 13 titles and techniques, 39 option texts and effects, 27 results and the whole turn `BA` match
- [x] 2.2 List every name, address, domain, time and amount per branch by script; verify them against design sections 1 and 6, that every amount of the payment is written "48,000 dollars", and that no other currency, no currency symbol and no old supplier name appears
- [x] 2.3 Read the nine routes to Turn 3 in order; verify each one against design section 3, and that every lesson names what "Left open" lists and says clearly when the money is lost or may be lost, above all in `BAA`
- [x] 2.4 Measure every text by script; verify the limits in design section 7, and that the options of a turn differ by at most 2 words
- [x] 2.5 Give the user all 13 turns to read; verify they approve, and repeat 2.1 to 2.4 after any fix

## 2b. Rank cap for lost money

Added after the user read the 13 turns, see design section 5.

- [x] 2b.1 Add the optional `money` field to the loader, the cap and its reason line to `app/game`, save the capped rank, and show the line in the debrief; verify that story 1 and all scores are unchanged
- [x] 2b.2 Test the cap: all 11 paths through the API with score, rank and line, also from the saved record, the other 16 paths without a line, the cap rules, and a bad `money` field

## 3. Tests

- [x] 3.1 In `tests/test_stories.py`, add the fixed score and rank of all 27 paths of both stories, where a stored story without a list fails; verify it passes, and that it fails when one effect is changed for a moment
- [x] 3.2 Add the test that the same letter three times never gives more than B; verify it passes for both stories, and that it fails when one story is unbalanced for a moment
- [x] 3.3 Add the test that no option is at least as good as another of its turn on all four meters; verify it passes for both stories, and that it fails for a turn with such an option
- [x] 3.4 Add one run of `mailbox-takeover` through the API; verify the debrief has the three chosen lessons, and My runs shows "Mailbox takeover"
- [x] 3.5 In `tests/test_medals.py`, run the test that every medal can be earned for each stored story; verify it passes for both

## 4. Docs

- [x] 4.1 Update `docs/how-it-works.md`: two stories, the rank counts of both and the two new rules; verify the counts against design section 5
- [x] 4.2 Update `docs/architecture.md`, `README.md` and `docs/adr/0004-live-and-offline-modes.md`; verify with a search that no current doc still says there is one story
- [x] 4.3 Update `docs/roadmap.md`: #28 "Story 2 done, story 3 open", M3 still 0 of 9 closed, and the new order from design section 10; verify against the open issues on GitHub
- [x] 4.4 Update the status in `CLAUDE.md`: M2 is done, M3 is next, two stories; verify that "M2 is in progress" is gone

## 5. Browser check

Set `DATABASE_URL` to a new SQLite file outside the repo for the migration and for the server, for example `DATABASE_URL=sqlite:////tmp/<new folder>/story2.db`. A variable that is set wins over `.env`, which points to the real database, so never start either command without it. Stop only the server you started.

- [x] 5.1 Run the migration and the server on the temporary file, and register a user; verify that the user is in that file before playing
- [x] 5.2 Open the story list at about 1280 and 375 pixels wide; verify that both stories are readable, story 1 comes first, and nothing overflows
- [x] 5.3 Play BAB, BAA and ABB, with at least one of them at phone width; verify 90 S, 74 C (lowered from B, with the line that says why) and 53 C, that each debrief has the right three lessons, and that BAA and ABB say that the money is lost
- [x] 5.4 Open My runs, one saved run and the leaderboard at both widths; verify the title "Mailbox takeover", the paths in My runs, and one leaderboard row with 90
- [x] 5.5 Stop the server and delete the temporary file; verify that `git status` shows no new file from the check

## 6. Full check

- [x] 6.1 Once at the end, run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `openspec validate add-story-mailbox-takeover --strict` and `openspec validate --specs --strict`; verify that all pass
- [x] 6.2 Stage the changed files and run `uv run pre-commit run gitleaks`, which scans only staged changes; verify that it finds nothing

## Workflow follow-up

- Archive the change after the user's approval, so the delta reaches `openspec/specs/validation`, then run `openspec validate --specs --strict`.
- The PR says "Part of #28", not "Closes #28". Story 3 gets its own change and session.
