# Design

## Context

See proposal.md for the reason and `specs/` for the behavior. This file holds what the build needs.

What exists and shapes the approach:

- Routes are `def` functions, each in one of 40 threads. `CurrentUser` and `DbSession` hold one of 15 database places until the route returns (ADR 0012).
- Runs live in `RunStore`, each with a lock (ADR 0007). The third choice saves to the database while holding that lock.
- The browser gives up on a request after 15 seconds. A live turn can take two calls of 20.
- The table `runs` already allows mode `live` with an empty story ID. Medals, points, the leaderboard, My runs and the story map already handle it. **No migration is needed.**
- `app/llm` and `app/prompts` are empty.

**Tried in a copy outside the repo** (31 Dec 2026), without any network or AI: the validator rules on all three stories, the prompt, the client against 26 kinds of bad answers, and the background part with 13 tests on a real app and SQLite, and 3 more for the places, among them both races in decision 6. The old tests still pass, except four that must change: two for the new limits (tasks 1.1 and 1.3) and two for the new field `failure` (task 6.2). **Not tried:** a real call to OpenRouter, the JavaScript, the browser, Postgres, and how good the turns of the AI are.

## Goals / Non-Goals

**Goals:**
- No request ever waits for the AI, so the rule of ADR 0012 holds by construction.
- A task never touches a run, so the event loop never waits for a lock.
- The prompt can't say something else than the validator checks.

