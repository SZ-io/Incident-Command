# Design

## Context

See proposal.md for motivation and `specs/` for the exact behavior. The build runs in a session that has not seen this survey, so this file repeats what it needs.

The approved design is `docs/mockup/leaderboard-menu-login.html`: open it in a browser. It decides the look. Where this file differs from it, follow this file: the list is under "Where the build differs from the design file".

What exists now, on `feat/leaderboard` (made from `main` at ef5b1db):
- **Database:** `Run` in `app/db/models.py` has everything the leaderboard needs. `app/db/runs.py` has the queries for finished runs, and its first line says that every read needs the user ID. The leaderboard is the first exception.
- **API:** `saved.py` has `story_name(record, story)`, which gives the ID and title of My runs. `schemas.py` has `StoryName`.
- **Browser:** `screens.show()` puts `accountRow()` above the screen. `act()` in `app.js` disables every button in `#game`, and only a new screen brings them back. The address decides the page (`loadPage()`), and buttons only change the address (`go(hash)`).
- **Titles:** `runTitle(run)` in `screens.js` already gives "Live incident", the title or the story ID.

Tried outside the repo:
- The query below gave the expected rows on SQLite 3.53 for 30 players and 2,000 random runs with many equal scores and times, compared with the same rules written in Python. With 50,000 runs it took 28 ms. **It was not run on Postgres.** Only its Postgres SQL was read.
- The CSS below was drawn in Chrome with static HTML at 360, 701, 900, 921 and 1280 pixels. No size scrolled sideways.

## Goals / Non-Goals

**Goals:**
- #48 and #49 add their page to the menu with one line in one list.
- The leaderboard reuses the page, error and login code of My runs.

**Non-Goals:**
- An index. The query reads every run once, and that is fast enough far beyond this project.
- A medal, a profile picture, or an empty element that waits for one.
- Arrow keys or `role="tab"` on the login tabs. They are two buttons.
- A JavaScript test runner (ADR 0008).

## The query

In `app/db/runs.py`:

```python
LEADERBOARD_SIZE = 20


def leaderboard(session: Session) -> Sequence[Row]:
    """The best run of each user, best first. The only read of other users' runs.

    It selects no path and no run ID, so they cannot leak.
    """
    order = (Run.score.desc(), Run.finished_at, Run.id)
    place = func.row_number().over(partition_by=Run.user_id, order_by=order)
    best = select(Run.id, place.label("place")).subquery()
    query = (
        select(
            Run.user_id,
            User.username,
            Run.score,
            Run.rank,
            Run.mode,
            Run.story_id,
        )
        .join(best, best.c.id == Run.id)
        .join(User, User.id == Run.user_id)
        .where(best.c.place == 1)
        .order_by(*order)
        .limit(LEADERBOARD_SIZE)
    )
    return session.execute(query).all()
```

The same `order` picks the best run of a player and sorts the players, so the two rules cannot drift apart. `place` numbers the runs of one player and is not the place on the leaderboard. `Sequence` is from `collections.abc`, `Row` and `func` from `sqlalchemy`.

## The route

| Route | Request | Success | Errors |
|---|---|---|---|
| `GET /api/leaderboard` | The login token, nothing else | 200, a list of 0 to 20 rows | 401 `not logged in` |

```json
[{"username": "Dana", "score": 90, "rank": "S", "mode": "offline",
  "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"}, "you": true}]
```

- The place is the position in the list, so it is not sent.
- `user_id` stays on the server. It only decides `you`.
- `story.id` is sent because the page shows it when the title is missing, as in My runs. It is null for a live run.

## The browser

### Addresses and pages

`#leaderboard` joins the addresses. `loadPage()` becomes:

```js
function loadPage() {
  const id = location.hash.match(ONE_RUN)?.[1];
  if (id) return openSaved(id);
  if (location.hash === RUNS) return openList("runs", api.listRuns, screens.myRuns);
  if (location.hash === LEADERBOARD) {
    return openList("leaderboard", api.leaderboard, screens.leaderboard);
  }
  return loadCurrent();
}

/** A page made from one request. */
async function openList(page, load, screen) {
  try {
    show(screen(await load()));
  } catch (error) {
    showPageError(error, page);
  }
}
```

`openList` replaces `openRuns`. Errors, an ended login, a refresh, Back and a run in progress then work as on My runs, with no other new code.

### Which menu item is marked

Each screen says it, in a `page` field with the `act` of its menu item. No field means the game.

