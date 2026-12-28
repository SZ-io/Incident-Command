# Design

## Context

See proposal.md for motivation and `specs/game/spec.md` for the exact behavior. `docs/mockup/screens.html` is the approved design for the look, texts and phone layout. Its CSS for both screens is already in `style.css` from #12.

`app.js` holds the flow and state, `screens.js` builds screens from data, and `api.js` sends requests. The temporary end screen is one function, `end()`, in `screens.js`. A run response already has everything the debrief needs except the starting meters. An option's effects are never sent.

## Goals / Non-Goals

**Goals:**
- Loading that works with any reply time, so #23 can use it for live runs.
- Debrief parts that take plain data, so #17 and #25 can reuse them.

**Non-Goals:**
- Code for saved runs, live runs, an AI debrief or retry buttons.
- Automated tests of JavaScript behavior.

## Files

| File | Change |
|---|---|
| `screens.js` | Add `loading()`, `debrief(run, start, message)` and `spokenResult(run)`, with the helpers `results()` and `lessons()`. `topBar()` gets the bar's name as a parameter. Delete `end()` |
| `app.js` | `start()` shows the loading screen, `showRun()` shows the debrief for a finished run, and the saved state includes `start` |
| `style.css` | Only the first comment, which says some styles are for #13 |

`meters()`, `movement()`, `chosenLine()` and `spokenState()` stay for the war room.

## Loading timing

The start request and the steps begin together. The steps are the mockup's: "opening incident file", "connecting to log feed", "reading service meters" and "preparing situation report".

| Time | Shown |
|---|---|
| 0 ms | Step 1 RUNNING, 0% |
| 450 ms | Step 2 RUNNING, 25% |
| 900 ms | Step 3 RUNNING, 50% |
| 1350 ms | Step 4 RUNNING, 75% |
| 1800 ms, or when the reply arrives if that is later | All OK, 100% |
| 300 ms after that | Turn 1 |

- A fast reply gives about 2.1 seconds. A slow one waits at 75%, up to the 15-second limit in `api.js`.
- If the request fails, the wait ends at once and the existing error handling in `start()` runs: 404 reloads the story list, anything else shows "Can't reach the server.". "Try again" then loads the saved run if there is one, otherwise the story list. It does not send the start again.
- Steps that are still running after an error only change their own removed elements, so they cannot touch the next screen.
- Loading has no buttons and `busy` is set, so clicks and keys do nothing. Turn 1 then has its usual 500 ms pause.
- The new run is saved in the tab when Turn 1 appears, not before.

## Debrief: where each part comes from

| Part | API field |
|---|---|
| Bar: "POST-INCIDENT DEBRIEF", badge, "INCIDENT CLOSED" | `mode` for the badge |
| "That choice was already counted." | None: the message after a 409 |
| Rank box and its color | `result.rank` |
| "FINAL SCORE 90 / 100" | `result.score` |
| "The average of the four results below. S from 90, A from 75, B from 60." | Fixed text |
| "The + and − show the change since the start." | Fixed text, only if `start` is known |
| Four results | `meters`; low exposure is 100 − `meters.exposure` |
| Total changes | `meters` minus `start` |
| Lessons | `result.debrief.lessons[]`: `turn` and `option` for the chip, then `title`, `text`, `lesson` |
| "YOUR PATH" | `path` |
| "Play again" | `story.id` |

`el()` skips empty values, and the number 0 is one, so results are passed as text. Otherwise a speed of 0 would be missing.

## The starting meters

The API has no field for them, but the first reply of every new run has an empty `path` and the starting meters.

- `accept()` keeps `next.meters` as `start` when `next.path` is empty. Later replies do not change it.
- `sessionStorage` holds `{run, previous, start}` instead of `{run, previous}`. A saved state without `start`, for example from before this change, gives "not known".
- `forget()` clears it with the rest.

It survives a refresh, a duplicated tab (the browser copies `sessionStorage`), and a tab that missed several choices. It is not known only when a tab never saw the start of the run. That cannot happen in normal play today, but #17 may open saved runs.

The total change is final minus start, not the sum of the three effects, because meters stop at 0 and 100. For low exposure it is `start.exposure` minus `meters.exposure`, so a plus is always an improvement.

## Accessibility

- **Loading:** focus moves to "INCOMING ALERT" and the status line says "Loading incident." once. Steps and percentages are not announced. The dots and the ▲ are hidden from screen readers.
- **Debrief:** focus moves to the score heading, or to the message if there is one. After it come the explanation, results, lessons, path and buttons.
- The rank box is before the heading, so focus skips it. The status line therefore says "Incident closed. Score 90, rank S."
- Changes keep the hidden "better" and "worse" texts from the war room.

## Decisions

All 10 were approved after the survey.

1. **A slow reply holds at 75%.** The screen never claims to be finished too early. A bar that runs to 100% and then waits was rejected.
2. **An error is shown at once.** Waiting two seconds for bad news helps nobody.
3. **A refresh during loading returns to the previous screen.** This is the simplest rule, and an unused offline run costs nothing. Saving the run when the reply arrives was rejected: it needs a second kind of saved state for two seconds of benefit.
4. **The starting meters come from the first reply.** A constant in JavaScript was rejected because it would copy a rule that belongs in Python. A new API field was rejected because the API does not change here.
5. **If the start is not known, the changes and their sentence are hidden.** No number is better than a guessed one.
6. **The movement of the third choice is not shown.** Two kinds of + and − on one screen would confuse.
7. **The line that explains the score stays.** It is in the mockup and explains the ranks. It is not the one-line summary that was dropped.
8. **A finished run that the server lost shows the lost run screen.** This follows the spec. Showing the tab's own copy was rejected, because #17 saves finished runs properly.
9. **The story ID and the live timeout are noted on #17 and #23.** Both are easy to miss later and do not belong in this change.
10. **Behavior is checked by hand, without Playwright.** ADR 0008 leaves that decision to #23.

## Worked example

Story `cicd-token-leak`, path A, A, C, starting at 95 / 10 / 50 / 50 (uptime, exposure, evidence, speed):

| Result | Start | Final | Shown | Change | Bar |
|---|---|---|---|---|---|
| Uptime | 95 | 95 | 95 | none | green |
| Low exposure | 10 raw | 0 raw | 100 | +10 | green |
| Evidence | 50 | 95 | 95 | +45 | green |
| Speed | 50 | 70 | 70 | +20 | amber |

Score: (95 + 100 + 95 + 70) / 4 = 90, rank S.

Path A, B, B ends at 100 / 60 / 65 / 25. It shows uptime 100 (+5, green), low exposure 40 (−50, amber), evidence 65 (+15, amber) and speed 25 (−25, red). Score: (100 + 40 + 65 + 25) / 4 = 57.5, rounded to 58, rank C.

## Risks / Trade-offs

- [No automated test covers the JavaScript behavior] → Each behavior has its own hand check in tasks.md.
- [Every replay waits about two seconds] → Accepted; it is part of the approved design.
- [A restart loses a finished run and its debrief] → Accepted until #17.
- [The browser gives up after 15 seconds, but an AI call may take 20 and is retried] → #23 raises the limit for live requests.
