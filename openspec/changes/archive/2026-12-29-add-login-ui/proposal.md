# Proposal

## Why

Since #16, every run needs a login, and the browser has no way to log in, so the browser game cannot be played (issue #19). #16 is finished on `feat/auth` (PR #52) and waits for this change, so that `main` is never unplayable for long.

## What Changes

- Add a login screen with two modes, "Log in" and "Create an account". Registering logs the player in without typing anything twice.
- Check the username and password rules in the browser before sending. The server stays the authority.
- Show one clear message for every answer: a wrong login, a taken name, a broken rule, no connection and a server problem.
- Show the username and "Log out" above every screen of a logged-in player, with free space for later links.
- Lead an ended login back to the login screen, and then back to the same run for the same user. A different user never sees that run.
- Log out by clearing the tab first, so it also works when the server cannot be reached.
- Keep the login in the browser tab: it survives a refresh, and a new tab needs a new login.

Out of scope: My runs (#17), the leaderboard (#18), the profile (#48), the store (#49), password reset, "remember me", browser tests in CI, and any API change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `accounts`: new requirements for the login screen, the checks before sending, the messages, the password field, the login kept in the tab, the account row, an ended login and logging out in the browser.
- `game`: new requirements for who owns the run saved in a tab and for a login that ends during a run. "Page refresh" now needs a login, "Loading screen" covers a login that has ended, and "A choice is final" says that typing in a form is never a choice.
- `runs`: "Login required to play" now says that the browser shows the login screen first, while the story list stays public in the API.

## Impact

- Code: `api.js`, `app.js`, `screens.js` and `style.css` in `app/web/static`. No change in `index.html`, the page's security header or any Python package.
- Tests: `tests/test_web.py`. The screens are checked by hand in Chrome (ADR 0008).
- API, database, dependencies and environment variables: no change.
- Docs: `README.md` with its screenshots, `CLAUDE.md`, `SECURITY.md`, `docs/how-it-works.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/intent.md`, ADR 0009 and the ADR index.
- Issues: #19 covers only login, registration and logout. The My runs page moves to #17 and the leaderboard page to #18.
