# How it works

This page covers the parts that exist so far: the turn validator, the scoring, the offline stories, accounts, the game API and the browser screens.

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

## Accounts

A player registers, logs in and gets a token. Every request about a run must carry that token.

| Route | Send | Returns |
|---|---|---|
| `POST /api/register` | `{"username": "Dana", "password": "correct-horse"}` | 201 and the username. It does not log in |
| `POST /api/login` | The same two fields | A token, the username as typed at registration, and `expires_at` (UTC) |
| `POST /api/logout` | The token | 204, and the token stops working at once |

The token goes in a header: `Authorization: Bearer <token>`.

- **Username:** 3-20 characters: A-Z, a-z, digits and underscores. `Dana` and `dana` are the same user.
- **Password:** 8-64 characters of any kind, in any language. Spaces count, also at the start and end.
- **Token:** works for 24 hours or until logout. A server restart does not end it. Logging out on one device leaves the other devices logged in.
- A wrong password and an unknown username get the same answer.
- Another user's run looks exactly like a run that does not exist, in progress or saved.

### Example

| # | Who | Request | Answer |
|---|---|---|---|
| 1 | Dana | Registers `Dana` / `correct-horse` | 201 `{"username": "Dana"}` |
| 2 | Someone | Registers `dana` / `other-pass1` | 409 `username is taken` |
| 3 | Someone | Logs in as `dana` / `wrong-pass` | 401 `wrong username or password` |
| 4 | Dana | Logs in as `dana` / `correct-horse` | 200, a token, the username `Dana`, and an expiry 24 hours from now |
| 5 | Visitor | Starts a run without a token | 401 `not logged in` |
| 6 | Dana | Starts a run with the token | 201, run R at turn 1 |
| 7 | Omer | Registers, logs in and reads R | 404 `run not found` |
| 8 | Omer | Chooses A in R | 404 `run not found` |
| 9 | Dana | Reads R | 200, still at turn 1 |
| 10 | Dana | Logs out, then reads R | 204, then 401 `not logged in` |

## Game API

The API lets a logged-in player play an offline story from start to end. It has six routes. The story list is public, and the other five need a token:

| Route | Send | Returns |
|---|---|---|
| `GET /api/stories` | | The stories, each with its ID, title and intro |
| `POST /api/runs` | `{"story_id": "cicd-token-leak"}` | A new run at turn 1 |
| `GET /api/runs` | | The user's finished runs, newest first |
| `GET /api/runs/{run_id}` | | The run as it is now, or a saved run |
| `POST /api/runs/{run_id}/choices` | `{"turn": 1, "option": "A"}` | The run after the choice |
| `GET /api/leaderboard` | | The best run of each player, best first, at most 20 players |

`POST /api/runs`, `GET /api/runs/{run_id}` and `POST /api/runs/{run_id}/choices` return a run in the same form: its ID, mode, status, story, path, meters, `turn` and `result`. While the run is being played, `turn` holds the current turn and `result` is null. After the third choice, `turn` is null and `result` holds the score, the rank and the debrief: the lessons of the three chosen options, in turn order.

- The meter changes of an option are never sent. Lessons are sent only in the debrief.
- Exposure is sent as the raw meter, where lower is better.
- A run belongs to the user who started it. Nobody else can read or play it.
- The list has one entry for each finished run: its ID, finish time in UTC, story, mode, score, rank and path. A new user gets `[]`.
- For a saved run, the story title is null if the story was removed, and `debrief` is null if the lessons are not known. A live run has no story ID, title or debrief.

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

### Leaderboard

Each player with a finished run has one row: the run with the highest score, live or offline. If a player has that score several times, the run that finished first counts. The rows are sorted by score, and for equal scores the run that finished earlier comes first.

`you` is true on the row of the user who asks. A row never holds the path, the run ID, the user ID or the lessons, because the path would give away the best choices.

Example: Dana finished two runs, with 90 and then 58, and Omer one with 58. Dana gets:

```text
[
  {"username": "Dana", "score": 90, "rank": "S", "mode": "offline",
   "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"}, "you": true},
  {"username": "Omer", "score": 58, "rank": "C", "mode": "offline",
   "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"}, "you": false}
]
```

If nobody has finished a run, the answer is `[]`. As in My runs, a live run has no story ID or title, and a removed story has no title.

### When a request is rejected

A rejected request never changes a run. These are the answers of the account routes and the game routes:

| Status | Reason |
|---|---|
| 400 | The body is not valid UTF-8 text |
| 401 | The token is missing, unknown, expired or logged out. On login: the username or password is wrong |
| 404 | The story does not exist, or the user has no run with this ID |
| 409 | The username is taken. For a choice: the choice is not for the current turn, or the run is finished. A choice sent twice also gets this the second time |
| 422 | The username or password breaks the rules at registration, the option is not A, B or C, the turn is not 1, 2 or 3, the run ID is malformed, or a field is missing or unexpected |
| 503 | The third choice could not be saved. The run is still at turn 3, so the player can choose again |