| Screen | `page` |
|---|---|
| `myRuns`, `savedRun`, `unavailable` | `"runs"` |
| `leaderboard` | `"leaderboard"` |
| `offline(page)` | From `showPageError(error, page)`; `openSaved` passes `"runs"`; nothing for the game |
| Every other screen | None |

Do not read the address for this. If it changes during a request, the old screen can still appear for a moment, and the mark would be wrong.

### Menu

```js
// One line for each page. app.js has an action for each `act`.
const MENU = [
  { act: "game", icon: "play", text: "Play" },
  { act: "runs", icon: "clock", text: "My runs" },
  { act: "leaderboard", icon: "trophy", text: "Leaderboard" },
];
```

`menu(username, page, disabled)` replaces `accountRow`:

```
nav.menu  aria-label="Main"
├ span.logo       brand icon, "INCIDENT" / "COMMAND"      aria-hidden
├ div.pages       button.tab × 3: icon, span.text         aria-label and title = the text
│                 the open page also has aria-current="page"
└ div.user
  ├ span.avatar   the first letter, in upper case          aria-hidden
  ├ span.name     the username                             title = the username
  └ button.out    icon                                     aria-label and title = "Log out"
```

- "Play" uses the action `game`, which exists. So it does the same as "Back to the game": the run in progress at the same turn, or the story list. See "Leaving a finished run".
- "Play" pressed in the game reads the run again. `go()` already covers the same address, and a choice is never sent again.
- `span.name` is hidden from the eye on a phone but not from screen readers. So hide it with a clip, never with `display: none`.
- #48 puts the picture in `span.avatar`.
- The brand icon and the logo are decoration. The page's `h1` stays in the top bar.

### Leaving a finished run

The action `game` drops a finished run from the tab before it opens the game:

```js
game: () => {
  if (run?.status === "finished") forget(); // it stays in My runs
  return go("");
},
```

- Only these two buttons do it. A refresh, "Try again", the browser's Back button and a new login load the page of the address, so they still show the debrief.
- `run` is what this tab knows. If the last choice got no answer, or the run was finished in another tab, `run` is still in progress here. Then "Play" reads the run and shows its debrief, so the player always sees the result once. The next "Play" opens the story list.
- If the story list cannot be loaded, "Try again" loads it again. The run is already dropped, as with "Choose a story".

### Icons

`icon(name)` and `brand()` build SVG with `document.createElementNS`. Each icon is one `path`, with `viewBox="0 0 24 24"`, class `i` and `aria-hidden="true"`:

```js
const SVG = "http://www.w3.org/2000/svg"; // a name, not an address: nothing is loaded
const ICONS = {
  play: "M6 4l13 8-13 8z",
  clock: "M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 7v5l3 2",
  trophy: "M7 4h10v5a5 5 0 0 1-10 0zM7 6H4c0 3 1 5 3.5 5M17 6h3c0 3-1 5-3.5 5M12 14v4M8 20h8",
  person: "M8 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0M4 21c1-5 4-7 8-7s7 2 8 7",
  lock: "M7 11h10a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2zM8 11V8a4 4 0 0 1 8 0v3",
  exit: "M14 4H5v16h9M10 12h11M17 8l4 4-4 4",
};
// viewBox 0 0 32 32, class "brand"
const BRAND = "M16 2l12 5v9c0 7-5 11-12 14C9 27 4 23 4 16V7zM9 17h4l2-6 3 10 2-4h3";
```

**The namespace fails a test today.** `test_no_outside_url` in `tests/test_web.py` forbids `http://` in every script, and `createElementNS` cannot work without this text. The test must take out exactly this one quoted string before it searches, and a new case must show that any other `http://www.w3.org/...` is still caught. Do not split the string to get around the test. The page's Content-Security-Policy does not change.

### Leaderboard page

Page title `Leaderboard - Incident Command`. Top bar: `INCIDENT COMMAND // LEADERBOARD` and `STANDBY`, no badge.

```
div.board
├ h2              "Leaderboard"                               gets the focus
├ p.dim           "The best run of each player. Equal scores: the earlier run is first."
├ ol.podium       places 1-3, in this order in the page
│   li            place "1st" / "2nd" / "3rd", rank, score, player, title, mode
└ ol.rows         places 4-20, start="4", left out if there are none
    li            place "4", rank, player, title, score, mode
```

