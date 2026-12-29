# Design

## Context

See proposal.md for motivation and `specs/` for the exact behavior. This file repeats what the survey found, because the build runs in a session that has not seen it.

What exists now, on the branch `feat/login-ui` (made from `feat/auth`):
- **API** (`app/api/accounts.py`, done in #16, does not change):

  | Route | Body | Success | Errors |
  |---|---|---|---|
  | `POST /api/register` | `{username, password}` | 201 `{username}`, no token | 409 name taken, 422 broken rule |
  | `POST /api/login` | `{username, password}` | 200 `{token, username, expires_at}` | 401 wrong name or password, 422 malformed body |
  | `POST /api/logout` | none, with the token | 204, empty | 401 |
  | `POST /api/runs`, `GET /api/runs/{id}`, `POST /api/runs/{id}/choices` | as before, with the token | as before | also 401, checked before the run and the fields |
  | `GET /api/stories` | none | public | none |

  The token goes in `Authorization: Bearer <token>` and works for 24 hours or until logout. `username` in the answers is the name as typed at registration. Another user's run gives 404.
- **UI** (`app/web/static`, plain JavaScript modules, ADR 0008): `api.js` sends requests, `screens.js` builds screens from data with `el()` (plain text only), and `app.js` handles clicks, keys, the current run and `sessionStorage`. `show(game, screen, moveFocus)` replaces the whole content of `#game`, and focuses the first element marked by `focusTarget()`: a message if there is one, otherwise the heading.
- **Input rules** in `app.js`: `act(button)` ignores clicks while `busy`, and for 500 ms after a new screen. It disables all buttons, and nothing turns them on again except a new screen.

Found in the survey, partly by running code in headless Chrome with our exact page header:
- `request()` sends POST only if there is a body, and reads every success as JSON. Logout has no body, and `json()` on its empty 204 throws a `SyntaxError`.
- A token with a character that is not allowed in a header makes `fetch` throw. The UI would then say "Can't reach the server" forever.
- With `form-action 'none'`, the `submit` event still fires. If the code cancels it, there is no policy violation and nothing is added to the address.
- The click listener takes any `button`. A form's own submit button has no `data-act`, so `actions[undefined]` would throw.
- The story list is public, so the picker does not notice an expired token.
- `"😀😀😀😀".length` is 8 in JavaScript, but the server counts 4 characters.

## Goals / Non-Goals

**Goals:**
- #17, #18, #48 and #49 can add their pages without touching the token, the 401 case or the layout.
- No answer that arrives late can show one user's run to another.

**Non-Goals:**
- Any change to the API, `index.html` or the page's security header.
- Links for My runs, Leaderboard, Profile or Store. Only the space for them.
- A JavaScript test runner. ADR 0008 decides this again at #23.

## Screens

Exact words. The column is about 420px wide and centred. On a phone it is the same order at full width, and the bar wraps onto two lines. The bar has no OFFLINE badge here, because no run mode is chosen.

"Log in" mode, page title `Log in - Incident Command`:

```
● INCIDENT COMMAND // ACCESS                     STANDBY
--------------------------------------------------------
              [general message, only when there is one]
              Log in
              Username
              [______________________________]
              [field error]
              Password
              [______________________________]
              [field error]
              [ ] Show password
              [ Log in ]
              New here?  [ Create an account ]
```

"Create an account" mode, page title `Create an account - Incident Command`:

```
● INCIDENT COMMAND // ACCESS                     STANDBY
--------------------------------------------------------
              [general message, only when there is one]
              Create an account
              Username
              [______________________________]
              3-20 characters: A-Z, a-z, 0-9 and _
              [field error]
              Password
              [______________________________]
              8-64 characters. Spaces count.
              There is no password reset, so keep it safe.
              [field error]
              [ ] Show password
              [ Create account ]
              Have an account?  [ Log in ]
```

The account row, above the game window (`.win`) on every screen of a logged-in player:

```
[free space for later links]                    Dana  Log out
```

- Inputs are at least 48px high, with 16px text so that iPhones do not zoom in. "Log out" is at least 44px high.
- On a phone, later links can wrap onto a second line. A 20-character name must fit beside "Log out" at 360px.
- `screens.show` keeps scrolling to the top of `.win`, so on a phone the row does not take space from a new turn.
- Focus follows the existing rule: nothing on the first screen of a page load, unless there is a message; otherwise the message or the heading.

## The form

- A real `<form>` with `<label for>`. Both inputs have `id` and `name`, `username` and `password`, and are `required` only by our own check (`novalidate`).
- `autocomplete` is `username`, and `current-password` or `new-password`. The username also has `autocapitalize="none"` and `spellcheck="false"`.
- No `minlength`, `maxlength` or `pattern`. The first two count UTF-16 units, and `maxlength` silently cuts a pasted password.
- "Show password" is a checkbox that switches the input between `password` and `text`. Its listener is in `screens.js`, so it does not go through `act()`.
- A `submit` listener on `#game` always calls `preventDefault()` first, then returns if `busy`. It has no 500 ms wait, because a password manager can submit at once.
- The click listener takes only `button[data-act]`, so it skips the submit button.
- While waiting, the submit button says "Logging in..." or "Creating account...", both buttons are disabled and the inputs are read-only.
- After a failure, the form stays in place with its text, and its buttons work again.

## Checks before sending

| Mode | Username, after `trim()` | Password, never changed |
|---|---|---|
| Create an account | `/^[A-Za-z0-9_]{3,20}$/` | `[...password].length` from 8 to 64 |
| Log in | not empty | not empty |

If both fields are wrong, both errors are shown and the focus goes to the username.

## Messages

| When | Exact text | Where, and focus |
|---|---|---|
| Username rule, register | "Use 3-20 characters: A-Z, a-z, 0-9 and _." | Username error, username |
| Password rule, register | "Use 8-64 characters." | Password error, password |
| Empty username, log in | "Enter your username." | Username error, username |
| Empty password, log in | "Enter your password." | Password error, password |
| 401 on `/login` | "Wrong username or password." | General, password with its text selected |
| 409 on `/register` | "This username is taken. Choose another, or log in if it is yours." | Username error, username |
| 422 on either route | "The server did not accept this username or password. Check the rules." | General, username |
| No answer (status `null`), log in | "Can't reach the server. Try again." | General, the message |
| No answer, register | "Can't reach the server. Try again. Your account may already exist." | General, the message |
| Any other status | "The server had a problem. Try again." | General, the message |
| Registered, then the login failed in any way | "Your account was created. Log in to continue." | "Log in" mode with both fields filled in, the message |
| 401 on a run route | "Your login has ended. Log in again to continue." | "Log in" mode, the message |
| 401 on a choice | The line above, plus " That choice was not counted." | "Log in" mode, the message |
| Logged out | "You are logged out." | "Log in" mode, the message |
| Logout got no 204 or 401 | "You are logged out in this tab. The server could not be reached, so this login ends by itself within 24 hours." | Replaces the line above, focus does not move |

A field error is linked to its input with `aria-describedby`, next to the hint, and sets `aria-invalid`. General messages that appear without a new screen are also written to the `#status` line, so screen readers hear them. A new submit clears all old messages.

The game's own messages ("Can't reach the server." with "Try again", and the others) do not change.

## Ended login: 401 on each screen

Any 401 on a request that carried the token deletes the saved login and keeps the saved run. The login screen follows.

| Screen | What brings the 401 | Extra text | After the same user logs in | After another user logs in |
|---|---|---|---|---|
| Story picker | "Start incident". The list itself is public | none | The picker. No run starts | The picker |
| Loading | The start request; the login screen comes at once | none | The screen from before the start: picker, debrief or lost run | The picker |
| A turn | A choice | "That choice was not counted." | The same turn with its last movement | The picker, saved run deleted |
| A turn | A refresh, or "Try again" | none | The run as the server has it | The picker, saved run deleted |
| Debrief | A refresh, or "Play again" | none | The same debrief | The picker, saved run deleted |
| Lost run | "Start a new run" | none | The lost run screen | The picker, saved run deleted |

- "That choice was not counted." is always true: the server checks the token before the run.
- A choice that gets 409 loads the run again. If that request gets 401, the extra text is not shown.
- If the server no longer has the run after the login, the lost run screen is shown, as today.

## Logout order

1. "Log out" goes through `act()`, so it is ignored while `busy`.
2. `api.logout()` takes the token, deletes the saved login, and starts `POST /api/logout` with that token and `keepalive: true`, so closing the tab does not stop it.
3. `forget()` deletes the saved run and the run in memory.
4. The login screen appears with "You are logged out." The action does not wait for the reply, so the next user can log in at once.
5. If the reply is 204 or 401, nothing more happens. On anything else, the message is replaced, but only if "You are logged out." is still on the page.

While a request is on its way, `act()` has already disabled every button. The loading screen is drawn after that, so its account row must be drawn with "Log out" disabled.

## Page load order

1. `api.js` reads the saved login. It counts only if the token matches `/^[\w-]+$/` and the username is a non-empty string. Otherwise it is deleted.
2. `app.js` reads the saved run and its owner. A damaged run is deleted, as today.
3. No login: the login screen. The saved run stays until someone logs in.
4. A login: `enter()`. It deletes the saved run if its owner is not this user or is missing. Then it loads the run, or the picker if there is none.
5. A 401 while loading the run: the table above.

## Files and functions

**`api.js`**: the only file that knows the token.

| What | Notes |
|---|---|
| `let login` | `{token, username}` or null. Saved in `sessionStorage` under `incident-command-login`. If storage is blocked it stays in memory, so the game works until a refresh |
| `request(path, {body, method, ...})` | `method` is POST if there is a body, otherwise GET, unless given. Adds `Authorization` if there is a login. A 204 returns nothing. On 401 it deletes the login if the request carried that same token |
| `register(username, password)` | Sends the request. Saves nothing |
| `logIn(username, password)` | Saves the token and the username from the answer |
| `logOut()` | Deletes the login first, then sends. Returns a promise of true for 204 or 401, and false for anything else. It never rejects |
| `username()` | The logged-in username, or null |

A 401 from `/login` never deletes a login, because the login screen is shown only when there is none. The 15-second timeout stays for every request.

**`screens.js`**

| What | Notes |
|---|---|
| `access(mode, {username, password, message})` | `mode` is `"login"` or `"register"`. Returns `title`, `content`, and three functions in the style of `loading()`: `waiting()`, `fail({general, username, password, focus})` and `notice(from, to)`, which replaces the general message only if it is still `from` and on the page. Mode buttons have `data-act="access"` and `data-mode` |
| `accountRow(username, disabled)` | The username and a "Log out" button with `data-act="logout"` |
| `topBar(mode, ...)` | No badge when `mode` is null |
| `show(game, screen, moveFocus, username)` | Puts the row above `.win` when there is a username. The row is disabled for a screen with `waits: true`, which `loading()` sets |

**`app.js`**

| What | Notes |
|---|---|
| `USERNAME`, `PASSWORD_MIN`, `PASSWORD_MAX` | The browser's copy of the rules in `app/auth/accounts.py` |
| `showAccess(mode, options)` | Shows the login screen and keeps it as the current form |
| `submit(form)` | Checks, sends, and shows the messages. For register it calls `register`, then `logIn`. The password is only in local variables |
| `enter()` | The owner check, then `loadCurrent()` |
| `loginEnded(extra)` | Shows the login screen with the message |
| `logOut()` | The logout order |
| `start`, `choose`, `loadRun` | A new branch for 401 calls `loginEnded` |
| `owner`, `accept`, `save`, `forget`, `restore` | `accept` sets `owner` to `api.username()`; the saved run gets a `user` field |
| The `keydown` listener | Also returns if the event comes from an `input` |

**`style.css`**: the form and the row, in the colors that exist. Nothing else changes.

## Decisions

All 13 were approved after the survey.

1. **One screen with two modes.** The fields are the same, so two screens would repeat code.
2. **The login screen comes first, not the public picker.** The picker's only button needs a login. The API's story list stays public.
3. **No second password field.** "Show password" catches typing errors, and the hint says that there is no password reset. A second field is more typing, above all on a phone.
4. **Spaces around the username are removed, and the password is never changed.** Phone keyboards add a space after a word, and a username cannot contain one. In a password, spaces count (`accounts` spec).
5. **Both fields keep their text after a wrong login.** The player can show the password and fix one letter. Clearing it would force typing everything again.
6. **The account row is above the window, not inside the bar.** In the war room the bar already holds the name, the badge, the turn and SEV-1 ACTIVE, and four links come later.
7. **The server decides when a login has ended, and `expires_at` is ignored.** A wrong clock on the computer could lock a player out. The cost: an expired login is noticed only at the next request that needs it.
8. **After an ended login, the player returns to the last saved screen, and no start or choice is repeated.** Nothing happens that the player did not press. It is also the existing rule for a refresh and for "Try again".
9. **Another user's login deletes the saved run.** The server would answer 404 anyway, but the lost run screen would show a run that is not theirs. The username identifies the owner, because names are unique and always come back as registered.
10. **Logout clears the tab first and has no confirm step.** It then works without a server, and the next user never sees the run. A run has only three turns, so a wrong click costs little. The run cannot be opened again, because the browser no longer has its ID.
11. **"Log out" waits for a request that is on its way,** at most 15 seconds. Otherwise a late answer could bring the old run back after logout.
12. **My runs moves to #17 and the leaderboard page to #18.** Each page is built with its own data. The text of #19 is changed to match, otherwise it would close with half of its "Done when" missing.
13. **The screens are checked by hand in Chrome.** This follows ADR 0008. Python tests cover the rules and the token's place in the code.

## Worked example

One tab, story `cicd-token-leak`:

| # | Who | Does | Screen | Saved in the tab |
|---|---|---|---|---|
| 1 | Dana | Opens the page | "Log in" | nothing |
| 2 | Dana | Creates `Dana` / `correct-horse` | Picker, "Dana" and "Log out" | login |
| 3 | Dana | Starts, and chooses A | Turn 2: uptime 90 (−5), exposure 20 (+10), evidence 70 (+20), speed 60 (+10) | login, run of Dana |
| 4 | Dana | Refreshes | The same Turn 2 with the same movement | the same |
| 5 | Dana | Logs out | "You are logged out." The old token gives 401 | nothing |
| 6 | Omer | Logs in | Picker, "Omer" | login of Omer |

If Dana's token expires after step 4 and Dana chooses B, the login screen says "That choice was not counted." Dana logs in and is back in Turn 2. If Omer logs in instead, Omer gets the picker and Dana's run is deleted from the tab.

## What later issues use

- **#17:** a "My runs" link in the row, and `debrief(run, null)` for a saved run. Until then, logging out loses a finished result.
- **#18:** a "Leaderboard" link. A request through `request()` already carries the token, and a 401 calls `loginEnded()`.
- **#48, #49:** the medal and the points balance fit beside the username.
- **#31:** the token and the passwords travel as they are, so the app must be served over HTTPS only.

## Risks / Trade-offs

- [Chrome's "Duplicate tab" and "Reopen closed tab" copy `sessionStorage`] → Logout ends the token for every copy, but a copy keeps the last screen until its next request. SECURITY.md says so.
- [Logout without a server leaves the token working for up to 24 hours] → The browser no longer has it, and the message says so.
- [The rules exist in two places] → A Python test compares them.
- [No automatic test covers the 401 paths] → They are written as a list of Chrome checks in tasks.md. #23 decides about browser tests.
- [A script injected into the page could read the token] → Accepted in ADR 0009.
- [The username alone identifies the owner] → A deleted and registered-again name would match, but then the server answers 404. Accounts cannot be deleted today.

## Migration Plan

No data changes. The PR for this branch is based on `feat/auth`; CI runs on every PR, whatever its base. Merge #52 first, point this PR at `main`, and merge it right after. To go back, revert both.
