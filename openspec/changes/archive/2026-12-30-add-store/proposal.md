# Proposal

## Why

A finished run gives a score and sometimes a medal, but nothing to spend, so there is little reason to play again once the medals are earned. A store turns every score into points, and points into pictures and frames that other players see. This is issue #49, with the approved design in `docs/mockup/store.html`.

## What Changes

- **Points.** A finished live run earns its score. An offline story earns only what a run adds to the player's best score in it. Code works the points out from the saved runs, so older runs count and nothing is stored. The debrief shows "+N points".
- **Store page** at `#store`, the fifth page of the menu: the balance, 12 pictures, 4 frames and two secrets. Buying takes two presses.
- **Purchases** in a new table. An item is bought once, and the balance can never become negative, also when two purchases arrive at the same moment.
- **Frames.** One frame, or none, around any picture, an upload or the first letter. It is shown in the menu, on the profile and on the leaderboard.
- **Bought pictures** are chosen like the ready-made ones, in the store or on the profile page.
- **Two secrets that are not for sale,** a picture and a frame. Finished runs unlock them. Until then the player sees only "???". The debrief shows "Secret unlocked" on the run that did it.

Out of scope: refunds, gifts, real money, sales, more stories (#28) and live runs (#23).

## Capabilities

### New Capabilities

- `store`: points, the items and their prices, purchases, frames, the two secrets and the store page

### Modified Capabilities

- `accounts`: the menu has Store and a frame around the badge; an ended login and logging out cover the store
- `game`: the debrief shows points and unlocked secrets; the store has an address and does not touch a run in progress
- `profile`: bought and unlocked pictures can be chosen, and the page shows the frame
- `runs`: the leaderboard shows frames, and hides the name of a secret from players who have not unlocked it

## Impact

- **Database:** migration `0005` adds the column `users.frame` and the table `purchases`. Run it before the new version starts.
- **Code:** new `app/game/points.py`, `app/game/items.py`, `app/db/purchases.py`, `app/api/shop.py`, and changes in `app/db`, `app/api` and `app/web/static`. 13 new drawings.
- **API:** four new routes under `/api/store`. New fields in the answers of login, the profile, the leaderboard and a finished run. No field is removed.
- **Dependencies and security header:** no change.
- **Docs:** `README.md`, `CLAUDE.md`, `SECURITY.md`, `docs/how-it-works.md`, `docs/architecture.md`, `docs/intent.md`, `docs/roadmap.md`, ADR 0011 and a screenshot of the store.
