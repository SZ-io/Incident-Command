# Proposal

## Why

Finished runs are saved, but players cannot compare them (issue #18). The leaderboard needs a link on every screen, and #48 and #49 will each add another page. So the account row becomes a real menu now, once, together with the new look of the login screen.

## What Changes

- Add `GET /api/leaderboard`: the best run of each player, at most 20, for logged-in users only.
- **BREAKING** (spec only, nothing was built): the leaderboard lists one run per player, not every run.
- Add the leaderboard page at `#leaderboard`: the first three places large, the rest as rows.
- Replace the account row with a command bar: logo, Play, My runs, Leaderboard, badge, username and log out. On a phone only the icons stay.
- "Play" and "Back to the game" open the story list if the run of this tab is finished. Until now, "Back to the game" showed its debrief again. A run in progress still opens at the same turn.
- Give the login screen its split look, with two tabs instead of the text link. Its rules, messages, focus and password manager settings do not change.
- Add the approved design as `docs/mockup/leaderboard-menu-login.html`.

Out of scope: medals, the profile page and the profile picture (#48), the store (#49), the place of a player outside the top 20, filters by story or mode, and any change to the game screens below the menu.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runs`: the leaderboard has one row per player and says what a row holds and never holds. A new requirement covers its page. An opened saved run has the menu above it, not the account row.
- `accounts`: "Account row" becomes "Menu". The login screen has two tabs and a scene. An ended login returns to the leaderboard too.
- `game`: the leaderboard has its own address, and opening it does not change a run in progress. "Play" and "Back to the game" leave a finished run and open the story list.

## Impact

- Code: `app/db/runs.py`, `app/api` (`routes.py`, `saved.py`, `schemas.py`) and `app/web/static`. No change in `app/game`, `app/stories`, `app/auth` or `index.html`.
- API: one new route. The others do not change.
- Database: no new table, column, index or migration.
- Dependencies: none.
- Security header: unchanged. One test in `tests/test_web.py` must allow the SVG namespace, which looks like an outside URL.
- Privacy: every logged-in user can see the usernames of the top 20 players.
