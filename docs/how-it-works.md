# How it works

This page covers the parts that exist so far: the turn validator, the scoring, the offline stories, accounts, the limits on requests, the game API, live runs, medals, the profile, points and the store, the story map, and the browser screens.

## Turn validator

A turn is one step of the game: a short situation, some log lines and three options. The validator checks a turn and gives one of two answers:

- **Accepted:** the turn is returned unchanged.
- **Rejected:** the answer lists the broken rules and where each one was broken.

It never fixes a turn. The one thing it removes is a single Markdown code fence around the whole text.

### What it checks

First the format: valid JSON, all fields present, no extra fields, no blank text (a text of invisible characters is blank), no half of a surrogate pair, whole-number meter changes, and options A, B and C in that order. If the format is wrong, it stops there. Otherwise it checks all the other rules:

| Rule | A turn passes if |
|---|---|
| Turn number | It is the turn that was expected: 1, 2 or 3 |
| Length | Title under 8 words, situation under 60, option text at most 18, hint at most 12, lesson at most 40. In characters: title at most 60, situation 400, option text 110, hint 70, lesson 220. 3-4 log lines of at most 140 characters |
| Log lines | Each looks like `[02:44:12] CRIT aws-iam: message` |
| IP addresses | All are in 203.0.113.x or 198.51.100.x, which are reserved for examples. Invisible characters, other digits and other dots do not hide an address. Four numbers joined in a name, such as `ip-10-0-3-17`, and an address in words, such as "185 dot 220", are rejected too, even for an allowed address |
| Attack technique | It is one of the 9 allowed MITRE ATT&CK techniques |
| Meter changes | Each is from -25 to +25 |
| Trade-off | Every option improves at least one meter and worsens at least one (lower exposure is better) |
| Different options | No two options have the same text, and each pair differs by at least 10 points on some meter |

### Example

If option B improves every meter, the turn is rejected with:

```text
trade_off (options.B): worsens no meter; it must worsen at least one
```

If the lesson of option B has 43 words, the answer has the count and the limit:

```text
length_limits (options.B.lesson): 43 words, at most 40
```

The word limits leave some room, because an AI can't count words exactly. The character limits protect the screen.

## Scoring

Code computes the score, never the AI, so the same turns and choices always give the same result.

