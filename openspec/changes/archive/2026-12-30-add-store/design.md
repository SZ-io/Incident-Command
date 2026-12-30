# Design

## Context

See proposal.md for the reason and `specs/` for the behavior. The approved look is `docs/mockup/store.html`: open it in a browser. This file wins where they differ.

What exists and shapes the approach:

- `standings()` in `app/game/medals.py` works medals out from the user's saved runs, oldest first. Points and secrets follow the same pattern.
- `app/api/store.py` is the store of **runs in memory** (`RunStore`). The shop therefore lives in `app/api/shop.py`.
- The login check (`current_user`) has already read from the database, in the same session, before a route starts.
- The browser may use no inline style, no HTML from text and no outside address. The security header does not change.
- `ApiError` in `api.js` holds the HTTP status only.

**Tried in a copy outside the repo** (30 Dec 2026): the rules, migration `0005` up and down, `alembic check`, the purchase steps with simultaneous purchases on SQLite 3.53 and on Postgres 17.12 in Docker, the 13 drawings, and the styles below in Chrome at 360, 390, 700, 701, 921, 1000, 1001 and 1280 pixels. **Not tried:** the routes, the JavaScript, screen readers and Neon.

## Goals / Non-Goals

**Goals:**
- A new item is one entry in a list, plus its drawing or its style.
- One set of purchase steps that is correct on Postgres and on SQLite, without code for only one of them.
- The browser has no rules of its own: it shows what the server sent.

**Non-Goals:**
- Refunds, sales, gifts, several frames at once, and a page with old purchases.
- A stored balance or a log of points.

## Points, items and secrets

`FinishedRun` in `app/game/medals.py` gets a last field, `score: int`. `finished_run()` in `app/api/medals.py` fills it from the record. Tests that build a `FinishedRun` need it too.

New file `app/game/points.py`:

```python
"""Points (store spec). Worked out from a user's finished runs, never stored."""

from collections.abc import Iterable
from uuid import UUID

from .medals import FinishedRun


def run_points(runs: Iterable[FinishedRun]) -> dict[UUID, int]:
    """What each run earned, by run ID. `runs` are one user's, oldest first."""
    best: dict[str, int] = {}  # by offline story
    earned: dict[UUID, int] = {}
    for run in runs:
        if run.story_id is None:  # a live run is always new
            earned[run.id] = run.score
            continue
        before = best.get(run.story_id, 0)
        best[run.story_id] = max(before, run.score)
        earned[run.id] = best[run.story_id] - before
    return earned
```

New file `app/game/items.py`:

```python
"""What the store sells, and the two secrets that are not for sale (store spec)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from .medals import FinishedRun, standings

Kind = Literal["picture", "frame"]


@dataclass(frozen=True)
class Item:
    id: str  # also the name of its drawing, or of its style
    kind: Kind
    name: str
    price: int


@dataclass(frozen=True)
class Secret:
    id: str  # says nothing about the name or the rule
    kind: Kind
    name: str
    rule: str


# In the order of the store page. A new item is one entry here, and its drawing.
ITEMS = (
    Item("night-coffee", "picture", "Night coffee", 20),
    Item("terminal", "picture", "Terminal", 30),
    Item("bug", "picture", "Bug", 40),
    Item("phishing", "picture", "Phishing", 40),
    Item("stolen-key", "picture", "Stolen key", 60),
    Item("firewall", "picture", "Firewall", 60),
    Item("siren", "picture", "Siren", 80),
    Item("radar", "picture", "Radar", 90),
    Item("shield", "picture", "Shield", 120),
    Item("malware", "picture", "Malware", 120),
    Item("server-on-fire", "picture", "Server on fire", 200),
    Item("rubber-duck", "picture", "Rubber duck", 250),
    Item("neon-frame", "frame", "Neon frame", 50),
    Item("gold-frame", "frame", "Gold frame", 150),
    Item("red-alert-frame", "frame", "Red alert frame", 100),
    Item("glitch-frame", "frame", "Glitch frame", 200),
)

BOSS = Secret("secret-picture", "picture", "The boss", "Get fired in 3 different ways")
LEGEND = Secret("secret-frame", "frame", "Legend frame", "Earn all nine medals")
SECRETS = (BOSS, LEGEND)

BOSS_RUNS = 3
# Written out on purpose: a medal added later must not change the rule.
LEGEND_MEDALS = (
    "first",
    "good",
    "perfect",
    "uptime",
    "evidence",
    "locked",
    "speed",
    "explorer",
    "secret",
)


def unlocks(runs: Sequence[FinishedRun]) -> dict[str, UUID]:
    """The run that unlocked each secret, by secret ID. A locked one is left out.

    `runs` are one user's, oldest first.
    """
    found: dict[str, UUID] = {}
    fired = set()
    for run in runs:
        if run.rank == "C" and BOSS.id not in found:
            fired.add((run.story_id, run.path) if run.story_id else run.id)
            if len(fired) == BOSS_RUNS:
                found[BOSS.id] = run.id
    medals = standings(runs)
    earned_by = {medals[id].run_id for id in LEGEND_MEDALS}
    if None not in earned_by:
        # The last of the nine: the newest run among those that earned one.
        found[LEGEND.id] = next(r.id for r in reversed(runs) if r.id in earned_by)
    return found
```

