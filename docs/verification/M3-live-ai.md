# M3 Live AI: verification

**Not complete.** This file covers only the live turns (#21 to #24), checked on 2026-12-31 on branch `feat/live-turns`. #29 completes it after #25, #26, #27 and #63.

## Delivered

| PR | Issue | What | Merged |
|---|---|---|---|
| The PR that adds this file | #21, #22, #23, #24 | OpenRouter client, prompt, live turns with retry, prefetch | merge date: see PR |

## Real AI runs

All with the default model `deepseek/deepseek-v4.1-flash`, in the real app and page, played by a script in headless Chrome on a temporary database. The prompt was changed between the rounds, so the rounds are not one measurement. #27 makes one, with 30 turns.

| Round | Accepted | Finished | Known cost |
|---|---|---|---|
| 1: one run | 1 of 14 attempts, and that one was a second attempt. Every rejection was only about too many words | No, it ended in Turn 2 | $0.0060 |
| 2: three runs, after new word limits and a new prompt | 13 of 17 turns on the first attempt, 4 on the retry | All three | $0.0166 |
| 3: one ransomware run, after better rules for the writing | 5 of 7 turns on the first attempt, 2 not at all | No, it ended in Turn 3 | $0.0119 |
| 4: three runs (ransomware, mining on build servers, open cloud folder), after a better retry | 17 of 21 turns on the first attempt, 2 on the retry, 2 not at all | All three | $0.0137 |

- **Round 3:** one turn had an option that improved no meter. The AI got that turn back with each retry and repeated the fault in all 8 attempts, also after all 3 presses of "Try again". Now a retry says which numbers to change, and a press asks for a new turn. No press was needed in round 4, so with the real AI this part is not tried. It has tests.
- **Round 4:** the 2 failed turns were prepared turns that the player did not choose. In both, a hint had 13 words instead of at most 12, and the retry did not shorten it.
- **17 of 21 is 81%.** The goal of #27 is 27 of 30 on the first attempt, 90%.
- **Time:** in round 2 a finished call took 3.0 seconds on average, from 1.0 to 6.5. With at least 7 seconds of reading, every next turn that did not fail was ready at the choice.
- **Secrets:** no key, prompt, idea of a mistake, sound letter, effect or lesson was in an answer before the end of a run or in the server log, in rounds 2 to 4.
- **Pages:** My runs, an opened live run, the profile and the leaderboard showed the finished runs correctly.
- The owner of the project also played live runs by hand, and found the first version of the writing too weak and the current one good.

## Checks run locally

| Check | Result |
|---|---|
| `uv run pytest` | 1160 passed |
| `sh scripts/test_postgres.sh` (Postgres 18) | 420 passed |
| `uv run ruff check .` and `uv run ruff format --check .` | Clean |
| `openspec validate --all --strict` | 10 passed |

The waiting, failed and "not available" states of the page were checked with a pretend AI, at 1280 and 360 px.

## "Done" check

Check 9, bad AI turns are rejected, now also holds for real AI turns: `test_check_9_bad_ai_turns` (`tests/test_turn_validator.py`) and the rejections above.

## Open

- **Mistakes are sometimes too cheap:** in round 4, two of three runs reached rank S with one mistake. Decided: rank S needs three good choices, and a run with one mistake gets A at best. #27 plans how.
- The effects of the sound option are nearly always the same (#27).
- A retry does not always shorten a text that is one word too long (#27).
- Writing slips: a title that hints at the options, a lesson that adds an action, unexplained words such as "firewall", and times that don't fit the story (#27).
- No AI debrief (#25). No limit for each player, so live mode is not for a public server (#26).
- The errors of the AI service come from its documentation. No real one has been seen yet.