- With no players, one `p.dim` replaces the line and the lists: "No finished runs yet. Finish one and take first place."
- `playerName(entry)` builds `div.player`: the username in a `span`, then `span.you` with "You". **The medal of #48 goes between them.** The row wraps, so a medal needs no new layout.
- The own row has the class `me` as well as the word.
- The score needs hidden text before it (class `sr`, "Score "). Make the number a string: `el()` skips the number 0.
- `rankBox()`, `modeBadge()` and `runTitle()` are reused.
- `podium` puts place 1 in the middle with `grid-column`, so the order in the page stays 1, 2, 3.

### Login screen

```
div.win.split
├ div.hero        brand, h1 "INCIDENT COMMAND", p "Three turns. Four meters." / "Every choice has a price."
│                 div.feed: the three log lines               aria-hidden, not on a phone
└ div.access
  ├ p.say         the general message, only if there is one
  ├ h2.sr         "Log in" or "Create an account"             gets the focus, as today
  ├ div.modes     role="group", aria-label="Log in or create an account"
  │                 button.tab × 2, with aria-pressed
  └ form          as today, with an icon in each field
```

- `access()` returns `split: true`, and `show()` adds the class `split` to `div.win`.
- **Only the other tab gets `data-act="access"` and `data-mode`.** The open tab is a plain button without `data-act`. If it had one, `act()` would disable every button and rebuild the form without the password.
- The tabs are outside the form, so Enter still presses the submit button.
- `setState()` disables the other tab while a request is on its way, as it does with the link today.
- The heading is hidden from the eye but stays. The focus moves to it, or to the message, exactly as today.
- The words of the tabs are "Log in" and "Create account". The page title, the hidden heading, the submit button and every message keep their words.
- Do not touch: field names and IDs, `autocomplete` (`username`, `current-password`, `new-password`), `aria-describedby`, `noValidate`, "Show password", `waiting()`, `fail()`, `notice()`. The design file has `autocomplete="off"` on its sample password. That is wrong for the app.
- `ACCESS` loses `question`. The styles `.account`, `.link` and `.other`, with their lines in the phone rules, are no longer used. Remove them.

## Styles

Drawn and measured in Chrome. It replaces the old `.access` line and `.access .go`; keep the `.field`, `.hint`, `.error` and `.reveal` lines. The `.in` line goes after the `.field input` line, or the text of a field covers its icon. The two `@media` blocks go after the existing phone rules, or the old `.win` and `.rank` sizes win.