- Points earned in total = `sum(run_points(runs).values())`. The total does not depend on the order of the runs, and a new run never lowers it.
- `unlocks()` needs a list, not a generator, because it reads the runs twice.
- **The IDs of the secrets are `secret-picture` and `secret-frame`,** in the database, the code, the file name and the style. Everybody who sees the drawing also sees its address, so an ID such as `boss` would give the name away.
- Item IDs, `PICTURES`, `SECRETS`, `upload` and `hidden` must all be different. A test checks it, because `users.picture` holds any of them.
- Export `ITEMS`, `LEGEND_MEDALS`, `SECRETS`, `Item`, `Kind`, `Secret`, `run_points` and `unlocks`.

## Database

Migration `0005`, `app/db/migrations/versions/0005_store.py`:

```python
"""The frame in use, and purchases

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("frame", sa.String(32), nullable=True))
    op.create_table(
        "purchases",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("item", sa.String(32), nullable=False),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column("bought_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("price > 0", name=op.f("ck_purchases_price")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_purchases_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "item", name=op.f("pk_purchases")),
    )


def downgrade() -> None:
    op.drop_table("purchases")
    # Not batch_alter_table: see 0004.
    op.drop_column("users", "frame")
```

As in `0004`, never use `batch_alter_table` on `users`: in SQLite it loses the index that keeps usernames unique. That index was still there after a downgrade to `0004`, on both databases.

| Table | Column | Notes |
|---|---|---|
| `users` | `frame` `String(32)`, null | ID of the frame in use. Null: none |
| `purchases` | `user_id`, `item` `String(32)` | Together the primary key, so an item is bought once. `user_id` is a foreign key with `ON DELETE CASCADE` |
| `purchases` | `price` | What was paid, above 0 |
| `purchases` | `bought_at` | `UtcDateTime`, like `runs.finished_at` |

The model is `Purchase` in `models.py`, with `CheckConstraint("price > 0", name="price")` and no relationship. The list of items is in code, so the database does not check `item`: a new item needs no migration.

New file `app/db/purchases.py`:

```python
"""Queries for purchases. buy() in app/api/shop.py puts them together in one transaction."""

import logging
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Row, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .models import Purchase, User

logger = logging.getLogger(__name__)


class PurchaseFailed(Exception):
    """The database had a problem. The purchase may or may not be saved."""


def lock_user(session: Session, user_id: int) -> None:
    """Make other purchases of this user wait until this transaction ends."""
    try:
        session.execute(update(User).where(User.id == user_id).values(frame=User.frame))
    except SQLAlchemyError as error:
        raise _failed(session, error) from None


def list_purchases(session: Session, user_id: int) -> Sequence[Row]:
    """The item and the price paid of each purchase of this user."""
    query = select(Purchase.item, Purchase.price).where(Purchase.user_id == user_id)
    return session.execute(query).all()


def add_purchase(
    session: Session, user_id: int, item: str, price: int, bought_at: datetime
) -> None:
    """Save the purchase and commit, which also frees the user's row."""
    try:
        session.add(
            Purchase(user_id=user_id, item=item, price=price, bought_at=bought_at)
        )
        session.commit()
    except SQLAlchemyError as error:
        raise _failed(session, error) from None


def _failed(session: Session, error: SQLAlchemyError) -> PurchaseFailed:
    session.rollback()
    # Only the type: the text of the error holds the row's values.
    logger.warning("a purchase was not saved: %s", type(error).__name__)
    return PurchaseFailed()
```

`app/db/profiles.py` gets `set_frame(session, user_id, frame)`, the twin of `set_picture`. `leaderboard()` also selects `User.frame`. Export all of them.

## A purchase, step by step

`buy()` in `app/api/shop.py`. All steps are one transaction, in this order:

1. The route finds the item in `ITEMS`. None: 404. The price comes from this entry and from nowhere else.
2. `lock_user()`: an `UPDATE` of the user's row that changes nothing. **It must come before every read of steps 3 and 4.**
3. Read the purchases of this user. The item is among them: roll back, 409.
4. Read the runs of this user. Balance = `sum(run_points(...))` − the prices paid. Balance < price: roll back, 409.
5. `add_purchase()`: insert the row with the item, the price and the time in UTC, and commit.
6. If the database fails in step 2 or 5: roll back, `PurchaseFailed`, 503.

```python
def buy(session: db.Session, user_id: int, item: Item) -> None:
    # Before the reads: another purchase may be on its way.
    db.lock_user(session, user_id)
    purchases = db.list_purchases(session, user_id)
    if any(purchase.item == item.id for purchase in purchases):
        session.rollback()
        raise AlreadyOwned
    if balance(db.list_runs(session, user_id), purchases) < item.price:
        session.rollback()
        raise NotEnoughPoints
    db.add_purchase(session, user_id, item.id, item.price, datetime.now(UTC))
```

### Why this is correct

| | Postgres | SQLite |
|---|---|---|
| What the `UPDATE` locks | The user's row, until the commit or rollback | The whole file for writing, until the commit or rollback |
| The second purchase | Waits at step 2 | Waits at step 2, at most 5 seconds, then 503 |
| What it reads after waiting | The isolation level is Read Committed, so each statement sees what was committed before it. Steps 3 and 4 see the first purchase | The transaction starts at the `UPDATE`, so its reads see the first purchase |
| The read by the login check before it | Harmless: a later statement does not reuse what it saw | Harmless: Python's `sqlite3` does not start a transaction for a `SELECT` |
| Other users | Not affected | Wait a few milliseconds |
| Reading, and saving a finished run | Neither waits | Reading does not wait; saving waits a few milliseconds |

- **Never half done:** one `INSERT` is the whole purchase. The balance is worked out, so there is no second row to keep in step.
- **Never twice:** step 3, and behind it the primary key.
- **A run that is saved during a purchase** can only add points, so the balance can be too low for a moment but never too high.
- `SELECT ... FOR UPDATE` was not chosen: SQLite ignores it, so it would look right and protect nothing there.

| Tried, 25 times each | SQLite | Postgres 17 |
|---|---|---|
| The same item twice, 90 points | One bought, one already owned | The same |
| Two items for 60 each, 90 points | One bought, one not enough points | The same |
| Two items for 40 each, 80 points | Both bought, balance 0 | The same |
| Two items for 60 each, 90 points, **without step 2** | Both bought, balance −30 | The same |

The last row shows that the test finds the error. It needs a pause between the reads and the insert, otherwise the two purchases may miss each other: the test should wrap `db.list_runs` with `time.sleep(0.05)`.

### Reading the store

`store_view()` takes no lock, so a purchase in another tab can be saved between its two reads. **It reads the purchases first and the runs second.** A purchase that arrives in between is then missing from the page until the next load. In the other order, a run and the purchase it paid for could both arrive in between: the price would count without the points, and the balance could look negative. `buy()` reads in the same order, but there the lock is what protects.

### After a double click, a held key, a repeated request and a lost reply

- **Double click:** the browser ignores input for 500 ms after the first press, and while a request is on its way.
- **Holding Enter on a price:** one press. The browser repeats the key, and each repeat would click the button that now asks, so the `keydown` listener stops a repeated key on `[data-act=buy]`. The pause of 500 ms alone is not enough, because a key can be held for longer.
- **The same request twice:** the second one gets 409, and nothing is charged.
- **Lost reply:** the browser never sends a purchase again. It loads the store, which shows what is true. If the first request is still on its way to the server, a new purchase of the same item is still charged once.

## Routes

New file `app/api/shop.py`, with its own router under `/api/store`. No route takes a username or a user ID.

| Route | Request | Success | Errors |
|---|---|---|---|
| `GET /api/store` | | 200, the store | 401 |
| `POST /api/store/purchases` | `{"item": "bug"}` | 201, the store | 401, 404 `no such item`, 409 `you already own this item`, 409 `not enough points`, 422, 503 `could not save the purchase` |
| `PUT /api/store/picture` | `{"picture": "bug"}` or `null` | 200, the store | 401, 409 `you cannot choose this picture`, 422 |
| `PUT /api/store/frame` | `{"frame": "gold-frame"}` or `null` | 200, the store | 401, 409 `you cannot use this frame`, 422 |

