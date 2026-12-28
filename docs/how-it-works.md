# How it works

This page covers the five game parts that exist so far: the turn validator, the scoring, the offline stories, the game API and the browser screens. A full offline run can be played in the browser.

## Turn validator

A turn is one step of the game: a short situation, some log lines and three options. The validator checks a turn and gives one of two answers:

- **Accepted:** the turn is returned unchanged.
- **Rejected:** the answer lists the broken rules and where each one was broken.

It never fixes a turn. The one thing it removes is a single Markdown code fence around the whole text.

### What it checks

First the format: valid JSON, all fields present, no extra fields, no blank text, whole-number meter changes, and options A, B and C in that order. If the format is wrong, it stops there. Otherwise it checks all the other rules:

| Rule | A turn passes if |
|---|---|
| Turn number | It is the turn that was expected: 1, 2 or 3 |
| Length | Title under 8 words, situation under 60, option text under 15, hint under 10, lesson under 30; 3-4 log lines of at most 160 characters |
| Log lines | Each looks like `[02:44:12] CRIT aws-iam: message` |
| IP addresses | All are in 203.0.113.x or 198.51.100.x, which are reserved for examples |
| Attack technique | It is one of the 8 allowed MITRE ATT&CK techniques |
| Meter changes | Each is from -25 to +25 |
| Trade-off | Every option improves at least one meter and worsens at least one (lower exposure is better) |
| Different options | No two options have the same text, and each pair differs by at least 10 points on some meter |

### Example

If option B improves every meter, the turn is rejected with:

```text
trade_off (options.B): worsens no meter; it must worsen at least one
```

## Scoring

Code computes the score, never the AI, so the same turns and choices always give the same result.

1. Every run starts with uptime 95, exposure 10, evidence 50 and speed 50.
2. After each choice, the option's changes are added. Every meter stays within 0-100, and anything beyond that is lost.
3. After the third choice, the score is the average of uptime, 100 minus exposure, evidence and speed. All four count equally, and halves are rounded up.
4. The rank comes from the rounded score: S from 90, A from 75, B from 60, and C below 60.

### Example

A player picks A, then C, then B:

| Step | Change (uptime / exposure / evidence / speed) | Uptime | Exposure | Evidence | Speed |
|---|---|---|---|---|---|
| Start | | 95 | 10 | 50 | 50 |
| Turn 1: A | -10 / -20 / 0 / +10 | 85 | 0 | 50 | 60 |
| Turn 2: C | 0 / -5 / +15 / -15 | 85 | 0 | 65 | 45 |
| Turn 3: B | -5 / -10 / +15 / +5 | 80 | 0 | 80 | 50 |

Exposure stops at 0 in turn 1. The average is (80 + 100 + 80 + 50) / 4 = 77.5, so the score is 78 and the rank is A.

## Offline stories

An offline story is one JSON file in `app/stories`. The file name is the story's ID: `cicd-token-leak.json` has the ID `cicd-token-leak`. It is the only story so far: a stolen build credential, with 13 turns and 27 paths.

The file has a title, a short intro and 13 turns, and nothing else:

```text
{
  "title": "CI/CD token leak",
  "intro": "A build pipeline is behaving strangely at 2 a.m.",
  "turns": {
    "":   { the first turn },
    "A":  { turn 2, after choosing A },
    "AB": { turn 3, after choosing A, then B },
    ...
  }
}
```

Each turn is stored under the choices that lead to it. So there is 1 first turn (`""`), 3 second turns (`A` to `C`) and 9 third turns (`AA` to `CC`). The story ends after the third choice.

### What the loader checks

| Rule | A story passes if |
|---|---|
| `story_format` | The file is valid JSON with a title, an intro and turns, no other fields, and no blank title or intro |
| `story_tree` | It has exactly the 13 branches |
| The turn validator rules | Every turn passes, with the turn number that fits its branch |

The loader reads every story in the folder. If any story is bad, loading fails, and the error lists the problems of all bad stories. If a file is not valid JSON, that is the only problem reported for it.

### Ranks every story must reach

Every stored story needs at least one path that ends in rank S and one that ends in rank C. The loader does not check this. A test plays all 27 paths of each story with the real scoring code, and another test makes sure that at least one story exists.

In `cicd-token-leak`, 2 paths end in S, 8 in A, 12 in B and 5 in C.

### Example

Suppose a file `broken-story.json` has no title, its option B in branch `AC` improves every meter, and its branch `CB` is missing. The error is:

```text
story_format (broken-story.title): must be text, not blank
trade_off (broken-story.turns["AC"].options.B): worsens no meter; it must worsen at least one
story_tree (broken-story.turns["CB"]): is missing
```

## Game API

The API lets a player play an offline story from start to end. It has four routes:

| Route | Send | Returns |
|---|---|---|
| `GET /api/stories` | | The stories, each with its ID, title and intro |
| `POST /api/runs` | `{"story_id": "cicd-token-leak"}` | A new run at turn 1 |
| `GET /api/runs/{run_id}` | | The run as it is now |
| `POST /api/runs/{run_id}/choices` | `{"turn": 1, "option": "A"}` | The run after the choice |

The last three return a run in the same form: its ID, mode, status, story, path, meters, `turn` and `result`. While the run is being played, `turn` holds the current turn and `result` is null. After the third choice, `turn` is null and `result` holds the score, the rank and the debrief: the lessons of the three chosen options, in turn order.