```css
/* Menu, above every screen of a logged-in player */
svg.i{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.brand{flex:none;width:32px;height:32px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.menu{display:flex;align-items:center;gap:8px;background:var(--panel);border:1px solid #1f3a28;border-radius:14px;padding:10px 14px;margin-bottom:14px;font:500 15px/1.2 var(--mono)}
.logo{flex:none;display:flex;align-items:center;gap:10px;font:700 16px/1.15 var(--mono);color:var(--green)}
.pages{flex:none;display:flex;gap:4px;margin-left:14px}
.tab{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-width:44px;min-height:46px;padding:0 13px;border:0;border-radius:9px;background:none;color:var(--dim);font:inherit;cursor:pointer}
.tab:hover:enabled{background:#13211d;color:var(--green)}
.tab[aria-current]{background:var(--green);color:#06120b;font-weight:700;box-shadow:0 0 22px #39ff8855}
.tab[aria-current]:hover:enabled{background:#7dffb0;color:#06120b}
.user{display:flex;align-items:center;gap:10px;margin-left:auto}
.avatar{flex:none;width:34px;height:34px;display:grid;place-items:center;border-radius:8px;background:var(--green);color:#06120b;font:700 17px/1 var(--mono)}
.name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.out{flex:none;display:grid;place-items:center;width:46px;height:46px;border:1px solid var(--line);border-radius:8px;background:none;color:var(--dim);cursor:pointer}
.out:hover:enabled{border-color:var(--red);color:var(--red)}
.tab:disabled,.out:disabled{opacity:.45;cursor:default}

/* Login */
.win.split{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);padding:0;overflow:hidden}
.hero{display:grid;align-content:space-between;gap:26px;padding:34px 30px;background:radial-gradient(circle at 25% 20%,#17402a,#0a1410 65%)}
.hero .brand{width:64px;height:64px;color:var(--green);margin-bottom:18px}
.hero h1{font:700 34px/1.08 var(--mono);color:var(--green)}.hero p{color:#cfe3d7;font-size:17px;margin-top:10px}
.feed{background:#05090bcc;border:1px solid #1f3a28;border-radius:8px;padding:12px 14px;font:14px/1.7 var(--mono);color:#d4e2da}
.access{padding:30px 28px}
.modes{display:grid;grid-template-columns:1fr 1fr;gap:4px;background:var(--page);border:1px solid var(--line);border-radius:10px;padding:4px;margin-bottom:22px}
.modes .tab{border-radius:7px;padding-inline:4px;font:500 15px/1.2 var(--mono)}.modes .tab[aria-pressed=true]{background:#17301f;color:var(--green);font-weight:700}
.in{position:relative}.in svg{position:absolute;left:14px;top:14px;color:var(--dim);pointer-events:none}.in input{padding-left:44px}
.access .go{width:100%;min-height:54px;font-size:17px;border-radius:8px;box-shadow:0 0 24px #39ff8840}

/* Leaderboard */
.board h2{font-size:28px;line-height:1.15;font-weight:600;margin-bottom:6px}
.board li{background:var(--panel);border:1px solid var(--line);border-radius:8px}
.board .rank{width:40px;height:40px;border-width:2px;border-radius:6px;font-size:21px}
.player{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:center;font:500 16px/1.4 var(--mono);overflow-wrap:anywhere}
.you{background:var(--green);color:#06120b;border-radius:4px;padding:0 8px;font:700 13px/1.6 var(--mono)}
.place{font:700 17px/1 var(--mono);color:var(--dim)}.title{color:var(--dim);font-size:15px;overflow-wrap:anywhere}
.podium{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:18px;align-items:end}
.podium li{grid-row:1;display:grid;justify-items:center;text-align:center;gap:8px;padding:16px 10px}
.podium li:nth-child(1){grid-column:2;padding-block:26px;border-color:var(--amber)}.podium li:nth-child(2){grid-column:1}.podium li:nth-child(3){grid-column:3}
.podium .player{justify-content:center}.podium .total{font:700 30px/1 var(--mono)}.podium .title{font-size:14px}
.podium li:nth-child(1) .place{color:var(--amber)}
.rows{display:grid;gap:8px;margin-top:16px}
.rows li{display:grid;grid-template:"place rank player title total badge"/2.2em 40px minmax(0,1.1fr) minmax(0,1fr) 2.6em 5.6em;gap:4px 16px;align-items:center;padding:10px 16px}
.rows .place{grid-area:place;text-align:right}.rows .rank{grid-area:rank}.rows .player{grid-area:player}.rows .title{grid-area:title}
.rows .total{grid-area:total;font:700 18px/1.3 var(--mono);text-align:right}.rows .badge{grid-area:badge;justify-self:end}
.board li.me{border-color:var(--green);background:#13211d}

@media(max-width:920px){.tab .text{display:none}.tab{padding-inline:12px}.modes .tab{padding-inline:4px}}
@media(max-width:700px){
.menu{padding:8px 6px;gap:4px}.logo{display:none}.pages{margin-left:0;gap:0}.pages .tab{width:44px;padding:0}
.user{gap:4px}.name{position:absolute;width:1px;height:1px;clip-path:inset(50%)}.out{width:44px;height:44px}
.win.split{grid-template-columns:minmax(0,1fr);padding:0}.hero{padding:18px}.hero .brand{width:40px;height:40px;margin:0 0 8px}.hero h1{font-size:24px}.hero p{font-size:15px;margin-top:6px}.feed{display:none}
.access{padding:18px}.modes{margin-bottom:16px}.modes .tab{font-size:14px}
.podium{gap:8px}.podium li{padding-inline:4px}.podium .total{font-size:24px}.podium .player{font-size:14px}.podium .badge{padding-inline:5px}
.rows li{grid-template:"place rank player total" "place rank title badge"/1.6em 40px minmax(0,1fr) auto;gap:2px 10px;padding:10px 12px}}
```

| Width | Menu |
|---|---|
| Above 920px | Everything. Five pages with their words need about 870px without the username |
| 701-920px | Icons without words; logo and username stay |
| 700px and below | Icons, badge and log out only |

**Five pages fit at 360px:** five buttons of 44px, the badge of 34px and log out of 44px take 306px with their gaps, and the bar has 314px inside. The limit is about 352px: a 320px phone would need smaller buttons or a second line once #48 and #49 are in. Three pages fit there.

With three pages, a 20-character name is whole on a 1280px screen. With five it is cut to about 10 characters with "…", and `title` shows all of it.

## Where the build differs from the design file