- 401 is always `not logged in`. 422 is for a missing, extra or wrong field, so also for a `price`. `null` must be sent, not left out.
- A secret in a purchase gets the same 404 as an unknown item, locked or not. A locked secret in a choice gets the same 409 as an unknown one.
- `PUT /api/store/picture` and `PUT /api/profile/picture` accept the same and call the same function. They differ only in the page they return, so one press needs one request and the page never mixes two answers.

```json
{"balance": 130,
 "picture": {"id": "bug", "name": "Bug", "url": "/static/pictures/bug.svg"},
 "frame": null,
 "items": [
   {"id": "bug", "kind": "picture", "name": "Bug", "price": 40, "missing": 0,
    "url": "/static/pictures/bug.svg", "owned": true, "used": true},
   {"id": "rubber-duck", "kind": "picture", "name": "Rubber duck", "price": 250, "missing": 120,
    "url": "/static/pictures/rubber-duck.svg", "owned": false, "used": false},
   {"id": "gold-frame", "kind": "frame", "name": "Gold frame", "price": 150, "missing": 20,
    "url": null, "owned": false, "used": false}],
 "secrets": [
   {"kind": "picture", "name": "The boss", "id": "secret-picture",
    "rule": "Get fired in 3 different ways", "url": "/static/pictures/secret-picture.svg", "used": false},
   {"kind": "frame", "name": "???", "id": null, "rule": null, "url": null, "used": false}]}
```

- The example shows 3 of 16 items. `missing` is `max(0, price - balance)`, and 0 for an owned item. The browser does no sums.
- **A locked secret has only `kind` and `name`;** `id` null means locked.

Changes to answers that exist:

| Answer | New field |
|---|---|
| `POST /api/login` | `frame`: `{id, name}` or null |
| `GET /api/profile` and the profile changes | `frame`; bought and unlocked pictures in `pictures` |
| `GET /api/leaderboard`, each row | `frame`. A secret picture or frame has the name `???` unless the user who asks has unlocked it |
| `result` of a finished run, from both run routes | `points`: a number; `secrets`: a list of `{kind, id, name, url}`, `[]` if this run unlocked none |

### Names of secrets

`id` and `url` say nothing, so only the name must be hidden. `picture_view(choice, upload_key, unlocked)` and `frame_view(choice, unlocked)` take the secrets that **the user who asks** has unlocked, and put `???` on any other secret.

| Place | `unlocked` |
|---|---|
| Login, own profile, own store | For the user's own picture and frame, every secret: what is in use was unlocked when it was chosen, and runs are never deleted. Login needs no runs |
| Leaderboard | `unlocks()` of the user who asks, from the one read of that user's runs that the route already does for the secret medal |

Whether a picture or frame **can be chosen** is another question: `picture_choices(upload_key, owned, unlocked)` and `frame_choices(owned, unlocked)`. As with medals, it is checked when it is chosen, not each time it is shown.

### The result of a run

`make_choice` and both finished paths of `read_run` call `medals_of_run(user_standings(...))` now. Replace the three calls by one function in `saved.py`, `outcome(session, user_id, run_id)`. It reads the runs once and returns the points, the medals and the secrets of this run. `run_view` and `saved_view` take it in place of `medals`. `Outcome` is a frozen dataclass in `schemas.py`, not in `saved.py`: `run_view` in `schemas.py` needs it, and `saved.py` imports `schemas.py`. A result is the same in all three, so it is the same after a refresh.

## Drawings

12 pictures and `secret-picture`, as files in `app/web/static/pictures`, next to the eight that exist. Do not draw or copy by hand. This script, kept outside the repo, makes them: `node extract.mjs docs/mockup/store.html app/web/static`

