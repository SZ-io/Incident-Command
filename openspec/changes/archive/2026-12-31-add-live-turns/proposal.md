# Proposal

## Why

The game can only be played with three stored stories. Live mode, where an AI writes each turn from the player's real choices, is the main goal of M3 and has no code yet. This change covers #21, #22, #23 and #24 together, because the client, the prompt, the live turn and the prefetch only work as one.

## What Changes

- **Client (#21):** one async client for OpenRouter with a limit of 20 seconds, eleven kinds of errors, and no way for the key to reach an error, a log or an answer. New setting `OPENROUTER_MODEL`. A manual command sends one tiny request.
- **Prompt (#22):** a pure function builds the prompt of a turn from the rules in the code, the earlier turns, the choices and the meters. Code picks the company, the incident and, for each turn, the letter of the sound option and the ideas of the two mistakes at random.
- **Validator:** a limit on characters for every text, hidden addresses such as `ip-10-0-3-17` and `185 dot 220` are rejected, and T1566 Phishing is allowed. An option text can have 18 words, a hint 12 and a lesson 40, because the AI can't count words exactly. This holds for stored stories too, and all three pass unchanged. **BREAKING** for turns only: a log line can have 140 characters, not 160.
- **Live runs (#23):** with a key, the story list also offers a live incident. The turns are written in the background, and the page asks every second whether the turn is ready. New: `GET /api/live`, `POST /api/runs/{id}/retry`, `mode` in the start request, and the run statuses `writing` and `failed`.
- **Prefetch (#24):** while the player reads Turn 1 or 2, the next turn is written for all three options. At most 12 AI calls run at once on the whole server.
- **Docs:** README, `.env.example`, architecture, how-it-works, SECURITY.md, CLAUDE.md, the roadmap, and ADR 0013 and 0014.

Not included: the AI debrief (#25), the daily limit (#26), the quality test (#27) and the AI extras (#63). Until #25, a live run ends with the lessons of the three choices, like an offline run. Until #26, live mode isn't ready for a public server, and the README says so.

## Capabilities

### New Capabilities

None. Live turns belong to `live-ai`, which already exists.

### Modified Capabilities

- `live-ai`: live turns, prefetch, retry and key safety get exact rules. New: when live mode is offered, the background writing, waiting, errors that a retry can't fix, the limit on calls at once, the price limit, what is logged, and the debrief until #25.
- `validation`: character limits, hidden addresses, T1566, the full contents of the prompt, and the variety of live incidents.
- `game`: the loading screen and the lost run screen for a live run.
- `server-limits`: no AI call while holding a database place, a thread or a run's lock. `GET /api/live` needs no place.

## Impact

- **Code:** `app/llm` and `app/prompts` (both empty today), the new `app/api/live.py`, and changes in `app/api` (routes, schemas, store, saved), `app/game` (validator, run), `app/main.py` and `app/web/static` (`api.js`, `app.js`, `screens.js`).
- **API:** two new routes. The run gets the field `failure` and two new statuses. Offline requests work as before.
- **Dependencies:** httpx moves from the development tools to the app. No new package.
- **Database:** no migration. The table `runs` already has the mode `live` with an empty story ID.
- **Money:** a normal run makes 7 AI calls and costs about 0.2 cents at today's listed price, at most 1 cent at the price limit. The worst run makes 32 calls and costs at most about 11 cents.