| Design file | Build | Why |
|---|---|---|
| Phone buttons are 38px wide | 44px | Point 14 of the request |
| The badge is out of shape on a phone, because a rule for `.win` also hits it | Square | A mistake in the file |
| A single player stands on the left | In the middle | Must look right with one player |
| The log lines stay above the form on a phone, so the "Log in" button is at 651px | Left out; the button ends at 569px | The form must be reachable without a long scroll |
| "LIVE" | "LIVE AI" | The badge of the other screens |
| A green glow replaces the outline of a focused field | The blue outline stays | It would also hide the red border of a field with an error |
| Words disappear below 760px | Below 920px | Five pages would not fit in between |

## Files and functions

| File | What |
|---|---|
| `app/db/runs.py` | `LEADERBOARD_SIZE`, `leaderboard(session)`; change the first line of the file. Export `leaderboard` from `__init__.py` |
| `app/api/schemas.py` | `LeaderboardEntry`: `username`, `score`, `rank`, `mode`, `story: StoryName`, `you: bool` |
| `app/api/saved.py` | `leaderboard_entry(row, story, user_id)`, field by field, with `story_name()` |
| `app/api/routes.py` | `leaderboard(user, stories, session)` with `responses=NOT_LOGGED_IN`; the same `stories.get(...)` as `list_runs`. Correct the text at the top of the file, which says that every run route reaches only the user's own runs |
| `app/web/static/api.js` | `leaderboard()`: `GET /leaderboard` |
| `app/web/static/app.js` | `LEADERBOARD = "#leaderboard"`, `loadPage`, `openList`, `showPageError(error, page)`, the action `leaderboard`, and the action `game`, which drops a finished run |
| `app/web/static/screens.js` | `icon`, `brand`, `MENU`, `menu`, `leaderboard`, `access`, `field` (an icon), `offline(page)`, `show`; the `page` fields |
| `app/web/static/style.css` | Above |
| `tests/test_db.py` | The query |
| `tests/test_leaderboard.py` (new) | The route, with a migrated file and real tokens |
| `tests/test_web.py` | The namespace |

No change to `index.html`, `app/web/routes.py` or the text of the security header test.

## Decisions

1. **One row per player.** With every run listed, one player who repeats a story fills all 20 places. Several runs of one player are in My runs.
2. **A window function, not `GROUP BY`.** `GROUP BY` finds the best score but not which run it was, so ties would need two more steps. `DISTINCT ON` works only in Postgres. Sorting in Python would load every run.
3. **The query does not select the path or the run ID.** What is not loaded cannot leak by a later change. A second barrier is that the answer is built field by field.
4. **`you` comes from the server.** The browser could compare usernames, but then a changed name or letter case could mark the wrong row.
5. **Two lists, for places 1-3 and 4-20.** They have different layouts. One list with two layouts needs more CSS and gains nothing.
6. **The screen names its menu item,** not the address. See above.
7. **Two buttons with `aria-pressed`, not `role="tab"`.** Real tabs promise arrow keys, and switching here builds the screen again.
8. **Icons as `path` data in `screens.js`.** An icon file would need `<use>` or `<img>`, which cannot take the color of the text in every state. A sprite in `index.html` is markup, not DOM methods.
9. **"Play" leaves a finished run.** A player who presses "Play" after a run wants to play, not to read the same debrief again. Nothing is lost: the result is in My runs. Decided after the first version of this plan.
10. **No new ADR.** ADR 0008 still holds: no build step, no inline code, no outside URL.

## Risks / Trade-offs

- [The query was not run on Postgres] → It uses only standard SQL. Run it once on a Postgres in task 1.3 if Docker is running, otherwise check it at the deployment (#31), and say in the PR which one it was.
- [With one offline story, the best possible score is 90, and paths A, A, C and C, B, A both reach it. Anyone who repeats the story gets it, and equal scores never change order] → Accepted until live runs (#23) and more stories (#28). The path is never shown, so the leaderboard at least does not give the answer away.
- [Every logged-in user sees usernames, which are also login names] → Needed for a leaderboard. The passwords are the barrier. Mention it in review 1 (#20), because nothing limits login attempts.
- [On a phone the username is not visible, only its first letter] → Approved design. Screen readers still get it.
- [On a phone, a 20-character name in place 2 makes that box taller than place 1] → Accepted: nothing is cut, and the numbers and the color still show the order.
- [The login screen is rebuilt, and #19 has no automatic browser tests] → Every message and rule is checked again in Chrome (task 4.4).

## Migration Plan

No migration. To go back, run the old version: the database is the same.
