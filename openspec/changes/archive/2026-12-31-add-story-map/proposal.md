# Proposal

## Why

Each offline story has 27 endings, but a player sees no trace of the ones still to find, so there is little reason to try another path. Rare moments, such as the first rank S, look the same as common ones. This is issue #62, with the approved design in `docs/mockup/story-map.html`.

## What Changes

- **Story map** at `#story-map`, opened from the story list and from "My runs". It shows a small tree for each offline story: found endings with their rank, reached situations, and "?" for the rest. A click or key press on a point opens a small window with details.
- **One new route** gives the logged-in player their own map of all stories. It is worked out from saved offline runs. The server sends nothing about parts that the player has not reached.
- **Five rare unlocks** get a short animation over the debrief, once, right after the choice that finished the run: You're fired, Perfect command, Casebook, The boss and Legend frame. Common medals keep today's look.
- **Sounds** made by code: the start of an incident, a choice, a common medal, and one for each rare unlock.
- **A mute button** in the menu. This browser remembers it. On a phone the menu becomes as wide as the screen, because one more button does not fit today.

Out of scope: a map for live runs, new medals, items or stories, sound files, and any change to scores, ranks, points, medal rules or the store.

## Capabilities

### New Capabilities

- `story-map`: what the map shows, what the server may send for it, and how the page is used
- `sounds`: which events have a sound, when nothing may sound, and the mute button

### Modified Capabilities

- `game`: rare unlocks in the debrief; the story map has an address and does not touch a run in progress
- `accounts`: the menu has a mute button; an ended login covers the story map
- `profile`: the secret medal stays out of the page files, and its text comes with the unlock
- `store`: the same for the two store secrets

## Impact

- **API:** new `GET /api/story-map`, and a new list `unlocks` in the result of a finished run. No field is removed.
- **Code:** new `app/api/story_map.py`, `app/api/rare.py`, `app/web/static/map.js` and `app/web/static/effects.js`. Changes in `app/api` (`routes.py`, `saved.py`, `schemas.py`) and in `app.js`, `api.js`, `screens.js` and `style.css`.
- **Tests:** `tests/test_web.py` forbids `localStorage` in every script. It gets one exception, for the mute setting in `effects.js`.
- **Not changed:** the database, the dependencies, the security header, `app/game`, `app/llm`, `app/prompts` and the validator.
- **Docs:** `docs/how-it-works.md`, `docs/architecture.md`, `README.md` with a picture, `CLAUDE.md` and `docs/roadmap.md` (#62 and #63).
