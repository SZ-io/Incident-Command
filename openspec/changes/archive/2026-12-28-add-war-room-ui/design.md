# Design

## Context

See proposal.md for motivation and `specs/game/spec.md` for the exact behavior. `docs/mockup/screens.html` is the approved design: open it in a browser for the look, texts and phone layout. It is a reference, not running code. Its "Jump to" control, its embedded story and its `innerHTML` rendering are not copied.

The API exists and does not change (`app/api/schemas.py`). A run response has `id, mode, status, story {id, title}, path, meters, turn, result`. `turn` is null when finished and `result` is null while playing. `app/web` is empty, and runs live in server memory, so a restart loses them.

## Goals / Non-Goals

**Goals:**
- One place each for requests, drawing and game flow, so #13, #19 and #23 add to this code without a rewrite.
- One rule that decides what to show after a choice, a refresh, a 409 or a lost reply.

**Non-Goals:**
- The loading and debrief screens, login, leaderboard, live AI and API changes.
- Automated tests of JavaScript behavior.

## Files

| File | What it does |
|---|---|
| `app/web/routes.py` | `GET /`: returns `index.html` with the security headers |
| `app/web/__init__.py` | Exports `router` and `STATIC`, the path of the static folder |
| `app/web/static/index.html` | Empty shell: one `<main>`, one screen-reader status line, a `<noscript>` message |
| `app/web/static/style.css` | The mockup's CSS without its review controls, plus `@font-face` |
| `app/web/static/api.js` | The only file that calls `fetch`: list stories, start, read, choose. 15-second timeout. Throws one error type with the HTTP status, or none for a network error |
| `app/web/static/screens.js` | Builds each screen from data with one small helper that sets `textContent`. No fetch, no stored state |
| `app/web/static/app.js` | Current state, movement rule, `sessionStorage`, clicks, keys and moves between screens |
| `app/web/static/fonts/` | IBM Plex Mono 400, 500, 700 and IBM Plex Sans 400, 600 as Latin `woff2` files, with their OFL license |
| `app/main.py` | Includes the web router and mounts `/static` |

The scripts are ES modules, loaded with `<script type="module">`. Only `static/` is mounted, so Python files are never served.

## Screen states

| Screen | Request | Uses from the reply | Moves to |
|---|---|---|---|
| Picker | `GET /api/stories` | `title`, `intro`, `id` | Start: Turn 1 |
| Start | `POST /api/runs` `{story_id}` | the run | Turn 1; on 404, reload the picker |
| Turn 1-3 | `POST /api/runs/{id}/choices` `{turn, option}` | the run | `playing`: next turn; `finished`: end screen |
| End | none | `meters`, `result.score`, `result.rank` | "Play again" (same story) or "Choose a story" |
| Lost run | none | | "Start a new run" (same story) or "Choose a story" |

Replies that change the path:
- **409 on a choice:** `GET /api/runs/{id}` and show the run with the message. For a finished run, leave out "This is the current turn."
- **404 on a run:** the lost run screen.
- **422 on reading a run at page load:** the saved ID is damaged; treat it like 404.
- **Network error, timeout, 5xx, or any other status:** the "Can't reach the server." message with "Try again". On a run, this reads the run. On the picker, it loads the list.

**End screen until #13:** "INCIDENT CLOSED", the meters with their last movement, the "You chose" line, "Final score 90 / 100 · Rank S" and two buttons. No lessons or path. It is one function in `screens.js`, which #13 replaces. #13's loading screen goes between Start and Turn 1.

**Mapping details:**
- The badge comes from `mode`: OFFLINE or LIVE AI.
- A log line that does not match `[time] LEVEL source: text` is shown plain.
- "Choose a story" clears the saved run.

## The movement rule

The page keeps two run states: `run`, the one on screen, and `previous`, the one before the last choice, or none. When a new state `next` arrives from any request:

- `next.path` equals `run.path`: keep `previous`.
- `next.path` is `run.path` plus one letter: `previous` becomes the old `run`.
- Anything else: `previous` becomes none.

Then `run` becomes `next`. If there is a `previous`, the screen shows `run.meters` minus `previous.meters`, and the text of the option in `previous.turn.options` whose ID is the last letter of `run.path`. If not, it shows neither.

## Page refresh

`sessionStorage` holds one key, `{run, previous}`, saved each time a state is shown. The run ID and story ID come from `run`. At page load, if the key exists, the page reads the run from the API and applies the rule above. The API's answer is always the one shown.

This covers a refresh in the middle of a choice: the saved `run` is one letter behind, so the rule finds the movement. A key that cannot be parsed is removed and the picker is shown. If `sessionStorage` is not available, the game works but a refresh returns to the picker.