**Non-Goals:**
- The AI debrief (#25), the daily limit (#26), measuring the quality of the turns (#27), #63.
- More than one server process (ADR 0007), or runs that survive a restart.
- Checking by code that a live turn has a sound option. #27 measures it.

## Decided by the user (31 Dec 2026)

1. Default model `deepseek/deepseek-v4.1-flash`, changeable with `OPENROUTER_MODEL`.
2. Price limit for every call: $0.30 input and $1.20 output per million tokens.
3. The page asks every second whether a turn is ready.
4. At most 12 AI calls at once on the server, and at most 60 seconds per turn.
5. Each press of "Try again" includes its own automatic retry.
6. Code picks which letter is the sound option. The letter is secret: it never reaches the browser or the logs.
7. After an error that a retry can't fix: "Live mode isn't available right now" and "Choose a story".
8. No Playwright.
9. One real live run at the end of the second half, only after asking the user again (task 10.4).

## Decision 1: the client

`app/llm/client.py`, one `httpx.AsyncClient` for the whole server. It sends this body to `https://openrouter.ai/api/v1/chat/completions`:

```json
{"model": "...", "messages": [], "temperature": 0.4, "max_tokens": 2000,
 "reasoning": {"enabled": false},
 "provider": {"require_parameters": true, "max_price": {"prompt": 0.3, "completion": 1.2}},
 "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": true, "schema": {}}}}
```

- `reasoning.enabled: false` works for all three candidate models. `effort: "none"` isn't listed for `qwen3.8-flash`.
- Response healing works only if a request asks for it, so nothing is sent.
- The usage and the cost come with every answer without asking.
- A key looks like `sk-or-v1-` and 64 hexadecimal characters ([docs](https://openrouter.ai/docs/api/reference/authentication)). `load_settings()` checks this form after `strip()`. It loads `.env` like `app/db` does.

**Errors.** From OpenRouter's pages on [errors](https://openrouter.ai/docs/api/reference/errors-and-debugging) and [limits](https://openrouter.ai/docs/api/reference/limits). `limit_source` is in `error.metadata`:

| What comes | Kind | Can retry |
|---|---|---|
| Our 20 seconds are over, or 408 | `timeout` | Yes |
| `httpx.HTTPError` | `network` | Yes |
| 401 | `key` | No |
| 402 with `openrouter_in_flight_budget` | `busy` | Yes |
| Any other 402 | `credit` | No |
| 403 with `openrouter_key_limit`, `openrouter_guardrail_budget` or `openrouter_workspace_budget` | `credit` | No |
| Any other 403 | `refused` | No |
| 429 | `busy` | Yes, unless `X-Should-Retry: false` |
| Any other 4xx, such as 400 or 404 for an unsuitable model | `request` | No |
| 5xx, or `finish_reason: "error"` | `unavailable` | Yes |
| 200 with `error`, at the top or in the first choice | By its `code`, as above; without one, `unavailable` | As above |
| `finish_reason: "content_filter"` | `refused` | Yes: another try can pass |
| `finish_reason: "length"` | `cut_off` | Yes |
| No text | `empty` | Yes |
| Not JSON, no choice, a redirect | `bad_response` | Yes |

**`Retry-After`** (changed while building the first half). The client reads it from every error answer, not only from 402 and 429, because a 503 can have it too. So it is also read for a 200 with an `error` inside. Only the form in seconds counts, such as `7` or `1.5`. A date is ignored, and `retry_after` is then `None`, as without the header. The client only reports the number. Decision 6 says who waits, and how long.

**The key and Python's exceptions.** An httpx error holds the request, and the request holds the key. `raise AIError(...) from None` only hides the httpx error: it stays in `__context__`. So the `except` block returns the `AIError`, and it is raised after the block:

```python
async def _send(self, body: dict) -> Reply | AIError:
    try:
        ...  # read the answer within TIMEOUT, and stop with bad_response above MAX_BYTES
    except TimeoutError:
        return AIError("timeout")
    except httpx.HTTPError:
        return AIError("network")
```

A traceback can show local values, so `complete()` also deletes the prompt and the reply before it raises. An answer above 1 MB is stopped (`MAX_BYTES`): `max_tokens` is only a request to the service.

The client gets `timeout=None` (the one limit is above), `follow_redirects=False` and `trust_env=False`. The loggers `httpx` and `httpcore` are set to WARNING, because httpcore logs headers at DEBUG.

**Our own log lines.** uvicorn shows INFO only for its own loggers. `app/main.py` calls `logging.basicConfig()` and sets the logger `app` to INFO, or the model, time and cost would never be seen.

**Model** (from OpenRouter's public list, 31 Dec 2026; dollars per million tokens; speed as shown on the model pages):

| Model | Listed price in / out | Providers with a strict schema | Speed |
|---|---|---|---|
| `deepseek/deepseek-v4.1-flash` (default) | 0.05 / 0.24, others up to 0.58 / 2.40 | 28 of 30 | mostly 120 to 270 tokens/s |
| `qwen/qwen4-35b-a3b` | 0.02 / 0.15, others up to 0.12 / 0.72 | 18 of 18 | 70 to 300 |
| `qwen/qwen3.8-flash` | 0.15 / 0.47 | 2 of 2, both Alibaba | 47 to 70 |

A turn has about 500 to 600 tokens. The default needs 3 to 6 seconds for it. `qwen3.8-flash` needs 8 to 13, too close to the limit of 20. The name `deepseek-v4.1-flash` means the version of September; `-1017` (0.04 / 0.30) and `-1214` (0.15 / 0.60, double at some hours) are newer. #27 compares them.

**Price limit:** the same model costs up to ten times more at some providers. `max_price` makes the worst cost a fixed number. 0.30 / 1.20 is the normal price of the well-known providers, so enough of them stay. A more expensive `OPENROUTER_MODEL` then fails with `request` or `unavailable`; `.env.example` says so.

**Alternatives:** the OpenAI or OpenRouter SDK (one more package, own retries, own errors that hold the request); streaming (a turn can be shown only after the validator has seen all of it).

## Decision 2: the validator

- `MAX_LENGTHS` for characters, checked in `length_limits` beside the words. The longest texts in the stories today: title 36, situation 286, option 85, hint 49, lesson 175, log line 103. All 39 turns pass.
- **Word limits** (changed after the first real run): at most 18 words in an option text, 12 in a hint and 40 in a lesson, before 14, 9 and 29. AI models can't count words exactly, the first design says "about", and the character limits already keep the texts short. `WORD_LIMITS` now holds the highest allowed number, like `MAX_LENGTHS`. A rejection gives the count and the limit, and `TurnRejected.turn` holds the turn if its format was right.
- **Joined addresses.** A pattern alone misses `ec2-185-220-101-44`, the form that Amazon uses. So code splits every joined name at its dashes and underscores and looks for exactly four numbers in a row, each `0` or 1 to 3 digits without a leading zero. A longer row, a year and `02` are parts of a date.
- **Addresses in words.** Two or more numbers of 1 to 3 digits with the word "dot" between them.
- Known false alarms, accepted: a version written `1-2-3-4`, and "version 2 dot 5". The three stories have neither.
- `app/game` exports `RULES`, the limits, the log levels and the two address ranges, for the prompt.

## Decision 3: the prompt

`app/prompts/turns.py`, in full in appendix A. `turn_prompt(run, theme, errors)` is pure and returns messages, schema and temperature.

- **It can't drift.** `RULE_TEXTS` has one text for each rule of the validator, built from the validator's constants. A test compares its keys with `RULES` and the two rules outside it.
- **The example** is `mailbox-takeover`, turn `A`: its sound option isn't the best on uptime, and all its hints are neutral. (Before the first real run it was `ransomware-clinic`, turn `C`, with the hint "the login stays open", which gives a mistake away.) The lists have no shop and no mailbox, so a copy would be easy to see.
- **Variety:** 12 companies, 12 incidents and 24 letter orders, picked once per run.
- **The letter of the sound option is picked by code.** AI models tend to put the best option first, and a player would learn that. Stored stories have the same rule (no rank above B with one letter).
- **The ideas of the mistakes are picked by code too** (added after the first real run, changed after the user's own two games). In the first real run, almost every turn had the same options: wipe everything, just watch, and stop it and keep the logs. Now `MISTAKES` has 20 ideas in 15 families. Each says which techniques it fits and which meter it improves, and has its good reason and not its flaw, because the AI copies these words into the option. A run gets six families that fit its incident, two for each turn, picked before Turn 1. So all versions of a turn that are prepared share their two ideas, and no family can come twice on any way through the run. A turn without "rebuild" or "wait", the two that the AI likes best, forbids them.
- **The sound option has no idea from code.** It had one for a short time, but in a ransomware run the idea "ask over a trusted channel" stopped nothing. An idea that fits each situation would need a list for every kind of turn. The simpler way works: the prompt says that the option itself must stop or limit the problem.
- **The prompt asks for less than the limits** (`AIM_WORDS`): the AI writes more than asked: in the real runs, lessons had 27 to 40 words when 20 were asked.
- **Rank S can be reached.** It needs +73 points over three turns (#8). With the numbers in the prompt, about 95% of runs that always choose the sound option reach S in a simulation. With slightly lower numbers it was only 28%, so they matter. Whether the AI follows them is for #27.
- **The schema** has only types, enums and required fields, because strict modes differ. It fixes the turn number and the technique. Lengths are in the prompt.
- **After a rejected turn** the prompt gets at most 10 broken rules, each cut to 200 characters, because a message can quote AI text. A length is written as "lesson of B: 43 words, at most 40". The rejected turn follows as data, if its format was right, and the AI is asked to correct only the faults (changed after the first real run: without its turn the AI wrote a new one that was too long again). This adds about 600 tokens. After a press of "Try again" the turn is left out: in one real run the AI repeated the same wrong effects eight times, because it was told to keep the rest, and the message "improves no meter" didn't say what to change. Now the message names the numbers, and a press asks for a new turn.
- The sign `·` in a hint counts as a word for the validator. The prompt says so.

**Size** (of the first version; in the later real runs the service counted 2,300 to 3,000 tokens with the schema, and up to 3,500 in a retry), with DeepSeek's own tokenizer: 1,629 tokens for the fixed part and 85, 333 and 597 for the rest in Turn 1, 2 and 3, plus 323 for the schema if the provider counts it. The fixed part comes first, so a provider can reuse it.

## Decision 4: the page asks, and no request waits

| Status | Meaning | `turn` | `failure` |
|---|---|---|---|
| `writing` | The next turn isn't ready | null | null |
| `failed` | It failed | null | `{"can_retry": bool, "retries_left": 0-3}` |
| `playing` | A turn waits for a choice | the turn | null |
| `finished` | As today | null | null |

| Request | Change |
|---|---|
| `GET /api/live` | New, public, no database: `{"available": true}` |
| `POST /api/runs` | `{"mode": "live"}`, or `{"story_id": "..."}` as today. No key: 503 |
| `GET /api/runs/{id}` | Also takes over a turn that is ready |
| `POST /api/runs/{id}/choices` | 409 also while the turn is being written |
| `POST /api/runs/{id}/retry` | New, `{"turn": 2}`. 409 if the turn isn't failed, has no press left, or can't be fixed by a retry |

The page reads the run every second. One read is two short queries. ADR 0012 expected that #23 would build a short login check for a route that waits. That isn't needed: no route waits.

**Alternatives:**
- One request that waits up to 60 seconds: needs a second kind of login check, a longer time limit in the browser, and still a way to come back after a reload. Hosting services cut long requests.
- Server-sent events or WebSockets: the same login problem, plus one open connection for each player. Too much for at most two waits in a run.

## Decision 5: who runs what

Two worlds meet in `app/api/live.py` (appendix B):

| | Runs in | May do | Never does |
|---|---|---|---|
| Routes | Threads | Own the runs, take a run's lock, create and drop drafts | Wait for a task |
| Tasks | The event loop | Call the AI, set `turn` or `failure` on their own `Draft` | Touch a run, a lock or the database |

- `Writer`: one for the server, made in the lifespan. Routes start and stop tasks with `call_soon_threadsafe`, which doesn't wait and keeps the order. So a stop always comes after its start.
- `Draft`: the turn after one path. Its task sets one field, once, as the last step.
- `LiveRun`: the drafts of one run, at most three. It hangs on the run's entry in `RunStore`, not in a list of its own. So it can't outlive the run.

**A turn is taken over when somebody asks for it.** `deliver()` runs in the route that reads or chooses, under the run's lock. It adds the ready turn to the run and starts the three next drafts. Two things follow without extra code: two tabs can't start them twice, and nothing is prepared for a player who is gone.

This lock is never held for long here: a run is saved only in Turn 3, when it no longer waits for a turn.

**Alternative:** the task adds the turn to the run itself. Then the event loop would need the run's lock, and a slow save would stop the whole server.

## Decision 6: limits and races

- **12 calls at once** (`MAX_CALLS`): four players who prepare at the same moment. `Places` gives a free place to a needed draft first. `asyncio.Semaphore` can't do that.
- **60 seconds for a whole turn** (`WRITE_MAX`): two calls of 20 and a pause of 5 fit in 45, which leaves 15 for waiting. After that the player gets the button instead of an endless wait.
- **Pause before the second attempt:** only for `busy` and `unavailable`. It is `Retry-After` in seconds, or 2 without it, and at most 5. The draft has no place in that time.

Two races that the tests must cover:
1. A place becomes free for a waiting call that was cancelled a moment before. `give()` skips it, or `set_result()` fails and the place is lost.
2. A waiting call gets its place and is cancelled in the same moment. `take()` gives the place back.

**A cancelled or stopped call still costs money.** OpenRouter stops the billing only for streamed calls. The cost below counts them in full, and the log can't show their cost.

## Decision 7: calls and cost

| | Turn 1 | Turn 2 | Turn 3 | Calls |
|---|---|---|---|---|
| Normal run | 1 | 3 | 3 | **7** |
| Worst run | 2 + 3 × 2 | 3 × 2 + 3 × 2 | 3 × 2 + 3 × 2 | 8 + 12 + 12 = **32** |

In the worst run every first try fails twice, and so does every press but the last attempt. Input 2,037, 2,297 and 2,549 tokens with the schema, plus 213 for errors in the worst run. Output 600 tokens, or 2,000 in the worst run.

| | Normal run | Worst run |
|---|---|---|
| `deepseek-v4.1-flash`, listed price | $0.0018 | $0.019 |
| At the price limit | $0.010 | $0.101 |
| `qwen4-35b-a3b`, listed price | $0.0010 | $0.011 |
| `qwen3.8-flash` | $0.0045 | $0.042 |

$5 pays for about 500 normal runs or 49 worst runs at the price limit.

With the longer prompt after the first real run, the price limit gives about $0.011 for a normal run and $0.11 for the worst one. The three complete real runs cost $0.003 to $0.008.

## Decision 8: the page

No new look: only classes that exist (`badge`, `story`, `load`, `sit`, `say`, `go`, `acts`).

- **Story list:** `listStories()` and `GET /api/live` together. If the second one fails, the list is shown without live mode. With live mode, a first card "Live incident" with the badge LIVE AI, "The AI writes each turn from your choices, so no two runs are the same." and "Start live incident". The top bar then has no badge, because the list is for both modes.
- **Start:** the POST answers with `writing`. The page saves the run at once, so a reload finds it. The four steps play as today, and the last one stays at 75% until Turn 1 is there.
- **Waiting:** the war room with the heading "Writing the next turn" and the text "The AI is writing what happens after your choice. This can take up to a minute." in place of the situation.
- **Failed:** in the same place, a `say` box:

| State | Text | Buttons |
|---|---|---|
| Can retry | "The AI could not write this turn. Your path and meters are kept. 2 tries left." | "Try again" |
| No press left | "The AI could not write this turn, and no tries are left." | "Start a new live run", "Choose a story" |
| Can't be fixed | "Live mode isn't available right now. Trying again won't help." | "Choose a story" |

- **`watch()` in `app.js`** asks every second. It is not part of `busy`, or the menu would be dead for up to a minute. A counter ends it: every action except "Mute sounds" and every new address raises the counter, and an answer with an old counter is ignored. It draws again only if the status or the path changed. 401 and 404 act as in `loadRun()`. Three other failures in a row show "Can't reach the server."
- **Places that expect a story or a turn:** `restore()` needs `story.id`; `accept()` may keep a `previous` without a turn (two tabs), which breaks the "You chose" line, so it is kept only if it has a turn; the SITREP label uses the story title; "Play again" and "Start a new run" send the story ID.
- `mode` decides what these buttons start: `data-mode="live"` or `data-story`.

**Playwright (asked in #23):** not added. The hard parts, the retries and the races, are on the server and have tests without a browser. The page has one new loop, checked by hand with a pretend AI (task 10.1).

## A live run, step by step

| # | Browser | Server | AI calls |
|---|---|---|---|
| 1 | `GET /api/stories`, `GET /api/live` | `available: true` | |
| 2 | `POST /api/runs` `{"mode": "live"}` | Picks the theme, stores the run without a turn, starts its draft. 201, `writing` | 1 starts |
| 3 | `GET /api/runs/{id}` each second, loading screen | `writing` | |
| 4 | `GET`, after about 5 s | Takes over Turn 1, starts drafts A, B, C. `playing` | 2, 3, 4 start |
| 5 | Player reads. No requests | The drafts finish | |
| 6 | `POST .../choices` `{"turn": 1, "option": "B"}` | Keeps B, drops A and C. B is ready: starts BA, BB, BC. `playing`, Turn 2 | 5, 6, 7 start |
| 7 | `POST .../choices` `{"turn": 2, "option": "C"}` at once | Cancels BA and BB. BC isn't ready: `writing`, path BC, new meters | |
| 8 | `GET` each second, "Writing the next turn" | `writing`, then `playing` with Turn 3. No more drafts | |
| 9 | `POST .../choices` `{"turn": 3, "option": "A"}` | Score, rank, record with mode live. `finished` with three lessons | |

If both attempts for BC fail in step 8, the answer is `failed` with 3 presses left. "Try again" sends `POST .../retry` `{"turn": 3}`, gets `writing`, and step 8 goes on.

## What happens when

| Case | Result |
|---|---|
| Double click on an option or on "Try again" | The second request gets 409; the page reads the run again |
| Two tabs | Both see the same turn; the drafts are started once |
| Reload | The tab knows the run ID and goes on asking |
| Logout or expired login | The next question gets 401. The task goes on. The same user finds the turn after the login; "Log out" itself forgets the run in the tab, as today |
| More than 1,000 runs | The oldest is dropped, its tasks are cancelled, the page gets 404 |
| Restart | All runs are lost, as today: 404 and "This run is no longer available" |
| Shutdown | `Writer.aclose()` cancels all tasks, then closes the client. No request waits, so the server ends at once |
| A bug in a task | The draft fails, the log has only the type of the error |

A prepared turn takes about 8 KB, so 1,000 runs with three each take about 23 MB.

## What later issues must know

**#25 (AI debrief)**
- `result.debrief: null` means "not known" today. The debrief needs its own states for writing and failed, beside the status `finished`.
- Reading a finished run works out points and medals from all runs of the user. Asking every second would repeat that, so the debrief needs a lighter route.
- `Draft` and `Writer._attempt()` know only turns. The debrief needs the same attempt, retry and place with another prompt and check. Make both a parameter then.
- A restart loses the debrief, because the spec says it isn't saved.

**#26 (daily limit)**
- The count needs a small table, so #26 has a migration. It must be committed before `live.begin()`.
- The limit counts runs, not calls. 10 runs a day can be 320 calls, at most about $1 for one user at the price limit. So five users could use up the $5.
- A run that fails at once because of a wrong key would count too. #26 must decide that.

**#63 (AI extras)**
- The panel needs the numbers and the broken rules of each attempt. `Answer` has them, but a draft is thrown away when its turn is taken over. They must be kept in `LiveRun`. After a restart they are gone unless they are saved, which would need a migration.
- The hint costs speed, but the next turns may already be written for the old meters. Either that is accepted, or they are written again (three more calls).
- "No player text" is a rule for the prompt of a turn. The sentence of the player may go only into the prompt of the debrief.
- `app/prompts` tells the AI the letter of the sound option, so code can compare a hint with it.

## Risks / Trade-offs

- [The AI breaks the rules often, above all the numbers] → automatic retry, then the button. #27 measures it, and the client, prompt and validator are ready for it.
- [A turn is valid but has no sound option, or is boring] → code can't see it. The prompt asks for it, #27 checks it.
- [No limit for each user until #26] → the README says that live mode isn't for a public server. The $5 cap on the key must be set by hand before the first real call.
- [Three calls for each turn, two of them for nothing] → that is the price of not waiting. A normal run still costs at most 1 cent.
- [Listed prices and providers change daily] → the price limit.
- [Asking every second adds up to a second of waiting] → only if the turn wasn't ready.
- [A `GET` starts AI calls] → only once per turn, under the run's lock.

## Migration Plan

No database change. Without `OPENROUTER_API_KEY` nothing changes for players. To turn live mode off again, remove the key and restart.

## Appendix A: `app/prompts/turns.py`

**Changed after the first real run** (the code in the repo counts, and the listing below is the plan): the ideas of the mistakes, the lower targets, the rules for hints, the other example, and the rejected turn in a retry. See decision 3.

```python
"""The prompt for one live turn (validation spec, Constrained prompt).

A pure function: the same input gives the same prompt. No player text goes into it.
"""

import json
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product

from app.game import (
    ADDRESSES,
    LOG_LEVELS,
    LOG_LINES,
    MAX_CHANGE,
    MAX_LENGTHS,
    MIN_DIFFERENCE,
    MITRE_TECHNIQUES,
    WORD_LIMITS,
    Meters,
    RuleError,
    Run,
    Turn,
)
from app.stories import load_stories

TEMPERATURE = 0.4

SETTINGS = (
    "CI/CD pipeline",
    "Kubernetes cluster",
    "cloud storage",
    "public web app",
    "employee identity/SSO",
    "database server",
)

# What each technique means in a game turn. The names come from the validator.
TECHNIQUE_NOTES = {
    "T1078": "someone uses a real account or a stolen login",
    "T1190": "a weakness in a public website or service lets someone in",
    "T1195": "harmful code arrives with a package, a tool or a supplier's update",
    "T1486": "files or databases are locked, often with a demand for money",
    "T1496": "someone uses the company's computers for their own work, such as mining",
    "T1530": "someone reads files in cloud storage",
    "T1552": "passwords or keys lie where they can be found",
    "T1566": "a false message tricks an employee",
    "T1567": "data is sent to an outside website or storage service",
}

COMPANIES = (
    "a city library",
    "a hotel chain",
    "a regional bus company",
    "a concert ticket seller",
    "a food delivery service",
    "a university",
    "a furniture factory",
    "an animal charity",
    "a news website",
    "a weather app",
    "a car rental company",
    "a museum",
)

# (setting, technique of Turn 1, how it starts). None of them is a stored story.
INCIDENTS = (
    (
        "CI/CD pipeline",
        "T1195",
        "an update from a supplier brought hidden code into a build",
    ),
    (
        "CI/CD pipeline",
        "T1496",
        "the build servers are busy all night with work nobody started",
    ),
    (
        "Kubernetes cluster",
        "T1496",
        "containers that nobody started use most of the computing power",
    ),
    (
        "Kubernetes cluster",
        "T1190",
        "a control page was open to the internet, and a stranger used it",
    ),
    ("cloud storage", "T1530", "a private storage folder can be read by anyone"),
    (
        "cloud storage",
        "T1567",
        "large files are being copied to an outside storage service",
    ),
    ("public web app", "T1190", "someone uses a weakness in the website's upload form"),
    (
        "public web app",
        "T1552",
        "a file with a password could be downloaded from the website",
    ),
    (
        "employee identity/SSO",
        "T1566",
        "a false message asks employees to approve a login they did not start",
    ),
    (
        "employee identity/SSO",
        "T1078",
        "an administrator account logged in from two countries at once",
    ),
    (
        "database server",
        "T1078",
        "a service account reads the whole customer table at night",
    ),
    (
        "database server",
        "T1486",
        "tables are being locked one after another, with a demand for money",
    ),
)

# The sound option of Turns 1 to 3, never the same letter three times.
SOUND = tuple(
    "".join(letters) for letters in product("ABC", repeat=3) if len(set(letters)) > 1
)

EXAMPLE_STORY, EXAMPLE_PATH = "ransomware-clinic", "C"


@dataclass(frozen=True)
class Theme:
    """What code picks for one live run, so that two runs differ."""

    company: str
    setting: str
    technique: str
    start: str
    # Such as "BCA". Secret: not in a log or an answer, so also not in the repr.
    sound: str = field(repr=False)


def pick_theme(rng: random.Random | None = None) -> Theme:
    rng = rng or random.Random()
    return Theme(rng.choice(COMPANIES), *rng.choice(INCIDENTS), rng.choice(SOUND))


@dataclass(frozen=True)
class Prompt:
    messages: list[dict[str, str]] = field(repr=False)
    schema: dict = field(repr=False)
    temperature: float = TEMPERATURE


@lru_cache
def example_turn() -> str:
    turn = load_stories()[EXAMPLE_STORY].turns[EXAMPLE_PATH]
    return json.dumps(turn.model_dump(mode="json"), ensure_ascii=False)


def words(field: str) -> str:
    """The word limit is the first number that is too many."""
    return f"at most {WORD_LIMITS[field] - 1} words and {MAX_LENGTHS[field]} characters"


# One entry for each rule of the validator. A test compares the keys.
RULE_TEXTS = {
    "turn_format": (
        "Answer with one JSON object and nothing else. Its fields are turn, title, mitre, "
        "situation, logs and options. Each option has id, text, hint, effects (uptime, "
        "exposure, evidence, speed) and lesson. There are exactly three options, A, B and C, "
        "in this order. No field is missing, empty or extra."
    ),
    "turn_number": "The field turn is the number of the turn you are asked for.",
    "length_limits": (
        f"title: {words('title')}. situation: {words('situation')}. "
        f"Option text: {words('text')}. hint: {words('hint')}, and the sign · counts as a word. "
        f"lesson: {words('lesson')}. "
        f"logs: {LOG_LINES[0]} or {LOG_LINES[1]} lines of at most {MAX_LENGTHS['log']} "
        "characters each."
    ),
    "log_line": (
        "Every log line looks like '[02:44:12] CRIT aws-iam: message': a real 24-hour time, "
        f"a level ({', '.join(LOG_LEVELS)}), a source without spaces, a colon and a message."
    ),
    "safe_ip": (
        f"The only network addresses allowed are {ADDRESSES[0]} and {ADDRESSES[1]}, where x "
        "is 0 to 255, written in plain form. This holds for every text. Never write another "
        "address, an IPv6 address, an address inside a name such as ip-10-0-3-17, or one in "
        "words such as '185 dot 220'. Never join four numbers with dashes or underscores."
    ),
    "mitre_technique": "mitre is exactly one ID from the list of techniques, without a sub-number.",
    "bounded_changes": (
        f"Every effect is a whole number from -{MAX_CHANGE} to {MAX_CHANGE}, without a plus sign."
    ),
    "trade_off": (
        "Every option improves at least one meter and worsens at least one. An option that "
        "only helps or only harms is rejected. Remember that a negative exposure is an "
        "improvement. 0 counts as neither."
    ),
    "distinct_options": (
        "No two options have the same text, and every two options differ by at least "
        f"{MIN_DIFFERENCE} points in the effect on at least one meter."
    ),
}

ROLE = """\
You write one turn of a training game about computer security incidents. The player is the \
Incident Commander of a company. A run has three turns. In each turn the player reads a \
situation and log lines and chooses one of three options. The game's code checks your turn, \
applies the effects and computes the score."""

METER_TEXT = """\
Four meters from 0 to 100:
- uptime: how much of the service stays available. Higher is better.
- exposure: how much data or access the attacker gets. LOWER is better.
- evidence: how much proof is kept. Higher is better.
- speed: how quickly the incident is contained. Higher is better."""

QUALITY = """\
What makes a good turn:
- One option is clearly the sound decision. Its evidence and speed together rise by 25 to 40, \
its exposure falls by 5 to 20, and it costs something, usually 5 uptime. It is not the \
best option on every meter: each other option beats it on at least one.
- The other two are mistakes that a sensible person could make under pressure. Each has a real \
advantage and a larger price.
- The three options are similar in length and detail, and none of them sounds wrong. The hint \
names one advantage and one price in neutral words, joined by " · ". It does not say which \
option is best.
- The effects fit what the option does. The lesson says what happened because of this choice \
and why, in the past tense. It does not mention points or meters.
- The situation follows from the earlier choices. It shows a new problem that they caused or \
left open, and does not repeat an earlier turn.
- Simple English: short sentences and everyday words. Explain a technical term or leave it \
out. Amounts of money are in dollars.
- Every name of a person, company, product, account and server is invented. Use no real \
brand and no real person.
- Nothing helps a real attacker: no commands, code, attack steps, names of real weaknesses or \
working links. Say what happened, not how to do it."""


def bullets(lines) -> str:
    return "\n".join(f"- {line}" for line in lines)


@lru_cache
def system_text() -> str:
    """The same for every turn, so a provider can reuse its work on it."""
    techniques = bullets(
        f"{id} {name}: {TECHNIQUE_NOTES[id]}" for id, name in MITRE_TECHNIQUES.items()
    )
    return "\n\n".join(
        [
            ROLE,
            METER_TEXT,
            f"Rules. A turn that breaks one of them is thrown away:\n{bullets(RULE_TEXTS.values())}",
            f"The allowed techniques for mitre:\n{techniques}",
            f"The possible settings of an incident:\n{bullets(SETTINGS)}",
            QUALITY,
            "An example of a good turn, from another incident at another company. Copy its form "
            "and its quality, but not its story, names, numbers or sentences:\n"
            + example_turn(),
        ]
    )


def past_turn(turn: Turn, chosen: str) -> str:
    option = next(option for option in turn.options if option.id == chosen)
    others = "; ".join(o.text for o in turn.options if o.id != chosen)
    return "\n".join(
        [
            f"Turn {turn.turn}: {turn.title} ({turn.mitre})",
            f"Situation: {turn.situation}",
            *(f"Log: {line}" for line in turn.logs),
            f"The player chose: {option.text}",
            f"What came of it: {option.lesson}",
            f"Not chosen: {others}",
        ]
    )


TASKS = {
    1: "Write Turn 1. The incident has just been noticed, and nobody knows yet how far it goes.",
    2: "Write Turn 2. It is a few minutes later. Show what the choice in Turn 1 led to.",
    3: (
        "Write Turn 3, the last one. Show what both choices led to. The decision closes the "
        "incident, and the lessons say how it ended."
    ),
}


def turn_prompt(run: Run, theme: Theme, errors: Sequence[RuleError] = ()) -> Prompt:
    """The prompt for the turn that `run` waits for. `errors` are those of a rejected try."""
    number = len(run.path) + 1
    meters: Meters = run.meters
    parts = [
        (
            f"The incident: {theme.company}. Setting: {theme.setting}. It started like this: "
            f"{theme.start} ({theme.technique})."
        ),
        *(past_turn(t, chosen) for t, chosen in zip(run.turns, run.path, strict=True)),
        (
            f"The meters now: uptime {meters.uptime}, exposure {meters.exposure}, "
            f"evidence {meters.evidence}, speed {meters.speed}."
        ),
        f"{TASKS[number]} Option {theme.sound[number - 1]} is the sound decision.",
    ]
    if errors:
        parts.append(
            "Your last try was rejected. Write a new turn without these faults:\n"
            + bullets(error_line(e) for e in errors[:MAX_ERRORS])
        )
    return Prompt(
        [
            {"role": "system", "content": system_text()},
            {"role": "user", "content": "\n\n".join(parts)},
        ],
        turn_schema(number),
    )


MAX_ERRORS = 10


def error_line(error: RuleError) -> str:
    """Cut, because a message can quote what the AI wrote."""
    return f"{error.rule} ({error.path or 'turn'}): {error.message}"[:200]


def turn_schema(number: int) -> dict:
    """Only what every strict mode knows: types, enums and required fields."""

    def obj(**properties) -> dict:
        return {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }

    text, whole = {"type": "string"}, {"type": "integer"}
    option = obj(
        id={"type": "string", "enum": ["A", "B", "C"]},
        text=text,
        hint=text,
        effects=obj(uptime=whole, exposure=whole, evidence=whole, speed=whole),
        lesson=text,
    )
    return obj(
        turn={"type": "integer", "enum": [number]},
        title=text,
        mitre={"type": "string", "enum": list(MITRE_TECHNIQUES)},
        situation=text,
        logs={"type": "array", "items": text},
        options={"type": "array", "items": option},
    )
```

## Appendix B: `app/api/live.py`

**Changed while building the second half** (the code in the repo counts, and the listing below is the plan):
- *A run that is dropped.* `RunStore.add()` can't take the run's lock, because a slow save may hold it. So a request could start three drafts just after `stop()`, or move the kept draft out of the list during it, and their calls would go on without an owner. Now `LiveRun` also has its tasks and `dropped`, both used only in the event loop. `drop()` asks the loop to cancel them all, and `_start()` starts nothing for a dropped run.
- *A server that stops.* `_start()` also starts nothing after `aclose()`.
- *`Retry-After: 0`* means no pause. `error.retry_after or PAUSE` would have waited 2 seconds.
- *A start that gets 503.* The page asks `GET /api/live`. If live mode is gone, it shows "Live mode isn't available right now", and otherwise "Can't reach the server."
- *A live run opened from My runs* never shows lessons, also while the server still has them in memory. Otherwise the text "The debrief of a live run is not saved." would depend on the time.


In `RunStore`, `add(run, live=None)` stores it with the run and calls `stop()` on the one it drops, after the shared lock is free. `live(run_id, user_id)` returns it. `Run.waiting` is true if a run isn't finished and has no turn for its path. Reading calls `update(..., live.deliver)` only for a waiting run, so reading during a slow save still doesn't wait.

```python
"""Live turns: written in the background, never inside a request (live-ai spec, ADR 0014).

Two worlds meet here. Routes run in threads and own the runs. The calls run as tasks in
the server's event loop and only fill in a Draft. No task touches a run or its lock, and
no route waits for a task.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Literal

from app.game import RuleError, Run, Turn, TurnRejected, parse_turn
from app.llm import AIClient, AIError
from app.prompts import Theme, turn_prompt

logger = logging.getLogger(__name__)

MAX_CALLS = 12  # AI calls at once, for the whole server
WRITE_MAX = 60  # seconds for one turn: both attempts and every wait
PAUSE = 2  # seconds before the second attempt if the AI service was busy
PAUSE_MAX = 5
MAX_PRESSES = 3


class RetryRejected(Exception):
    """This turn cannot be tried again now. Nothing was changed."""


@dataclass(eq=False)
class Draft:
    """The turn after one path. The task sets `turn` or `failure` once, as its last step."""

    run: Run  # as it will be after the choice, still without this turn
    needed: bool = False  # the player waits for it, so it goes before the others
    turn: Turn | None = None
    failure: Literal["can_retry", "cannot_retry"] | None = None
    errors: tuple[RuleError, ...] = ()  # of the last rejected attempt
    presses: int = 0
    task: asyncio.Task | None = None  # used only in the event loop


class Places:
    """At most `count` calls at once. A free place goes to a needed draft first, and then
    to the one that has waited longest. Used only in the event loop.
    """

    def __init__(self, count: int) -> None:
        self._free = count
        self._waiting: list[tuple[Draft, asyncio.Future]] = []

    async def take(self, draft: Draft) -> None:
        if self._free:
            self._free -= 1
            return
        turn = asyncio.get_running_loop().create_future()
        entry = (draft, turn)
        self._waiting.append(entry)
        try:
            await turn
        except asyncio.CancelledError:
            if turn.done() and not turn.cancelled():
                self.give()  # it got the place and was cancelled at the same moment
            else:
                self._waiting.remove(entry)
            raise

    def give(self) -> None:
        # A cancelled one stays in the list until its task runs again.
        waiting = [entry for entry in self._waiting if not entry[1].done()]
        if not waiting:
            self._free += 1
            return
        entry = next((e for e in waiting if e[0].needed), waiting[0])
        self._waiting.remove(entry)
        entry[1].set_result(None)


class Writer:
    """Writes drafts in the background. One for the whole server, made in its event loop."""

    def __init__(self, client: AIClient, sleep=asyncio.sleep) -> None:
        self._client = client
        self._sleep = sleep
        self._loop = asyncio.get_running_loop()
        self._places = Places(MAX_CALLS)
        self._tasks: set[asyncio.Task] = set()  # a task without a reference can vanish

    # For routes, from any thread. Neither waits. The loop runs them in this order.

    def start(self, draft: Draft, theme: Theme) -> None:
        self._loop.call_soon_threadsafe(self._start, draft, theme)

    def stop(self, draft: Draft) -> None:
        self._loop.call_soon_threadsafe(self._stop, draft)

    async def aclose(self) -> None:
        """Cancel what is still being written. For the end of the server."""
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        await self._client.aclose()

    # In the event loop.

    def _start(self, draft: Draft, theme: Theme) -> None:
        draft.task = asyncio.create_task(self._write(draft, theme))
        self._tasks.add(draft.task)
        draft.task.add_done_callback(self._tasks.discard)

    def _stop(self, draft: Draft) -> None:
        if draft.task:
            draft.task.cancel()

    async def _write(self, draft: Draft, theme: Theme) -> None:
        try:
            async with asyncio.timeout(WRITE_MAX):
                if not await self._attempt(draft, theme):
                    await self._attempt(draft, theme, last=True)
        except TimeoutError:
            draft.failure = "can_retry"
            logger.warning("a live turn was not written in %s s", WRITE_MAX)
        except Exception as error:  # noqa: BLE001 - a bug must not leave the player waiting
            draft.failure = "can_retry"
            logger.error("a live turn failed: %s", type(error).__name__)

    async def _attempt(self, draft: Draft, theme: Theme, last: bool = False) -> bool:
        """One call. True if the draft is done, with a turn or a failure."""
        prompt = turn_prompt(draft.run, theme, draft.errors)
        try:
            await self._places.take(draft)
            try:
                answer = await self._client.complete(
                    prompt.messages,
                    temperature=prompt.temperature,
                    schema=prompt.schema,
                )
            finally:
                self._places.give()
            draft.turn = parse_turn(answer.text, len(draft.run.path) + 1)
            return True
        except TurnRejected as rejected:
            draft.errors = tuple(rejected.errors)
            rules = sorted({error.rule for error in rejected.errors})
            logger.warning("a live turn was rejected: %s", ", ".join(rules))
        except AIError as error:
            if not error.can_retry:
                draft.failure = "cannot_retry"
                return True
            if not last and error.kind in ("busy", "unavailable"):
                await self._sleep(min(error.retry_after or PAUSE, PAUSE_MAX))
        if last:
            draft.failure = "can_retry"
        return False


@dataclass(eq=False)
class LiveRun:
    """The drafts of one run, at most three. It lives and dies with the run in RunStore.
    Every method except failure() is called only while the run's lock is held.
    """

    writer: Writer
    theme: Theme
    drafts: dict[str, Draft] = field(default_factory=dict)  # by path

    def begin(self, run: Run) -> None:
        self._write(run, needed=True)

    def deliver(self, run: Run) -> Run:
        """The run with its next turn, if that is written. Then the turns after it are
        started, so they are only written for a player who has this one.
        """
        draft = self.drafts.get(run.path)
        if not run.waiting or draft is None or draft.turn is None:
            return run
        run = run.with_turn(draft.turn)
        self.drafts = {}
        if len(run.turns) < 3:
            for option in "ABC":
                self._write(run.choose(len(run.turns), option))
        return run

    def chosen(self, run: Run) -> Run:
        """After a choice: keep the draft for it, and throw the other two away."""
        kept = self.drafts.pop(run.path)
        self.stop()
        self.drafts = {run.path: kept}
        kept.needed = True
        return self.deliver(run)

    def retry(self, run: Run, turn: int) -> Run:
        draft = self.drafts.get(run.path)
        if not run.waiting or turn != len(run.path) + 1 or draft is None:
            raise RetryRejected("this turn is not waiting for a retry")
        if draft.failure is None:
            raise RetryRejected("this turn is being written")
        if draft.failure == "cannot_retry":
            raise RetryRejected("live mode is not available")
        if draft.presses == MAX_PRESSES:
            raise RetryRejected("no retry is left for this turn")
        self._write(run, True, draft.errors, draft.presses + 1)
        return run

    def stop(self) -> None:
        """Nobody will need these drafts."""
        for draft in self.drafts.values():
            self.writer.stop(draft)

    def failure(self, run: Run) -> tuple[bool, int] | None:
        """(can be tried again, presses left), or None while the turn is being written."""
        draft = self.drafts.get(run.path)
        if draft is None or draft.failure is None:
            return None
        left = MAX_PRESSES - draft.presses
        return draft.failure == "can_retry" and left > 0, left

    def _write(self, run, needed=False, errors=(), presses=0) -> None:
        # A new object for each press, so an old task cannot write into a new one.
        draft = Draft(run, needed, errors=errors, presses=presses)
        self.drafts[run.path] = draft
        self.writer.start(draft, self.theme)
```