```js
import { readFileSync, writeFileSync } from "node:fs";
const [design, out] = process.argv.slice(2);
const script = readFileSync(design, "utf8").match(/const G='[\s\S]*?(?=let got=)/)[0];
const { Y, boss } = new Function(`${script}; return { Y, boss };`)();
const save = (id, body) => writeFileSync(`${out}/pictures/${id}.svg`,
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">${body}</svg>\n`);
for (const [name, [back, lines]] of Object.entries(Y)) {
  save(name.toLowerCase().replaceAll(" ", "-"),
    `<rect width="64" height="64" fill="${back}"/><circle cx="32" cy="30" r="30" fill="#fff" opacity=".05"/><g stroke-linecap="round" stroke-linejoin="round">${lines}</g>`);
}
save("secret-picture", boss.replace(/^<svg[^>]*>|<\/svg>$/g, ""));
```

Frames are styles, not files. The class of a frame is its ID.

## The browser

### Login of the tab

`api.js` keeps `{ token, username, picture, frame }`. The frame comes with the login answer and with every answer of the profile and the store. A saved login without a frame, from before this change, counts as no frame, and so does a damaged one: `id` and `name` must be text, and `id` must match `/^[a-z-]+$/`. `setLogin(null)` deletes it at logout and at an ended login.

New in `api.js`: `frame()`, `store()`, `buy(item)`, `wearPicture(id)` and `wearFrame(id)`. The last four go through one function that updates the picture and the frame of the login, as `profileRequest` does.

### Pages and actions

`STORE = "#store"` joins the addresses: `openStore()`, which calls `openList` with `api.store` and `screens.store(store, api.username())`. The screen needs the username for the letter inside the frames. The menu gets `{ act: "store", icon: "bag", text: "Store" }` as its last line, and `ICONS` gets `bag: "M5 8h14l1 12H4zM9 8a3 3 0 0 1 6 0"`.

| Action | What |
|---|---|
| `store` | `go(STORE)` |
| `ask` | The first press. Sends nothing. The button gets the text "Buy for 40?" and `data-act="buy"`, and `shownAt = performance.now()` |
| `buy` | `buyItem(button)` |
| `wear` | Sends the ID of the button to `wearPicture` or `wearFrame` by `data-kind`. For a frame with `aria-pressed="true"` it sends `null` |

- `ask` must not go through `act()`, which disables every button. Handle it in the click listener, with the same check of `busy` and `PAUSE_MS`.
- A repeated `keydown` on `[data-act=buy]` gets `preventDefault()`, so holding Enter on a price only asks.
- **Setting `shownAt` in `ask` is what makes a double click count once.** Without it, the second click of a double click would buy.
- A click anywhere else, or Escape, puts back the price of a button that asks. A listener of its own in the capture phase does this before the click listener, so that pressing another price moves the question there.
- The status line says "Buy Bug for 40 points? Press again to buy."

```js
/** One purchase. It is never sent again: after any problem the page shows what is true. */
async function buyItem({ dataset: { id, name } }) {
  let failed;
  try {
    const store = await api.buy(id);
    const spoken = `You bought ${name}. ${screens.count(store.balance)} left.`;
    return show(screens.store(store, api.username(), { keep: id }), { spoken });
  } catch (error) {
    failed = error;
  }
  if (failed.status === 401) return loginEnded();
  try {
    const store = await api.store();
    const message = refused(store, id, failed.status);
    show(screens.store(store, api.username(), { message }), { isError: true });
  } catch (error) {
    if (error.status === 401) return loginEnded();
    const doubt = "Your purchase may not have been counted.";
    show(screens.offline("store", doubt), { isError: true });
  }
}
```

`refused()` chooses the message from the status and from the store as it is now, so the browser does not read the text of an error:

| Status | The store now | Message |
|---|---|---|
| 409 | The item is owned | "You already own Bug." |
| 409 | `missing` above 0 | "Not enough points for Radar: 30 points missing." |
| 409 | Neither: points arrived in between | "Radar was not bought. You can try again." |
| 404 | The item is gone after an update | "This item is no longer for sale." |
| No answer, 5xx | The item is owned | "The server did not answer in time, but you own Bug." |
| No answer, 5xx | The item is not owned | "The server did not answer in time. You do not own Bug yet. Check before you buy again." |

`count(1)` is "1 point", and every other number is "N points". `unreachable()` in `screens.js` takes the second sentence as text in place of true or false; the text after a failed choice stays as it is.

`wear` works like `changeProfile`: a 409 loads the store again, another error shows `offline("store")`.

### Screens

`avatar(username, picture, frame)` is used everywhere:

- The letter is `span.letter`, still `aria-hidden`.
- With a frame, the outer span is `avatar framed <id>`, and holds `span.sr` "Frame: Gold frame".
- If the picture cannot be loaded, the letter replaces it and the frame stays.

```
div.balance        strong: span.coin (hidden) + number; span.sr "points"; p the text of the spec
div.sub            h2 "Pictures", "Threats and tools"
ul.goods > li      class own / poor
├ span.avatar      a picture; for a frame, the user's own avatar in that frame, aria-hidden
├ h3               the name
├ small            only if too expensive: "120 points missing"
└ button           one of the four below
div.sub            h2 "Frames", "Around your picture, in the menu and on the leaderboard"
ul.goods
div.sub            h2 "Not for sale", "Two secrets. Find them yourself."
ul.goods > li      locked: span.unknown "?" (hidden), h3 "???", small "Secret picture"
                   unlocked: like an owned item, with its rule in small