## Input and double clicks

1. A choice sets a `busy` flag before the request, disables the options and highlights the chosen one for at least 280 ms, as in the mockup.
2. After any new screen appears, clicks and keys for choices and end-screen buttons are ignored for 500 ms. Locally a reply takes a few milliseconds, so the second click of a double click would otherwise land on the next turn. The server would accept it as a valid choice.
3. Keys: ignore `event.repeat` and Ctrl, Cmd or Alt. Use `event.key` if it is a Latin letter; otherwise use `event.code` (`KeyA`, `KeyB`, `KeyC`), so a Hebrew layout works and AZERTY still follows the printed letter.

## Security header

`GET /` sends:

```text
Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'
X-Content-Type-Options: nosniff
```

There are no inline scripts, `style` attributes or outside URLs. JavaScript sets bar widths through `element.style.width`, which this policy allows, and colors through CSS classes. In browsers with Trusted Types, the last rule makes assigning text to `innerHTML` throw an error. The header is on the page only, so FastAPI's `/docs` still works.

## Accessibility

- Options are real buttons. On a new screen, focus moves to its heading; on an error, to the message. On first load, focus does not move.
- The meters and the "You chose" line come before the heading, so focus skips them. The permanent status line reads them out: "You chose A. Uptime 90, down 5, worse. ..."
- Each change has a sign and hidden "better" or "worse" text, so color is never the only signal.
- With reduced motion, the bars change without animation.
- The mockup hides the whole key hint on touch screens. Hide only the part about keys and keep "A choice is final."

## Decisions

All 13 were approved after the survey.

1. **Plain files, no build step.** Few screens and nothing extra to install. A framework was rejected: it adds Node and a build to CI and deployment. Recorded in ADR 0008.
2. **`textContent` plus the security header.** Two layers, and AI text (#23) will use the same code. Escaping into `innerHTML`, as in the mockup, was rejected: one forgotten call is a hole.
3. **Fonts in the repo.** The game works offline, sends nothing to Google, and the header stays strict.
4. **The run is kept in `sessionStorage`, not in the URL.** Until #16, anyone with a run ID can play that run, so it stays out of links and history. `localStorage` was rejected: two tabs would overwrite each other.
5. **Meter movement and "You chose" survive a refresh.** The same rule also handles 409 and lost replies.
6. **Ignore choices for 500 ms after a new turn.** The server cannot detect this kind of double click.
7. **After a network error, read the run and never resend.** The choice may already have been counted.
8. **The end screen shows only meters, movement, score and rank until #13.** It completes the run with little throwaway work.
9. **"A choice is final." stays visible on phones.** There is no confirm step, so every player must see it.
10. **A, B and C work with a Hebrew layout.** Otherwise the keys appear broken.
11. **No Playwright now.** These screens can be checked by hand, and it adds a browser download to CI. Decide again at #23, when retries and prefetch races make hand checks weak.
12. **ADR 0008, and a change to "Raw exposure".** The old text allows only the score and the debrief to reverse exposure, which conflicts with the approved colors.
13. **Merge #16 and #19 close together.** After #16 runs need login, so the browser game cannot be played until #19 adds the login screen.

## Worked example

Story `cicd-token-leak`, Turn 1, choice A: `POST /api/runs/{id}/choices` with `{"turn": 1, "option": "A"}`.

| Meter | Before | After | Shown | Bar |
|---|---|---|---|---|
| Uptime | 95 | 90 | −5 red | green |
| Exposure | 10 | 20 | +10 red | green (100 − 20 = 80) |
| Evidence | 50 | 70 | +20 green | amber |
| Speed | 50 | 60 | +10 green | amber |

The screen also shows "You chose A: Isolate runner 07 but keep it switched on for evidence", TURN 02 / 03, OFFLINE, "The intruder is reading your backups" and "T1530 Data from Cloud Storage".

Two full paths for checking: A, A, C ends at 95 / 0 / 95 / 70, score 90, rank S. A, B, B ends at 100 / 60 / 65 / 25, score 58, rank C.

## Risks / Trade-offs

- [No automated test covers the JavaScript behavior] → Each behavior has its own hand check in tasks.md. pytest checks the header, the files, and that the scripts use no HTML-writing calls.
- [Only one story exists] → The picker with several stories is checked with temporary copies outside the repo.
- [Single-letter keys can misfire for people who use speech input] → Accepted; the keys are an approved part of the design.
- [After a deployment, a browser may use an old cached script] → Not deployed yet; #31 decides on cache headers.
- [The spec says a finished run shows its path and debrief, and this change does not] → #13 completes it.