The login is checked before the run ID and the fields. The one exception is a body that is not valid JSON: it gets 422 even without a token.

A 422 answer lists each problem with `type`, `loc` (where) and `msg`. It never repeats the value that was sent, because that could be a password.

### Where runs are kept

A run in progress is kept in the server's memory. A restart loses it, and only the newest 1,000 runs are kept. A lost run gives 404, and the player starts a new one. The reasons are in [ADR 0007](adr/0007-runs-in-memory.md).

A finished run is saved in the database, before the player sees the result. So it survives a restart, and a run never looks finished while it is missing from My runs. Each run has one record, and it never changes:

- **The save fails:** the answer is 503, and the run stays at turn 3.
- **The save works, but the reply is lost:** reading the run shows the saved result.
- **The run already has a record:** the record decides. The same option gets the saved result, and another option gets 409.

The score, rank, meters and path always come from the record. The lessons are not saved. They come from the story: the saved path is played again, and if it gives other meters than the record, or the story is gone, the lessons are left out.

The stories are loaded once, when the app starts. If any story is bad, the app does not start.

## Browser screens

Start the server, open `http://127.0.0.1:8000/` and log in or create an account. Pick a story, then make three choices with a click or the A, B and C keys. The keys also work with a Hebrew keyboard layout.

- **A choice is final.** There is no confirm step.
- After each choice, every meter shows how much it moved: green is better, red is worse. For exposure, lower is better.
- A bar is green at 75 or more, amber from 40 to 74 and red below 40. For exposure, the color uses 100 minus the meter.
- Clicks and keys are ignored for half a second after a new screen appears, so a double click counts once.
- Before turn 1 of every new run, a loading screen is shown for about two seconds. If the server is slow, it waits at 75% until the reply arrives.
- After the third choice, the debrief is shown.

### Login screen

The page opens on "Log in". It has two tabs, "Log in" and "Create account". Changing the tab keeps the username, and pressing the open tab does nothing. The name of the game stands beside the form, and above it on a phone. After registering, the player is logged in without typing anything again.

- The browser checks the username and password rules before it sends a registration. The server checks them again.
- Spaces around the username are removed. The password is never changed.
- "Show password" makes the password readable. There is no password reset.
- After a failed attempt, both fields keep their text.

| Message | Meaning |
|---|---|
| "Use 3-20 characters: A-Z, a-z, 0-9 and _." or "Use 8-64 characters." | Registration: the field breaks a rule. Nothing was sent |
| "Enter your username." or "Enter your password." | Log in: the field is empty. Nothing was sent |
| "Wrong username or password." | The login was refused. The message never says which part was wrong |
| "This username is taken. Choose another, or log in if it is yours." | Someone has this name, in any letter case |
| "The server did not accept this username or password. Check the rules." | The server found a broken rule that the browser did not |
| "Can't reach the server. Try again." | No answer within 15 seconds. A registration adds "Your account may already exist." |
| "The server had a problem. Try again." | Any other answer, for example when the database was not migrated |
| "Your account was created. Log in to continue." | The registration worked, but the login after it did not. Both fields are filled in |

### Menu and logging out

The menu is above every screen of a logged-in player: "Play", "My runs", "Leaderboard", a badge with the first letter of the username, the username and the log out button. The open page is marked. An opened saved run counts as "My runs". On a phone, only the icons and the badge are shown. The whole menu is disabled while a request is on its way.

"Play" and "Back to the game" do the same:

| The run in this tab | They show |
|---|---|
| In progress | The same turn, with the last meter movement and the "You chose" line |
| Finished | The story list. The tab forgets the run, and the result stays in My runs |
| None | The story list |

A refresh or the browser's Back button still shows the debrief, as long as neither button was pressed. If the reply to the third choice was lost, "Play" shows the debrief first, so the player always sees the result.

Logging out has no confirm step. It deletes the login and the run from the tab at once, shows "You are logged out.", and tells the server. A run in progress cannot be opened again, but finished runs stay in My runs. The address goes back to the game, so the next user starts at the story list, and the Back button shows nothing of the last user. If the server does not answer, the message becomes "You are logged out in this tab. The server could not be reached, so this login ends by itself within 24 hours."

### When a login ends

The login belongs to one browser tab. A refresh keeps it, and a new empty tab needs a new login. It ends after 24 hours, or when the player logs out in a copy of the tab. The browser notices at the next request that needs a login, and shows "Your login has ended. Log in again to continue." After a choice, it adds "That choice was not counted."

- **The same user logs in:** the same page comes back. No start or choice is repeated.
- **Another user logs in:** the last user's run is deleted from the tab. The game shows the story list, My runs shows the new user's own runs, and the leaderboard has "You" on the new user's place.