```

| State | Button text | Name for screen readers | |
|---|---|---|---|
| For sale | coin 40 | "Buy Bug for 40 points" | `data-act=ask` |
| Asking | "Buy for 40?" | "Buy for 40? Bug" | `data-act=buy` |
| Too expensive | coin 250 | "Buy Rubber duck for 250 points" | `disabled` |
| Owned | "Use" / "✓ In use" | "Use Bug" | `data-act=wear`, `aria-pressed`. **A picture in use has no `data-act`,** so a press does nothing, as in the design file |

- Page title `Store - Incident Command`. Top bar `INCIDENT COMMAND // STORE` and `STANDBY`. `page: "store"`. The focus goes to the first `h2`, or to the message.
- `keep` is an item ID: the button with this `data-id` gets `data-focus`, and the screen returns `stays: true`.
- Make numbers strings: `el()` skips the number 0. A balance of 0 and "+0 points" both depend on it.
- **Debrief and saved run:** `p.gain` "+90 points" right after the score. In `ul.won`, after the medals, one entry per secret: "Secret unlocked" and the name, with the drawing, or for a frame `avatar("★", null, frame)`.
- `spokenResult` becomes "Incident closed. Score 90, rank S. 90 points earned. Medal earned: ... . Secret unlocked: The boss."

## Styles

Drawn and measured in Chrome with 20-character names: no frame left its box or touched text, the menu stayed in one line, no page scrolled sideways, and no button was under 44 pixels. Add it at the end of `style.css`, remove `.avatar{overflow:hidden}` from the profile part, give the entries of `.won` their small line (`.won small`) and `.won .framed{margin:4px}`, and **replace the existing `@media(max-width:920px)` rule by the 1000 one below:** five words need more room than four.

```css
/* The store, and frames around a picture. A frame is a shadow outside the picture. Its
   margin keeps text away: a frame reaches 16px, and the secret one 11px, or 32px where
   it is large. */
.avatar{overflow:visible;background:none}.avatar img,.letter{width:100%;height:100%;border-radius:inherit}
.letter{display:grid;place-items:center;background:var(--green)}
.neon-frame{box-shadow:0 0 0 3px var(--green),0 0 16px #39ff88aa}
.gold-frame{box-shadow:0 0 0 4px var(--amber),0 0 0 6px #7a5410}
.red-alert-frame{box-shadow:0 0 0 3px var(--red),0 0 0 6px var(--win),0 0 0 8px var(--red)}
.glitch-frame{box-shadow:-3px -2px 0 2px #4ff0d8,3px 2px 0 2px #ff4fa3}
.secret-frame{box-shadow:0 0 0 2px #ffe9a8,0 0 8px 3px #ffb020}
.menu .framed{margin:0 12px 0 6px}.board .framed{margin:14px}.podium .framed{margin-block:12px 8px}.goods .framed,.me1 .framed{margin:8px}
.goods .secret-frame{margin:16px auto 24px}.me1 .secret-frame{margin:20px 20px 24px}
.goods .secret-frame,.me1 .secret-frame{box-shadow:0 0 0 2px #ffe9a8,0 0 10px 3px #ffd34d,0 0 24px 8px #ffb020aa}
.balance{display:flex;flex-wrap:wrap;gap:12px 26px;align-items:center;background:linear-gradient(100deg,#40300e,#14110a 60%);border:1px solid #5a4415;border-radius:12px;padding:20px 22px}
.balance strong{font:700 40px/1 var(--mono);color:var(--amber)}.balance p{color:#d9cba9;max-width:52ch;font-size:15px}
.coin{display:inline-block;width:.8em;height:.8em;border-radius:50%;background:var(--amber);box-shadow:inset 0 0 0 .13em #7a5410;vertical-align:-.04em;margin-right:.35em}
.goods{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.goods li{display:grid;grid-template-rows:1fr;justify-items:center;align-items:center;gap:8px;text-align:center;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 10px 12px}
.goods .own{border-color:#2c6b45;background:#101d18}.goods .poor .avatar{opacity:.45}.goods h3{font-size:16px;font-weight:600;line-height:1.25}
.goods .avatar{width:78px;height:78px;border-radius:16px;font-size:42px}.goods small{color:var(--dim);font-size:14px;line-height:1.35}
.goods button{width:100%;min-height:44px;border-radius:8px;border:1px solid var(--amber);background:none;color:var(--amber);font:700 15px/1.2 var(--mono);cursor:pointer}
.goods button:hover:enabled{background:#2b210c}.goods [data-act=buy]{background:var(--amber);color:#1c1402}.goods [data-act=buy]:hover:enabled{background:#ffc552}
.goods [aria-pressed]{border-color:var(--green);color:var(--green)}.goods [aria-pressed]:hover:enabled{background:#12251a}.goods [aria-pressed=true]{background:#17301f;border-color:#17301f}
.goods button:disabled{border-color:var(--line);color:var(--dim);cursor:default}
.unknown{display:grid;place-items:center;width:78px;height:78px;border-radius:16px;background:var(--win);color:var(--dim);border:2px dashed var(--line);font:700 34px/1 var(--mono)}
.gain{color:var(--amber);font:700 17px/1.4 var(--mono)}
@media(max-width:1000px){.tab .text{display:none}.tab{padding-inline:12px}.modes .tab{padding-inline:4px}}
@media(max-width:700px){.goods{grid-template-columns:repeat(2,minmax(0,1fr))}.balance strong{font-size:32px}
.menu .framed{margin:0 4px}}
```