1. Every run starts with uptime 95, exposure 10, evidence 50 and speed 50.
2. After each choice, the option's changes are added. Every meter stays within 0-100, and anything beyond that is lost.
3. After the third choice, the score is the average of uptime, 100 minus exposure, evidence and speed. All four count equally, and halves are rounded up.
4. The rank comes from the rounded score: S from 90, A from 75, B from 60, and C below 60.
5. If money is lost on the path, the rank is at most C. If it may be lost, the rank is at most B. The score stays as it is. Only offline stories have such paths ([Lost money](#lost-money)).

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

An offline story is one JSON file in `app/stories`. The file name is the story's ID: `cicd-token-leak.json` has the ID `cicd-token-leak`. There are three stories, each with 13 turns and 27 paths:

| ID | Title | About |
|---|---|---|
| `cicd-token-leak` | CI/CD token leak | A stolen build credential |
| `mailbox-takeover` | Mailbox takeover | An intruder in an accounting mailbox who wants a supplier payment of 48,000 dollars |
| `ransomware-clinic` | Ransomware at the clinic | Locked files at a clinic, and criminals who want 60,000 dollars |

The file has a title, a short intro and 13 turns. Only the field `money` is optional, and nothing else is allowed:

```text
{
  "title": "CI/CD token leak",
  "intro": "A build pipeline is behaving strangely at 2 a.m.",
  "money": { "BAA": "lost", "CCB": "at_risk" },
  "turns": {
    "":   { the first turn },
    "A":  { turn 2, after choosing A },
    "AB": { turn 3, after choosing A, then B },
    ...
  }
}
```

Each turn is stored under the choices that lead to it. So there is 1 first turn (`""`), 3 second turns (`A` to `C`) and 9 third turns (`AA` to `CC`). The story ends after the third choice.

### Lost money

`money` lists the full paths on which money is lost (`lost`) or may be lost (`at_risk`). It caps the rank, so that a good average does not hide the loss. The score, the points and the meters do not change. The turns know nothing about it, so an AI turn can never set a cap.

`mailbox-takeover` has 11 such paths, `ransomware-clinic` has the 7 on which the ransom is paid, and `cicd-token-leak` has none:

| Story | The money | Best rank | Paths |
|---|---|---|---|
| `mailbox-takeover` | Lost | C | `AAA`, `ABB`, `ACA`, `BAA`, `BBC`, `BCA`, `BCB`, `CCA` |
| `mailbox-takeover` | May be lost | B | `AAC`, `CCB`, `CCC` |
| `ransomware-clinic` | Lost | C | `AAA`, `ACC`, `BBA`, `BBB`, `BBC`, `CAA`, `CBA` |

If the cap lowers the rank, the debrief says why:

| Story | Path | Score | Rank from the score | Rank | Line in the debrief |
|---|---|---|---|---|---|
| `mailbox-takeover` | `BAA` | 74 | B | C | "Rank lowered from B to C because the money was lost." |
| `mailbox-takeover` | `CCB` | 75 | A | B | "Rank lowered from A to B because the money may be lost." |
| `mailbox-takeover` | `ABB` | 53 | C | C | none |
| `ransomware-clinic` | `BBA` | 79 | A | C | "Rank lowered from A to C because the money was lost." |

The capped rank is the one that is saved, so My runs, the leaderboard, the medals and The boss use it.

### What the loader checks

| Rule | A story passes if |
|---|---|
| `story_format` | The file is valid JSON with a title, an intro and turns, no other fields except `money`, and no blank title or intro. `money` holds only full paths with `lost` or `at_risk` |
| `story_tree` | It has exactly the 13 branches |
| The turn validator rules | Every turn passes, with the turn number that fits its branch |

The loader reads every story in the folder. If any story is bad, loading fails, and the error lists the problems of all bad stories. If a file is not valid JSON, that is the only problem reported for it.

### Balance rules

Every stored story must also follow these rules. The loader does not check them, but tests do, with the real scoring code:

- At least one path ends in rank S and at least one in rank C.
- Always choosing the same letter never gives more than rank B.
- In every turn, no option is at least as good as another one on all four meters.

A test also fixes the score and rank of all 27 paths of each story, so a new story needs its own list there. Another test keeps nine paths of `ransomware-clinic` at rank B or C: they do serious harm without losing money, for example by not telling the patients.

| Story | S | A | B | C |
|---|---|---|---|---|
| `cicd-token-leak` | 2 | 8 | 12 | 5 |
| `mailbox-takeover` | 2 | 7 | 10 | 8 |
| `ransomware-clinic` | 2 | 6 | 9 | 10 |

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
| `POST /api/login` | The same two fields | A token, the username as typed at registration, the picture or null, the frame or null, and `expires_at` (UTC) |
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

## Limits on requests

These hold for every route, before anything else is checked:

| Limit | Value | Answer |
|---|---|---|
| Body of a request | 16 KB (16,384 bytes) | 413 `the request is larger than 16 KB` |
| Body of a picture upload | 300 KB (307,200 bytes) | 413 `the picture is larger than 300 KB` |
| Requests that use the database at once | 15. Others wait up to 5 seconds | 503 `the server is busy`, with the header `Retry-After: 5` |

Both answers mean that nothing was changed. The page, its files, the story list, `GET /api/live` and `GET /health` do not use the database, so they answer also when all 15 places are taken.

A request is checked in this order: its size, valid JSON, a free database place, the login, and then the run ID and the fields. The size comes first, so a huge request is refused without a login.

- **Too large:** someone sends a login with a password of 20,000 characters. The answer is 413 `the request is larger than 16 KB`, and the login screen shows "Wrong username or password."
- **Busy:** 70 players open the store at the same moment. If each query takes 0.1 seconds, all of them get it within about 2 seconds. If each takes 0.5 seconds, 45 get it and 25 get 503 after about 5 seconds.

The reasons are in [ADR 0012](adr/0012-limits-on-requests.md).

## Game API

The API lets a logged-in player play a run from start to end. It has nine routes. The story list and `GET /api/live` are public, and the other seven need a token:

| Route | Send | Returns |
|---|---|---|
| `GET /api/stories` | | The stories, each with its ID, title and intro |
| `GET /api/live` | | `{"available": true}` if live runs are offered |
| `POST /api/runs` | `{"story_id": "cicd-token-leak"}`, or `{"mode": "live"}` | A new run: at turn 1, or a [live](#live-runs) one without a turn yet |
| `GET /api/runs` | | The user's finished runs, newest first |
| `GET /api/runs/{run_id}` | | The run as it is now, or a saved run |
| `POST /api/runs/{run_id}/choices` | `{"turn": 1, "option": "A"}` | The run after the choice |
| `POST /api/runs/{run_id}/retry` | `{"turn": 2}` | A live run whose failed turn is written again |
| `GET /api/leaderboard` | | The best run of each player, best first, at most 20 players |
| `GET /api/story-map` | | What the user has reached in each offline story ([Story map](#story-map)) |

`POST /api/runs`, `GET /api/runs/{run_id}` and the two routes below it return a run in the same form: its ID, mode, status, story, path, meters, `turn`, `result` and `failure`, which is null except in a live run. While the run is being played, `turn` holds the current turn and `result` is null. After the third choice, `turn` is null and `result` holds the score, the rank, `rank_note` (why the rank was [lowered](#lost-money), or null), the [points](#points-and-the-store) that this run earned, the [medals](#medals) that it was the first to earn, the secrets that it unlocked, `unlocks` (the [rare ones](#rare-unlocks), only in this one answer), and the debrief: the lessons of the three chosen options, in turn order.

- The meter changes of an option are never sent. Lessons are sent only in the debrief.
- Exposure is sent as the raw meter, where lower is better.
- A run belongs to the user who started it. Nobody else can read or play it.
- The list has one entry for each finished run: its ID, finish time in UTC, story, mode, score, rank and path. A new user gets `[]`.
- For a saved run, the story title is null if the story was removed, and `debrief` is null if the lessons are not known. A saved live run has no story ID, title or debrief.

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
  "result": {"score": 90, "rank": "S", "rank_note": null, "points": 90,
             "medals": [...], "secrets": [], "unlocks": [...],
             "debrief": {"lessons": [...]}},
  "failure": null
}
```

### Live runs

In a live run, an AI writes each turn from the earlier turns, the choices and the meters. Code picks the company, the incident, and for each turn which letter is the sound option and the ideas of the two mistakes. The ideas fit the kind of incident, and each belongs to a family that comes at most once in a run. So shutting down, wiping, restoring or rebuilding everything is offered in at most one turn, and so is watching or waiting. Code also validates each turn and computes the score, as for a story. Live runs are offered only if the server has a usable `OPENROUTER_API_KEY`. No request waits for the AI, so a run has two more statuses:

| Status | Meaning | `turn` | `failure` |
|---|---|---|---|
| `writing` | The next turn is being written | null | null |
| `playing` | A turn waits for a choice | the turn | null |
| `failed` | The next turn could not be written | null | `{"can_retry": true, "retries_left": 3}` |
| `finished` | As for a story | null | null |

- **Prepared turns:** when the player gets Turn 1 or 2, the next turn is written for A, B and C at the same time. After the choice, only that version is used, and the other two are cancelled. No answer says anything about them.
- **Automatic retry:** a turn that fails or breaks a rule is written once more. After a broken rule, the prompt names it, with the real count if a text was too long, and holds the rejected turn, so that the AI corrects only the fault. If the AI service is busy or has a problem, the retry waits as long as the service asks, or 2 seconds, and at most 5.
- **"Try again":** at most 3 presses for each turn, each with its own automatic retry. The path and the meters are kept. The AI gets the faults of the last attempt, but writes a new turn.
- **Errors that a retry can't fix:** a wrong key, no credit left, an unsuitable model or a refusal. `can_retry` is then false. The reason is only in the server's log.

| Limit | Value |
|---|---|
| One AI call | 20 seconds |
| One turn, with both attempts and every wait | 60 seconds |
| AI calls at once on the server | 12. A turn that a player waits for goes first |
| Prepared turns of one run | 3 |

**Cost:** a normal run makes 7 calls and costs about 0.2 cents at the listed price of the default model, at most about 1 cent at the [price limit](adr/0013-openrouter-client.md). The worst run, in which almost everything fails, makes 32 calls and costs at most about 11 cents. These costs are worked out from prices and sizes. Three complete real runs on 2026-12-31 cost 0.3 to 0.8 cents each, plus a little for cancelled calls.

**Real runs so far:** in the first one, the validator rejected 13 of 14 turns because of a few words too many, and the run could not be finished. After that, the word limits and the prompt were changed. In the next three runs, 13 of 17 turns were accepted on the first attempt and the other 4 on the automatic retry, and all three runs were finished. After a second change of the prompt, one run ended because the AI repeated the same fault in every attempt. The retry was corrected, and in the next three runs, all finished, 17 of 21 turns were accepted on the first attempt, 2 on the retry, and 2 not at all, which the player did not choose. #27 measures it with 30 turns. Details: [M3 verification](verification/M3-live-ai.md).

Example: Dana starts a live run.

| Step | Answer | AI calls so far |
|---|---|---|
| `POST /api/runs` with `{"mode": "live"}` | 201, `writing` | 1 |
| Reads the run each second | `writing`, and after some seconds `playing` with Turn 1 | 4: Turn 2 for A, B and C has started |
| Chooses B after a minute | `playing` with Turn 2, at once | 7: Turn 3 for BA, BB and BC has started |
| Chooses C after two seconds | `writing`, with the new meters | 7: BA and BB are cancelled |
| Reads the run each second | `playing` with Turn 3 | 7 |
| Chooses A | `finished`, with the score and three lessons | 7 |

The AI doesn't write a debrief yet (#25). A live run ends with the lessons of the three chosen options, and they are not saved.

### Leaderboard

Each player with a finished run has one row: the run with the highest score, live or offline. If a player has that score several times, the run that finished first counts. The rows are sorted by score, and for equal scores the run that finished earlier comes first.

`you` is true on the row of the user who asks. `picture`, `frame` and `medal` are the player's picture, frame and displayed medal, or null; an uploaded picture is sent only as its address. A row never holds the path, the run ID, the user ID or the lessons, because the path would give away the best choices.

Example: Dana finished two runs, with 90 and then 58, uses the picture Robot in Neon frame and displays Good call. Omer finished one with 58 and chose nothing. Dana gets:

```text
[
  {"username": "Dana", "score": 90, "rank": "S", "mode": "offline",
   "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"}, "you": true,
   "picture": {"id": "robot", "name": "Robot", "url": "/static/pictures/robot.svg"},
   "frame": {"id": "neon-frame", "name": "Neon frame"},
   "medal": {"id": "good", "name": "Good call", "url": "/static/medals/good.svg"}},
  {"username": "Omer", "score": 58, "rank": "C", "mode": "offline",
   "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"}, "you": false,
   "picture": null, "frame": null, "medal": null}
]
```

If nobody has finished a run, the answer is `[]`. As in My runs, a live run has no story ID or title, and a removed story has no title.

### Story map

Each offline story has 27 endings, one for each path. The map holds only what the user has reached in finished offline runs, and is worked out from them each time:

- **An ending** has its path, the text of its last option, and the score and rank of the saved run. If the same path was saved with different results, the newest run counts.
- **A situation** is one of the two steps before an ending. It has its path, its title, and the text of the option that leads there.
- **Everything else is left out**, without an empty entry or a count. The page draws 27 tiles for each story and puts "?" on the rest by itself.

Titles and options are those of the story as it is now. A live run and a run of a removed story are not on the map.

Example: Dana has finished only `cicd-token-leak`, with path A, A, C. The answer, with the two other stories left out:

```text
{"stories": [
  {"id": "cicd-token-leak", "title": "CI/CD token leak",
   "situations": [
     {"path": "A", "option": "Isolate runner 07 but keep it switched on for evidence",
      "title": "The intruder is reading your backups"},
     {"path": "AA", "option": "Revoke the role's active sessions and pause all pipelines",
      "title": "A stolen key logs in"}],
   "endings": [
     {"path": "AAC", "option": "Save logs, replace copied keys, block the package, then reopen pipelines gradually",
      "score": 90, "rank": "S"}]},
  ...
]}
```

### When a request is rejected

A rejected request never changes a run. These are the answers of the account routes and the game routes. Those of the profile are in [Profile API](#profile-api), and those of the store in [Points and the store](#points-and-the-store):

| Status | Reason |
|---|---|
| 400 | The body is not valid UTF-8 text |
| 401 | The token is missing, unknown, expired or logged out. On login: the username or password is wrong |
| 404 | The story does not exist, or the user has no run with this ID |
| 409 | The username is taken. For a choice: the choice is not for the current turn, the turn is not written yet, or the run is finished. A choice sent twice also gets this the second time. For a retry: the turn has not failed, no press is left, or a retry cannot help |
| 413 | The request is [too large](#limits-on-requests) |
| 422 | The username or password breaks the rules at registration, the option is not A, B or C, the turn is not 1, 2 or 3, the run ID is malformed, a live run has a story or an offline one has none, or a field is missing or unexpected |
| 503 | The third choice could not be saved: the run is still at turn 3, so the player can choose again. Or the [server is busy](#limits-on-requests), and nothing was changed. For a live run: `live mode is not available`, because the server has no usable key |

The login is checked before the run ID and the fields. Two things come before it: a body that is too large gets 413, and one that is not valid JSON gets 422, both even without a token.

A 422 answer lists each problem with `type`, `loc` (where) and `msg`. It never repeats the value that was sent, because that could be a password.

### Where runs are kept

A run in progress is kept in the server's memory. A restart loses it, and only the newest 1,000 runs are kept. A lost run gives 404, and the player starts a new one. The AI calls of a dropped live run are cancelled. The reasons are in [ADR 0007](adr/0007-runs-in-memory.md).

A finished run is saved in the database, before the player sees the result. So it survives a restart, and a run never looks finished while it is missing from My runs. Each run has one record, and it never changes:

- **The save fails:** the answer is 503, and the run stays at turn 3.
- **The save works, but the reply is lost:** reading the run shows the saved result.
- **The run already has a record:** the record decides. The same option gets the saved result, and another option gets 409.

The score, rank, meters and path always come from the record. The lessons are not saved. They come from the story: the saved path is played again, and if it gives other meters than the record, or the story is gone, the lessons are left out.

The stories are loaded once, when the app starts. If any story is bad, the app does not start.

## Medals

A medal is earned by a finished run and stays earned. Code works the medals out from the user's saved runs each time they are needed, so runs from before the medals existed count, and nothing about them is stored. The AI never awards one.

| Medal | Rule | Not yet | Earned |
|---|---|---|---|
| First response | Finish your first run | No finished run | Any result |
| Good call | Finish with rank A or S | Score 74, rank B | Score 75, rank A |
| Perfect command | Finish with rank S | Score 89, rank A | Score 90, rank S |
| Always online | End with uptime 95 or more | Uptime 94 | Uptime 95 |
| Evidence keeper | End with evidence 95 or more | Evidence 94 | Evidence 95 |
| Locked down | End with exposure 0 | Exposure 1 | Exposure 0 |
| Rapid response | End with speed 90 or more | Speed 89 | Speed 90 |
| Explorer | Finish 10 different paths | 9 paths | 10 paths |
| Casebook | Finish all three offline stories | 2 stories | 3 stories |
| You're fired (secret) | Finish with rank C | Score 60, rank B | Score 59, rank C |

- The meters are the final ones, and exposure is the raw meter.
- The rank is the final one, after the cap for [lost money](#lost-money). So score 74 can also earn You're fired, and score 75 may not earn Good call.
- **Explorer** counts each path of each offline story once. The same letters in two stories are two paths. A live run does not count for Explorer or Casebook, but counts for every other medal.
- **Casebook** counts `cicd-token-leak`, `mailbox-takeover` and `ransomware-clinic` once each, with any path and rank. A story that is added later does not change it.
- **A medal belongs to the first run that completed its rule.** Only the result of that run lists it in `medals`, also when the run is opened later.
- **The secret medal** is sent as "???" with "A secret. Find it yourself." until the user has earned it, also when another player displays it on the leaderboard.

Example: a player's first three runs of `cicd-token-leak`.

| Run | Result | Medals in the result |
|---|---|---|
| A, A, C | 90, rank S; uptime 95, exposure 0, evidence 95, speed 70 | First response, Good call, Perfect command, Always online, Evidence keeper, Locked down |
| A, A, B | 83, rank A | Rapid response |
| A, B, B | 58, rank C | You're fired |

After them, Explorer shows 3 of 10 and Casebook 1 of 3.

A new medal is one entry in `MEDALS` in `app/game/medals.py`, and one drawing in `app/web/static/medals`.

## Profile API

Each route needs a token and reaches only the profile of that user. The last one is public.

| Route | Send | Returns |
|---|---|---|
| `GET /api/profile` | | The profile |
| `PUT /api/profile/medal` | `{"medal": "good"}`, or null for none | The profile |
| `PUT /api/profile/picture` | `{"picture": "robot"}`, `"upload"`, or null for none | The profile |
| `PUT /api/profile/upload` | The picture itself as the body | The profile. The upload replaces the last one and is used at once |
| `DELETE /api/profile/upload` | | The profile, also if there was no upload |
| `GET /api/pictures/{key}` | No token | The uploaded picture |

The profile holds the username, the number of finished runs, the best score (null without runs), the displayed medal, the picture, the frame, all medals with their rules, and the pictures this user can choose: eight ready-made ones, the bought ones, the secret one if it is unlocked, and the upload if there is one.

- Only an earned medal can be displayed.
- Choosing another picture keeps the upload. Removing the upload clears the picture only if the upload was in use.
- An upload is at most 300 KB (307,200 bytes), and its first bytes must be those of a PNG, JPEG or WebP file. The `Content-Type` of the request is not used.
- Each upload gets a new random address, and the last address stops working. The reasons for a public address are in [ADR 0010](adr/0010-public-addresses-for-uploaded-pictures.md).

A rejected request changes nothing:

| Status | `detail` | Reason |
|---|---|---|
| 401 | `not logged in` | As for the other routes. It comes before the check of an upload's type, but after its size |
| 404 | `picture not found` | No upload has this address, or not any more |
| 409 | `you have not earned this medal` | Also for a medal that does not exist, so the answer gives nothing away |
| 409 | `you cannot choose this picture` | The picture does not exist, was not bought or is a locked secret, or there is no upload |
| 413 | `the picture is larger than 300 KB` | Also without a login. The server stops reading there |
| 413 | `the request is larger than 16 KB` | For every route but the upload |
| 415 | `the picture must be PNG, JPEG or WebP` | Also for an empty upload |
| 422 | A list, as above | The field is missing, has another type, or there is an extra field |
| 503 | `the server is busy` | No [database place](#limits-on-requests) got free within 5 seconds |

## Points and the store

A finished run earns points, and the store sells pictures and frames for them. Code works the points out from the saved runs each time they are needed, so runs from before the store count, and nothing about them is stored.

- **A live run** earns its score.
- **An offline run** earns only what its score adds to the player's best earlier score in the same story.
- **The balance** is all points minus the prices that were paid.

Example: `cicd-token-leak`, four times.

| Run | Score | Best before | Points | All points |
|---|---|---|---|---|
| 1 | 58 | none | 58 | 58 |
| 2 | 83 | 58 | 25 | 83 |
| 3 | 70 | 83 | 0 | 83 |
| 4 | 90 | 83 | 7 | 90 |

### Items

| Pictures | | Frames | |
|---|---|---|---|
| Night coffee | 20 | Neon frame | 50 |
| Terminal | 30 | Gold frame | 150 |
| Bug, Phishing | 40 | Red alert frame | 100 |
| Stolen key, Firewall | 60 | Glitch frame | 200 |
| Siren | 80 | | |
| Radar | 90 | | |
| Shield, Malware | 120 | | |
| Server on fire | 200 | | |
| Rubber duck | 250 | | |

An item is bought once and stays owned. There are no refunds. A player uses one frame or none, around any picture or the first letter.

A new item is one entry in `ITEMS` in `app/game/items.py`, and one drawing in `app/web/static/pictures` or one style in `style.css`.

### The two secrets

They are not for sale. Finished runs unlock them, also runs from before the store.

| Secret | Rule | Not yet | Unlocked |
|---|---|---|---|
| The boss (picture) | Get fired in 3 different ways: rank C on 3 different paths | A, B, B and B, A, B and again A, B, B | A, B, B and B, A, B and C, C, C |
| Legend frame | Earn the nine original medals: all except Casebook | 8 of the nine, with or without Casebook | All nine |

- As for Explorer, the same letters in two stories are two paths. Each live run with rank C counts as different.
- A medal that is added later does not change the rule of Legend frame.
- Until a user has unlocked a secret, the server sends that user only "???" and whether it is a picture or a frame. If another player uses it, the leaderboard shows it with the name "???".

### Store API

Each route needs a token and reaches only the store of that user.

| Route | Send | Returns |
|---|---|---|
| `GET /api/store` | | The store: the balance, the picture and frame in use, the 16 items and the two secrets |
| `POST /api/store/purchases` | `{"item": "bug"}` | 201 and the store |
| `PUT /api/store/picture` | `{"picture": "bug"}`, or null for none | The store. The same as the profile route, except for the answer |
| `PUT /api/store/frame` | `{"frame": "neon-frame"}`, or null for none | The store |

Each item has its price, `missing` (how many points are missing, or 0), `owned` and `used`.

A rejected request changes nothing:

| Status | `detail` | Reason |
|---|---|---|
| 401 | `not logged in` | As for the other routes |
| 404 | `no such item` | Also for the two secrets |
| 409 | `you already own this item` | |
| 409 | `not enough points` | |
| 409 | `you cannot choose this picture` | It does not exist, was not bought or is a locked secret |
| 409 | `you cannot use this frame` | The same for frames |
| 413 | `the request is larger than 16 KB` | |
| 422 | A list, as above | A field is missing, has another type, or there is an extra field, such as a price |
| 503 | `the server is busy` | No [database place](#limits-on-requests) got free within 5 seconds. Nothing was bought |
| 503 | `could not save the purchase` | The database had a problem. The store shows whether the item was bought |

Example: Dana finished one run with 90 points.

| # | Request | Answer | Balance |
|---|---|---|---|
| 1 | Buy `shield` for 120 | 409 `not enough points`; `missing` is 30 | 90 |
| 2 | Buy `radar` for 90 | 201 | 0 |
| 3 | Buy `radar` again | 409 `you already own this item` | 0 |
| 4 | Buy `night-coffee` for 20 | 409 `not enough points`; `missing` is 20 | 0 |
| 5 | Use the picture `radar` | 200 | 0 |
| 6 | Use the frame `gold-frame` | 409 `you cannot use this frame` | 0 |

Two purchases of one user at the same moment are handled one after the other. With 90 points, Stolen key and Firewall for 60 each: one is bought, the other gets `not enough points`, and 30 points are left. The reasons are in [ADR 0011](adr/0011-points-and-purchases.md).

## Browser screens

Start the server, open `http://127.0.0.1:8000/` and log in or create an account. Pick a story, then make three choices with a click or the A, B and C keys. The keys also work with a Hebrew keyboard layout.

- **A choice is final.** There is no confirm step.
- After each choice, every meter shows how much it moved: green is better, red is worse. For exposure, lower is better.
- A bar is green at 75 or more, amber from 40 to 74 and red below 40. For exposure, the color uses 100 minus the meter.
- Clicks and keys are ignored for half a second after a new screen appears, so a double click counts once.
- Before turn 1 of every new run, a loading screen is shown for about two seconds. If the server is slow, it waits at 75% until the reply arrives. In a live run, it waits there until Turn 1 is written.
- After the third choice, the debrief is shown.

### A live run

If live runs are offered, the first entry of the list is "Live incident" with the badge LIVE AI and "Start live incident". The game is the same, and the badge stays LIVE AI.

- **Waiting:** if the next turn is not ready after a choice, the screen shows the new meters, "You chose" and "Writing the next turn", without options. The page asks the server every second. The menu works, and leaving the page or a refresh does not end the run.
- **After a failure:** one of these, in place of the situation:

| Text | Buttons |
|---|---|
| "The AI could not write this turn. Your path and meters are kept. 3 tries left." | "Try again" |
| "The AI could not write this turn, and no tries are left." | "Start a new live run", "Choose a story" |
| "Live mode isn't available right now. Trying again won't help." | "Choose a story" |

The game never changes to an offline story by itself. "Play again" after a live run starts a new live run.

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
| "Wrong username or password." | The login was refused, also because it was too large. The message never says which part was wrong |
| "This username is taken. Choose another, or log in if it is yours." | Someone has this name, in any letter case |
| "The server did not accept this username or password. Check the rules." | The server found a broken rule that the browser did not |
| "Can't reach the server. Try again." | No answer within 15 seconds. A registration adds "Your account may already exist." |
| "The server had a problem. Try again." | Any other answer, for example when the server is busy or the database was not migrated |
| "Your account was created. Log in to continue." | The registration worked, but the login after it did not. Both fields are filled in |

### Menu and logging out

The menu is above every screen of a logged-in player: "Play", "My runs", "Leaderboard", "Profile", "Store", a badge with the player's picture in its frame, or the first letter of the username, the username, "Mute sounds" and the log out button. The open page is marked. An opened saved run and the story map count as "My runs". On a narrow screen the pages are icons without words, and on a phone the username is left out too. While a request is on its way, only "Mute sounds" works.

"Play" and "Back to the game" do the same:

| The run in this tab | They show |
|---|---|
| In progress | The same turn, with the last meter movement and the "You chose" line |
| Finished | The story list. The tab forgets the run, and the result stays in My runs |
| None | The story list |

A refresh or the browser's Back button still shows the debrief, as long as neither button was pressed. If the reply to the third choice was lost, "Play" shows the debrief first, so the player always sees the result.

Logging out has no confirm step. It deletes the login, the picture, the frame and the run from the tab at once, shows "You are logged out.", and tells the server. A run in progress cannot be opened again, but finished runs stay in My runs. The address goes back to the game, so the next user starts at the story list, and the Back button shows nothing of the last user. If the server does not answer, the message becomes "You are logged out in this tab. The server could not be reached, so this login ends by itself within 24 hours."

### When a login ends

The login belongs to one browser tab. A refresh keeps it, and a new empty tab needs a new login. It ends after 24 hours, or when the player logs out in a copy of the tab. The browser notices at the next request that needs a login, and shows "Your login has ended. Log in again to continue." After a choice, it adds "That choice was not counted."

- **The same user logs in:** the same page comes back. No start, choice or purchase is repeated.
- **Another user logs in:** the last user's run is deleted from the tab. The game shows the story list, My runs, the profile and the store show the new user's own, and the leaderboard has "You" on the new user's place.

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

If the rank was lowered because money was lost or may be lost, one line under the score [says why](#lost-money).

Under the score stands what the run added to the balance, such as "+90 points", also when it is "+0 points". If the run unlocked a secret, "Secret unlocked" and its name stand after the medals.

If the run was the first to earn a medal, "Medal earned" and its name stand under the score, also after a refresh and when the run is opened from My runs.

Path A, A, C in `cicd-token-leak` gives score 90, rank S:

| Result | Start | Final | Shown | Change | Bar |
|---|---|---|---|---|---|
| Uptime | 95 | 95 | 95 | none | green |
| Low exposure | 10 (meter) | 0 (meter) | 100 | +10 | green |
| Evidence | 50 | 95 | 95 | +45 | green |
| Speed | 50 | 70 | 70 | +20 | amber |

The page remembers the starting meters from the first reply of the run. If a tab does not know them, the debrief leaves out the changes.

### Rare unlocks

Five unlocks get an animation of 3.4 seconds over the debrief, each with its own sound: Perfect command, Casebook, You're fired, The boss and Legend frame. Two in one run play one after another, in this order.

- **It plays once,** right after the choice that brought it. The server sends `unlocks` only in that answer, so a refresh or an opened saved run plays nothing. If the answer is lost, so is the animation, but the debrief still shows the medal.
- **Skipping:** a click or Escape ends the current one, after its first half second. Tab ends them all.
- **With reduced motion,** a still card with the same picture, name and rule is shown for the same time.
- The page files hold no name and no rule of a secret. They come with the unlock.

Example: Dana's third story ends with the first rank C. Casebook plays first and then You're fired.

### Sounds

Sounds are on from the start, but quiet. The browser makes them by code, and only after the first click or key press.

| Moment | Sound |
|---|---|
| The loading screen of a new run | Two low notes |
| A choice | One short tick |
| The debrief of a run that has just earned a medal, but nothing rare | Two soft notes |
| A rare unlock | Its own sound. With reduced motion, one calm note |

"Mute sounds" turns them all off, also one that is playing. This browser remembers it, in a new tab and for the next user too. Pressing it again plays the tick once. The values of all sounds stand in one table, `SOUNDS` in `app/web/static/effects.js`.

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

### Story map page

"Story map" on the story list and on My runs opens the map. It has one button for each story, "N / 27 endings", the number of endings of each rank, and a tree: a letter for each situation, the rank on a found ending, and "?" on the rest. A press on a point opens a small window:

| The point | The window shows |
|---|---|
| A found ending | "Rank S, score 90" and the three options that lead there |
| A situation that was reached | Its title and the options that lead there |
| Anything else | "Not found yet" and "Play again and choose differently." |

The lines from the start to a found point light up. A click outside, Escape, "×" or a second press closes the window.

### Leaderboard page

The leaderboard shows the best run of each player, at most 20 players. The first three places are large, with place 1 in the middle, and the others are rows. Each place has the rank, score, username, story and mode. The player's own place has the word "You". Beside each name stand the player's picture, or the first letter, in its frame, and the displayed medal, if there is one. A secret picture or frame of another player has the name "???" until you have unlocked it yourself.

- As in My runs, a live run is "Live incident", and a removed story is shown by its ID.
- Without any finished run, it says "No finished runs yet. Finish one and take first place."
- Opening it never changes a run in progress.

Example: Noa has 90 and is 1st, and Dana has 58 and is 2nd. Dana finishes a run with 90. Dana's place now shows 90, but Dana is still 2nd, because Noa finished first.

### Profile page

The profile shows the picture in its frame, the username, the displayed medal, the number of finished runs, the best score and the number of earned medals. Below them are all medals, and then the pictures.

- **Medals:** one press on an earned medal displays it on the leaderboard, and a second press displays none. Medals that are not earned are grey. Explorer shows its progress, such as "Finish 10 different paths: 4 of 10", and so does Casebook.
- **Pictures:** one press chooses a picture, and a second press goes back to the first letter of the username. Bought and unlocked pictures stand after the eight ready-made ones. An uploaded picture is one more choice, until it is replaced or removed with "Remove my upload".
- The chosen medal and picture have a green border and a check mark. The menu follows once the server has accepted the change.
- **Uploading:** the browser takes a PNG, JPEG or WebP file of up to 10 MB, cuts out the centered square, scales it to 256 by 256 pixels and sends only that. A phone photo is turned upright, and its notes, such as the location, are not sent.
- A picture that cannot be loaded is replaced by the first letter.
- Opening the profile never changes a run in progress.

| Message | Meaning |
|---|---|
| "Choose a PNG, JPEG or WebP picture." | Another kind of file. Nothing was sent |
| "This file is larger than 10 MB. Choose a smaller one." | Nothing was sent |
| "This picture can't be read. Choose another one." | The file is damaged, or only its name says that it is a picture. Nothing was sent |
| "The server did not accept this picture. Choose another one." | The server found another type of file |
| "This picture is too large. Choose a smaller one." | The server found the picture larger than 300 KB. The page makes every picture smaller first, so this should hardly ever be seen |
| "Can't reach the server." | "Try again" loads the profile as it is now, and does not repeat the change |

If a choice is no longer possible, for example because the upload was removed in another tab, the page shows the profile as it is now.

Example: Dana's only run is path A, A, C with score 90. The profile shows "Dana", "No medal displayed", 1 run, best score 90 and 6 / 10 medals. Rapid response, Explorer with "Finish 10 different paths: 1 of 10", Casebook with "Finish all three offline stories: 1 of 3" and "???" are grey. Dana presses Good call, and the page says "Displaying: Good call".

### Store page

The store shows the balance, 12 pictures, four frames around the player's own picture, and at the bottom the two secrets. A locked secret is a question mark with "???".

| The item | Its button |
|---|---|
| Can be bought | The price |
| Too expensive | The price, which cannot be pressed. Above it, for example "120 points missing" |
| Owned | "Use" |
| In use | "✓ In use" |

- **Buying takes two presses.** The first one changes the button to "Buy for 40?" and sends nothing. The second one buys. A press anywhere else, or Escape, brings the price back. A double click, or holding Enter, counts as the first press only.
- **"Use"** puts a picture or a frame in use. A press on a frame in use takes it off. A picture in use stays; "no picture" is on the profile page.
- An unlocked secret is used like an owned item and costs nothing.
- Opening the store never changes a run in progress.

The page never sends a purchase again by itself. If something goes wrong, it loads the store as it is now, and says above it what happened:

| Message | Meaning |
|---|---|
| "You already own Bug." | It was bought before, for example in another tab. It was paid for once |
| "Not enough points for Radar: 20 points missing." | Points were spent in another tab. The page shows the balance of now |
| "Radar was not bought. You can try again." | Points were missing a moment ago, but a new run has brought them since |
| "This item is no longer for sale." | The server does not know the item any more |
| "The server did not answer in time, but you own Bug." | The purchase was saved, and only the reply was lost |
| "The server did not answer in time. You do not own Terminal yet. Check before you buy again." | The purchase was not saved, or not yet |
| "Can't reach the server. Your purchase may not have been counted." | The store could not be loaded either. "Try again" loads it, and buys nothing |

Example: Dana has 170 points, presses 40 on Bug and then "Buy for 40?". The balance is 130, and Bug shows "Use". Rubber duck for 250 says "120 points missing".

### Addresses

| Address | Page |
|---|---|
| `/`, or any other hash | The game: the current run, or the story list |
| `/#my-runs` | My runs |
| `/#my-runs/<run ID>` | One saved run |
| `/#leaderboard` | The leaderboard |
| `/#profile` | The profile |
| `/#store` | The store |
| `/#story-map` | The story map, with the first story open |

Back and Forward move between these pages. If the address changes while a request is on its way, the new page appears after the reply, and a choice still counts once.

### Refresh and messages

While the player is logged in, a refresh in the same browser tab brings back the same page. In the game, that is the same run: a turn with the last meter movement, or the debrief with the total changes. A refresh during loading returns to the screen before it. In a live run that the server has already started, it returns to the loading screen of the same run.

| Message | Meaning |
|---|---|
| "That choice was already counted." | The run moved on, for example in another tab. The screen shows the run as it is now |
| "This run is no longer available" | The server no longer has the run in progress, usually after a restart. The player can start again or choose a story |
| "This run is not available." | The address of a saved run that does not exist, is not finished or belongs to another user |
| "Can't reach the server." | A request failed (while a live turn is being written: three in a row), the server was busy, or there was no answer within 15 seconds. "Try again" loads the page of the address again, and never sends a choice twice |
| "Can't reach the server. Your choice may not have been counted." | A choice failed or got no answer, for example because the server was busy or the run could not be saved. "Try again" shows the run as it is now |

## Where it is

| Part | Code | Tests | Exact rules |
|---|---|---|---|
| Turn validator | `app/game/validator.py` | `tests/test_turn_validator.py` | `openspec/specs/validation/spec.md` |
| Scoring | `app/game/scoring.py` | `tests/test_scoring.py` | `openspec/specs/game/spec.md` |
| Rules of a run | `app/game/run.py` | `tests/test_run.py` | `openspec/specs/game/spec.md` |
| Offline stories | `app/stories/loader.py`, `app/stories/cicd-token-leak.json` | `tests/test_stories.py` | `openspec/specs/validation/spec.md` |
| Accounts | `app/auth`, `app/api/accounts.py`, `app/api/errors.py`, `app/db/accounts.py` | `tests/test_auth.py` | `openspec/specs/accounts/spec.md` |
| Limits on requests | `app/api/limits.py`, `app/db/engine.py` | `tests/test_limits.py` | `openspec/specs/server-limits/spec.md` |
| Game API | `app/api/routes.py`, `app/api/schemas.py`, `app/api/store.py` | `tests/test_api.py`; who may play: `tests/test_auth.py` | `openspec/specs/game/spec.md`, `openspec/specs/runs/spec.md` |
| Saved runs | `app/api/saved.py`, `app/db/runs.py` | `tests/test_saved_runs.py`, `tests/test_db.py` | `openspec/specs/runs/spec.md`, `openspec/specs/game/spec.md` |
| Live runs | `app/api/live.py`, `app/prompts/turns.py`, `app/llm/client.py` | `tests/test_live.py`, `tests/test_prompts.py`, `tests/test_llm.py` | `openspec/specs/live-ai/spec.md`, `openspec/specs/validation/spec.md` |
| Leaderboard | `app/api/routes.py`, `app/api/saved.py`, `app/db/runs.py` | `tests/test_leaderboard.py`, `tests/test_db.py` | `openspec/specs/runs/spec.md` |
| Medals | `app/game/medals.py`, `app/api/medals.py` | `tests/test_medals.py`, `tests/test_profile.py` | `openspec/specs/profile/spec.md` |
| Profile and pictures | `app/api/profile.py`, `app/api/pictures.py`, `app/db/profiles.py` | `tests/test_profile.py`, `tests/test_db.py` | `openspec/specs/profile/spec.md` |
| Points, items and secrets | `app/game/points.py`, `app/game/items.py` | `tests/test_points.py`, `tests/test_items.py` | `openspec/specs/store/spec.md` |
| Store API | `app/api/shop.py`, `app/api/pictures.py`, `app/db/purchases.py` | `tests/test_store.py`, `tests/test_db.py` | `openspec/specs/store/spec.md` |
| Story map | `app/api/story_map.py`, `app/web/static/map.js` | `tests/test_story_map.py` | `openspec/specs/story-map/spec.md` |
| Rare unlocks and sounds | `app/api/rare.py`, `app/web/static/effects.js` | `tests/test_rare.py` | `openspec/specs/game/spec.md`, `openspec/specs/sounds/spec.md` |
| Browser screens | `app/web/routes.py`, `app/web/static` | `tests/test_web.py` (page, files and login rules only) | `openspec/specs/game/spec.md`, `openspec/specs/accounts/spec.md`, `openspec/specs/runs/spec.md`, `openspec/specs/profile/spec.md`, `openspec/specs/store/spec.md` |

The story loader uses the turn validator, and the API uses the stories, the run rules and the scoring. The validator, run rules and scoring are meant for both AI turns and offline stories.