Example: Dana is in turn 2 of `cicd-token-leak` after picking A, and the login has ended. Dana picks B and gets the login screen. After logging in, Dana is in turn 2 again with path A, and can choose again. If Omer logs in instead, Omer sees the story list and nothing of Dana's run.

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

### My runs

"My runs" lists the player's finished runs, newest first, each with its rank, score, story, mode, path and finish time in the time zone of the computer. Without any, it says "You have no finished runs yet. Finish a run and it appears here."

"Open" shows a saved run: the debrief, without the + and − and without "Play again". Its only button is "Back to My runs". Looking at old runs never changes a run in progress: "Back to the game" returns to the same turn. After a finished run it opens the story list.

| The run | My runs shows | In place of the lessons |
|---|---|---|
| The story is as it was, or only its words changed | The title | The lessons, with the words of now |
| The effects on the path changed | The title | "The lessons are not shown because this story was changed or removed after the run." |
| The story was removed | The story ID | The same text |
| A live run | "Live incident" | "The debrief of a live run is not saved." |

Example: Dana finishes `cicd-token-leak` with path A, A, C on 29 Dec 2026 at 12:05 UTC. In Israel, My runs shows S, 90 / 100, "CI/CD token leak" and 29 Dec 2026, 14:05. After a server restart, "Open" still shows the same score, path and three lessons.

### Leaderboard page

The leaderboard shows the best run of each player, at most 20 players. The first three places are large, with place 1 in the middle, and the others are rows. Each place has the rank, score, username, story and mode. The player's own place has the word "You".

- As in My runs, a live run is "Live incident", and a removed story is shown by its ID.
- Without any finished run, it says "No finished runs yet. Finish one and take first place."
- Opening it never changes a run in progress.

Example: Noa has 90 and is 1st, and Dana has 58 and is 2nd. Dana finishes a run with 90. Dana's place now shows 90, but Dana is still 2nd, because Noa finished first.

### Addresses

| Address | Page |
|---|---|
| `/`, or any other hash | The game: the current run, or the story list |
| `/#my-runs` | My runs |
| `/#my-runs/<run ID>` | One saved run |
| `/#leaderboard` | The leaderboard |

Back and Forward move between these pages. If the address changes while a request is on its way, the new page appears after the reply, and a choice still counts once.

### Refresh and messages

While the player is logged in, a refresh in the same browser tab brings back the same page. In the game, that is the same run: a turn with the last meter movement, or the debrief with the total changes. A refresh during loading returns to the screen before it.

| Message | Meaning |
|---|---|
| "That choice was already counted." | The run moved on, for example in another tab. The screen shows the run as it is now |
| "This run is no longer available" | The server no longer has the run in progress, usually after a restart. The player can start again or choose a story |
| "This run is not available." | The address of a saved run that does not exist, is not finished or belongs to another user |
| "Can't reach the server." | A request failed or got no answer within 15 seconds. "Try again" loads the page of the address again, and never sends a choice twice |
| "Can't reach the server. Your choice may not have been counted." | A choice failed or got no answer, for example because the run could not be saved. "Try again" shows the run as it is now |

## Where it is

| Part | Code | Tests | Exact rules |
|---|---|---|---|
| Turn validator | `app/game/validator.py` | `tests/test_turn_validator.py` | `openspec/specs/validation/spec.md` |
| Scoring | `app/game/scoring.py` | `tests/test_scoring.py` | `openspec/specs/game/spec.md` |
| Rules of a run | `app/game/run.py` | `tests/test_run.py` | `openspec/specs/game/spec.md` |
| Offline stories | `app/stories/loader.py`, `app/stories/cicd-token-leak.json` | `tests/test_stories.py` | `openspec/specs/validation/spec.md` |
| Accounts | `app/auth`, `app/api/accounts.py`, `app/api/errors.py`, `app/db/accounts.py` | `tests/test_auth.py` | `openspec/specs/accounts/spec.md` |
| Game API | `app/api/routes.py`, `app/api/schemas.py`, `app/api/store.py` | `tests/test_api.py`; who may play: `tests/test_auth.py` | `openspec/specs/game/spec.md`, `openspec/specs/runs/spec.md` |
| Saved runs | `app/api/saved.py`, `app/db/runs.py` | `tests/test_saved_runs.py`, `tests/test_db.py` | `openspec/specs/runs/spec.md`, `openspec/specs/game/spec.md` |
| Leaderboard | `app/api/routes.py`, `app/api/saved.py`, `app/db/runs.py` | `tests/test_leaderboard.py`, `tests/test_db.py` | `openspec/specs/runs/spec.md` |
| Browser screens | `app/web/routes.py`, `app/web/static` | `tests/test_web.py` (page, files and login rules only) | `openspec/specs/game/spec.md`, `openspec/specs/accounts/spec.md`, `openspec/specs/runs/spec.md` |

The story loader uses the turn validator, and the API uses the stories, the run rules and the scoring. The validator, run rules and scoring are meant for both AI turns and offline stories.