- **All values of the frames are those of the design file,** except the outer glow of Legend frame (see Open Questions). In the menu they have their full size around a picture of 34 px, also on a phone.
- **Why frames are not cut off:** the avatar no longer hides what is outside it; its picture has round corners of its own. The margins keep text away.
- **Legend frame has no rays.** The design file has a style for them, but its own `.pic{overflow:hidden}` hides them, so the approved look is a glow. Do not build the rays.
- In the first three places the margin is 12 px above a frame and 8 px below it, which with the gap of 8 px clears the widest glow. These margins are smaller than the 14 px of the rows: with 14 px, a framed 2nd place stood higher than the 1st.
- The leaderboard and the profile are not in the design file. The leaderboard uses the frames as in the menu, and the profile as in the store.
- In the menu of a phone, the faint outer edge of Neon frame reaches 1 px over the border of the menu. It is not cut off and touches nothing.
- `.pic` of the design file is not used, because the profile page already has a `.pic`.

## Where the build differs from the design file

| Design file | Build | Why |
|---|---|---|
| Too expensive shows only the price | Also "120 points missing", between the name and the button | Rule 16 of the request |
| The cards of the unlocked secrets have no button | "Use", as on every owned item | Rule 12: they are used like owned items |
| Legend frame in a card has a fourth, very wide glow | Three glows | Rule 11, see Open Questions |
| A second click buys at once | Not within half a second of the first, and not by holding Enter | Rule 6 asks to cover a double click, and in the rest of the game it counts as one press |
| "Every finished run earns its score in points." | "A live run earns its score in points." | An offline run earns only what it adds to the best score |
| The menu hides its words when it is narrow | The same, from 1000 pixels down | With five words, a 20-character name would leave no room |
| Drawings as inline SVG, frames `f1` to `f5` | Files, and classes with the ID of the item | Text is never set as HTML, and a new item needs no JavaScript |

## Files and functions

| File | What |
|---|---|
| `app/game/points.py`, `app/game/items.py` (new) | Above |
| `app/game/medals.py`, `app/game/__init__.py` | `FinishedRun.score`; exports |
| `app/db/migrations/versions/0005_store.py`, `app/db/purchases.py` (new) | Above |
| `app/db/models.py`, `profiles.py`, `runs.py`, `__init__.py` | `User.frame`, `Purchase`, `set_frame`, `User.frame` in `leaderboard()`, exports |
| `app/api/shop.py` (new) | The four routes, `store_view(session, user)`, `buy()`, `balance(records, purchases)`, `AlreadyOwned`, `NotEnoughPoints` |
| `app/api/pictures.py` | Names of all pictures and frames; `picture_choices`, `picture_view`, `frame_choices`, `frame_view`; `choose_picture(session, user_id, choice)`, which raises the 409 for both routes |
| `app/api/medals.py` | `finished_run()` with the score; `finished_runs(records)`, which turns records newest first into a list oldest first |
| `app/api/saved.py` | `outcome()`; `saved_view`, `leaderboard_entry` |
| `app/api/schemas.py` | `FrameView`, `StoreItem`, `SecretView`, `UnlockedSecret`, `StoreView`, `PurchaseRequest`, `FrameChoice`, `Outcome`; new fields in `LoginView`, `ProfileView`, `LeaderboardEntry`, `Result`; `run_view`, `result_view` |
| `app/api/routes.py`, `profile.py`, `accounts.py`, `__init__.py`, `app/main.py` | The new fields and the router |
| `app/web/static` | 13 files in `pictures/`; `api.js`, `app.js`, `screens.js`, `style.css` |
| `tests/test_points.py`, `tests/test_items.py`, `tests/test_store.py` (new) | Rules; routes, with a migrated file and real tokens |
| `tests/helpers.py` | `at_the_same_moment(*actions)`: one action still runs twice, several run once each |
| `tests/test_db.py`, `test_medals.py`, `test_api.py`, `test_auth.py`, `test_leaderboard.py`, `test_profile.py`, `test_saved_runs.py`, `test_web.py` | New fields, table and files |