- The meter changes of an option are never sent. Lessons are sent only in the debrief.
- Exposure is sent as the raw meter, where lower is better.
- There is no login yet. Anyone who has a run's ID can read and play that run.

### Example

A player starts `cicd-token-leak` and picks A, then A, then C:

| Step | Uptime | Exposure | Evidence | Speed |
|---|---|---|---|---|
| Start | 95 | 10 | 50 | 50 |
| Turn 1: A | 90 | 20 | 70 | 60 |
| Turn 2: A | 80 | 5 | 75 | 80 |
| Turn 3: C | 95 | 0 | 95 | 70 |

The last response, with the lessons left out:

```text
{
  "id": "...",
  "mode": "offline",
  "status": "finished",
  "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"},
  "path": "AAC",
  "meters": {"uptime": 95, "exposure": 0, "evidence": 95, "speed": 70},
  "turn": null,
  "result": {"score": 90, "rank": "S", "debrief": {"lessons": [...]}}
}
```

### When a request is rejected

A rejected request never changes a run.

| Status | Reason |
|---|---|
| 404 | The story or run does not exist |
| 409 | The choice is not for the current turn, or the run is finished. A choice sent twice also gets this the second time |
| 422 | The option is not A, B or C, the turn is not 1, 2 or 3, the run ID is malformed, or a field is missing or unexpected |

### Where runs are kept

Runs are kept in the server's memory, not in the database. A restart loses them, and only the newest 1,000 are kept. A lost run gives 404, and the player starts a new one. The reasons are in [ADR 0007](adr/0007-runs-in-memory.md).

The stories are loaded once, when the app starts. If any story is bad, the app does not start.

## Browser screens

Start the server and open `http://127.0.0.1:8000/`. Pick a story, then make three choices with a click or the A, B and C keys. The keys also work with a Hebrew keyboard layout.

- **A choice is final.** There is no confirm step.
- After each choice, every meter shows how much it moved: green is better, red is worse. For exposure, lower is better.
- A bar is green at 75 or more, amber from 40 to 74 and red below 40. For exposure, the color uses 100 minus the meter.
- Clicks and keys are ignored for half a second after a new screen appears, so a double click counts once.
- Before turn 1 of every new run, a loading screen is shown for about two seconds. If the server is slow, it waits at 75% until the reply arrives.
- After the third choice, the debrief is shown.

### Example

In `cicd-token-leak`, a player picks A in turn 1:

| Meter | Before | After | Shown | Bar |
|---|---|---|---|---|
| Uptime | 95 | 90 | −5 red | green |
| Exposure | 10 | 20 | +10 red | green |
| Evidence | 50 | 70 | +20 green | amber |
| Speed | 50 | 60 | +10 green | amber |

The screen also shows "You chose A: Isolate runner 07 but keep it switched on for evidence" and turn 2.

### Debrief

The debrief shows the rank, the score, four results, the lesson of each choice, and the path. All four results are "higher is better", so exposure is shown as "Low exposure": 100 minus the meter. The + and − show the total change since the start of the run, not the last choice.

Path A, A, C in `cicd-token-leak` gives score 90, rank S:

| Result | Start | Final | Shown | Change | Bar |
|---|---|---|---|---|---|
| Uptime | 95 | 95 | 95 | none | green |
| Low exposure | 10 (meter) | 0 (meter) | 100 | +10 | green |
| Evidence | 50 | 95 | 95 | +45 | green |
| Speed | 50 | 70 | 70 | +20 | amber |

The page remembers the starting meters from the first reply of the run. If a tab does not know them, the debrief leaves out the changes.

### Refresh and messages

A refresh in the same browser tab brings back the same run: a turn with the last meter movement, or the debrief with the total changes. A refresh during loading returns to the screen before it.

| Message | Meaning |
|---|---|
| "That choice was already counted." | The run moved on, for example in another tab. The screen shows the run as it is now |
| "This run is no longer available" | The server no longer has the run, usually after a restart. The player can start again or choose a story |
| "Can't reach the server." | A request failed or got no answer within 15 seconds. "Try again" loads the run or the story list, and never sends a choice twice |

## Where it is

| Part | Code | Tests | Exact rules |
|---|---|---|---|
| Turn validator | `app/game/validator.py` | `tests/test_turn_validator.py` | `openspec/specs/validation/spec.md` |
| Scoring | `app/game/scoring.py` | `tests/test_scoring.py` | `openspec/specs/game/spec.md` |
| Rules of a run | `app/game/run.py` | `tests/test_run.py` | `openspec/specs/game/spec.md` |
| Offline stories | `app/stories/loader.py`, `app/stories/cicd-token-leak.json` | `tests/test_stories.py` | `openspec/specs/validation/spec.md` |
| Game API | `app/api/routes.py`, `app/api/schemas.py`, `app/api/store.py` | `tests/test_api.py` | `openspec/specs/game/spec.md` |
| Browser screens | `app/web/routes.py`, `app/web/static` | `tests/test_web.py` (page and files only) | `openspec/specs/game/spec.md` |

The story loader uses the turn validator, and the API uses the stories, the run rules and the scoring. The validator, run rules and scoring are meant for both AI turns and offline stories.
