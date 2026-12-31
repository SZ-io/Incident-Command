# Incident Command: intent

Sources: `docs/Incident_Command_Design_v5.pdf` (the design) and the project decisions. Exact behaviour is in `openspec/specs/`; if this file and a spec disagree, the spec wins.

## Problem

Incident response means making quick decisions with no perfect answer: stopping a leak fast may take the service down or destroy evidence. It is hard to practise this without a real incident. Incident Command lets people practise in a short game and explains the result of their choices.

## Players

- People learning about production and security incidents, playing as the Incident Commander.
- Course staff, who need to run, test and grade the project, including without an API key.

## Goals

- A full run takes about 90 seconds: three turns, three options each.
- Every option is a trade-off between uptime, exposure, evidence and speed.
- In live mode the story follows the player's real choices, with almost no waiting between turns.
- Code validates every turn and computes the score, so the same path always gives the same score.
- The game is fully playable offline, at no cost.

## Scope

- Registration, login, saved runs, "My runs" and a leaderboard with the best run of each player, top 20, for logged-in users
- Medals that code awards from saved runs, a profile page with a picture, and one medal shown next to the username on the leaderboard
- A store with pictures and frames, bought with points from finished runs, and two secrets that runs unlock; no real money
- Live AI runs with next-turn prefetch, one automatic retry, a retry button (at most 3 presses per turn, and 3 for the debrief) and an AI debrief
- Offline mode, always available, with 2-3 stored stories, written with Claude Code at build time and checked by the validator
- Four meters, score and rank, computed by code
- 9 allowed MITRE ATT&CK techniques
- A limit of 10 live runs per user per UTC day, and a $5 spend cap on the OpenRouter key
- Retro "War Room" browser interface with a loading screen
- A script that generates 30 turns for a quality test (pass: at least 27 valid on the first attempt) and manual review, with failure rates recorded in the docs
- Free hosting, README and docs

## Out of scope

- AI deciding or changing the score
- Switching silently from live mode to an offline story
- Generating offline stories while the app runs
- Runs longer or shorter than three turns
- Anything not listed under Scope, such as multiplayer, password reset or social login

## Course requirements

None of these is complete yet. Registration, login, private runs, saved runs, "My runs", the leaderboard, medals, the profile and the store work in the API and the browser, and an offline run can be played there. "Where it is met" names the spec and the package.

| Requirement | Where it is met | Proven by |
|---|---|---|
| Database | Postgres stores users, finished runs and purchases: `accounts`, `runs` and `store` specs, `app/db` | Checks 2, 5 |
| API | FastAPI routes for accounts, runs and the leaderboard: all specs, `app/api` | Checks 1, 3, 4, 11 |
| Login | Hashed passwords and expiring tokens: `accounts` spec, `app/auth` | Checks 1, 2, 3, 4 |
| Runs per user | Each run belongs to one user, and "My runs" is private: `runs` spec, `app/db`, `app/api` | Checks 5, 6 |
| Leaderboard | One row per player, sorted by score, highest first: `runs` spec, `app/db`, `app/api` | Check 7 |
| Testable "done" | 12 numbered checks, each one scenario in a spec: `openspec/specs/`, `tests/` | Checks 1-12 pass |

## Conflicts between the design and the decisions

The specs follow the decisions.

1. **Meter changes over 25:** design section 4 says code "limits" them; the decision is to reject the turn.
2. **Debrief mockup score:** it shows 78, rank A. Equal weights for its meters (62, 85, 80, 66) give 73.25, which rounds to 73, rank B.
3. **Turn 2 mockup IP address:** it shows 185.220.101.44, which the validator must reject.
4. **Accounts and saved data:** the design's scope has no login, database, saved runs or leaderboard. The checks add them.
5. **Offline mode:** the design uses it when there is no key or after grading. The decision is that players can always choose it.
6. **Turn format:** the design's data format has no title or option hints, but its mockups show them. The decision is to add both.
7. **Log source:** the Turn 2 mockup shows the source `backup job`. The decision is that a source has no spaces, so a missing source can be detected.
8. **Offline branches:** the design's data format puts `next` inside a turn. The turn format allows no extra fields, so a story file has no `next`. Each turn is stored under the choices that lead to it, such as `AB`.
9. **Starting meters:** the design's data format puts a `start` block in each story. The decision is that every run starts from the same meters, fixed in code, so story files have no `start`.
10. **Offline debrief:** the design's debrief has "went well" and "to improve". The decision is that an offline debrief is one list of the three chosen lessons, because one lesson often covers both.

## Confirmed readings

The design wording was unclear here. These readings are confirmed and used in the specs.

1. **Trade-off:** the design says an option "raises" one meter and "lowers" another. The spec says improves and worsens, because lower exposure is good.
2. **Length limits:** the design says "about" 60 and 15 words. The spec uses them as exact limits for the situation (under 60 words). Since 2026-12-31 an option text can have 18 words, a hint 12 and a lesson 40: AI models can't count words exactly, the design says "about", and the character limits already keep the texts short.
3. **IP ranges:** the design names two reserved ranges. The spec allows only those, so 192.0.2.x and private addresses such as 10.0.0.5 are rejected.

## Open questions

None of the listed questions is still open; the answers are in the specs.

One choice waits for a test: the OpenRouter model will be the cheapest one that passes the 30-turn quality test (at least 27 of 30 turns valid on the first attempt).