`shop.py` may import `medals.py`, `pictures.py`, `accounts.py` and `schemas.py`. None of them may import `shop.py`.

`test_the_browser_files_do_not_name_the_secret_medal` becomes `test_the_browser_files_do_not_name_a_secret` and also covers the names and rules of `SECRETS`, and `test_every_medal_and_picture_has_a_drawing` the pictures of `ITEMS` and `SECRETS`. A new test checks that `style.css` has a class for every frame.

## Decisions

1. **The balance is worked out, not stored.** Older runs count without a backfill, and points and purchases cannot drift apart. The price is one read of the user's runs for each store page and purchase, as for medals. A stored balance would make the purchase one conditional `UPDATE`, but every saved run would have to change it too, exactly once.
2. **The price paid is stored.** Otherwise a new price would change old balances.
3. **An `UPDATE` of the user's row as the lock.** It is the only one of the simple ways that works on both databases. Alternatives: `SELECT ... FOR UPDATE` does nothing on SQLite; Serializable on Postgres needs a retry loop; a lock in memory breaks with a second server process.
4. **409 for "already owned" and for "not enough points".** Both mean that the request does not fit the user's state, as elsewhere in this API. The browser loads the store anyway, and that shows which one it was.
5. **Every change returns the whole store.** The page always shows what the server has.
6. **Frames are chosen in the store only.** The design has no frames on the profile page, and one place is enough. The profile shows the frame in use.
7. **A press on a price is a question in the same button, not a dialog.** That is the approved design, and it needs no focus trap.
8. **The rule of Legend frame names nine medals in code.** Counting `MEDALS` would move the goal with every new medal.
9. **Write ADR 0011** for decisions 1 to 3, because they bind later changes to runs and to scoring.

## Risks / Trade-offs

- [With one story, a player can earn at most 90 points, and everything costs 1,610] → Nothing breaks, but most of the store stays out of reach until there are more stories (#28) and live runs (#23). The prices are the approved ones.
- [A later change of the scoring or points rule can make a balance negative] → The store would show it, and nothing could be bought until it is above a price again. Decide it together with such a change; ADR 0011 says so.
- [A price that changes during an update is charged as it is on the server, while an open page still shows the old one] → Accepted: prices change only with a new version.
- [The secret drawings and the style of the frame are public files, and the repo is public] → Accepted, as for the secret medal. The addresses do not say what they are, and the API never sends them before the unlock, except when another player uses the secret, as intended.
- [On SQLite, a purchase that waits more than 5 seconds gets 503] → Only local use has SQLite, and a purchase takes milliseconds.
- [Two runs of one user that end in the same second in two tabs can be saved in the other order] → The points of the two debriefs could then change at a refresh. The balance does not. Accepted, as for medals.
- [After no answer for 15 seconds, the page waits up to 15 more for the store] → Accepted: the alternative is a page that does not know what is true.

## Migration Plan

1. Run `uv run alembic upgrade head`, then start the new version. The new version cannot run without the new column: every request with a login would fail.
2. The old version works with the new table and column, so going back needs no downgrade. A bought picture in use is then shown as the first letter.
3. `alembic downgrade 0004` deletes all purchases and frames in use. The points come back, because they come from the runs.

## Open Questions

None. Decided by the user on 30 Dec 2026:

- **Legend frame keeps the smaller glow:** the three inner glows, which reach 32 px, without the faint outer one of the design file, which reaches 58 px. In a card on a phone there are 33 px to the edge, so the outer one would run behind the text and be cut off.
- **The prices stay as they are.**
- **The text beside the balance** starts with "A live run earns its score in points." instead of "Every finished run ...", because an offline run does not always earn its score. `docs/mockup/store.html` keeps the old text.
- **Approved:** "N points missing", "Use" on unlocked secrets, and a double click that counts as the first press only.
