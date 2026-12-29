# Design

## Context

See proposal.md for motivation and `specs/` for the exact behavior. The build runs in a new session, so this file repeats what it needs.

The approved design is `docs/mockup/profile-medals.html`: open it in a browser and click. It decides the look. Where this file differs, follow this file: see "Where the build differs from the design file".

What exists now, on `feat/profile` (made from `main` at 77c67d1):
- **Runs:** `db.list_runs(session, user_id)` gives all finished runs of a user, newest first, in a fixed order. Runs are never changed or deleted.
- **Results:** `run_view()` in `app/api/schemas.py` builds a run from memory, and `saved_view()` in `app/api/saved.py` one from its record. Both make a `Result`.
- **Leaderboard:** one query in `app/db/runs.py`, and `leaderboard_entry()` builds each row field by field.
- **Browser:** the address decides the page (`loadPage()`), `openList()` loads a page made from one request, and `showPageError()` handles its errors. `screens.show()` puts `menu()` above each screen. Any press disables every button until a new screen is shown.
- **Login of a tab:** `api.js` keeps `{ token, username }` in memory and in `sessionStorage`.

Tried in a copy outside the repo:
- The medal rules, the migration up and down, the database functions, the upload and picture routes, and the leaderboard query ran on SQLite. **Nothing was run on Postgres.** Only the SQL that Alembic writes for it was read.
- Cropping, uploading and showing a picture worked in Chrome with today's Content-Security-Policy.
- The CSS below was drawn in Chrome at 1280, 921, 701 and 360 pixels with 20-character names. Nothing scrolled sideways, and every button was at least 44 by 44.
- With the one story of today, all nine medals can be earned. Always online needs one of 8 paths of 27, Rapid response one of AAB, BCA, CBC, CCA, and rank C one of ABB, BAB, BBA, CAB, CCC.

## Goals / Non-Goals

**Goals:**
- A new medal is one entry in `MEDALS` and one SVG file.
- The store (#49) adds its pictures in one function, `picture_choices()`, and with SVG files. No route, column or browser code changes for that.

**Non-Goals:**
- A cache of medals. The rules read a user's own runs, which are few.
- Checking that an upload is a complete picture. The server looks at the first bytes only, as asked. A broken file shows the letter.
- A JavaScript test runner (ADR 0008).

## Medal rules

New file `app/game/medals.py`, pure Python. Tried as it stands:

```python
"""Medals (profile spec). Worked out from a user's finished runs, never stored."""

from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass
from uuid import UUID

from .scoring import Meters


@dataclass(frozen=True)
class FinishedRun:
    """What the medal rules know about a run."""

    id: UUID
    story_id: str | None  # None for a live run
    path: str
    meters: Meters
    rank: str


@dataclass(frozen=True)
class Medal:
    id: str  # also the name of its drawing
    name: str
    rule: str
    # Something false if the run does not count. Runs with equal values count once.
    counts: Callable[[FinishedRun], Hashable]
    goal: int = 1  # how many different values earn the medal
    secret: bool = False


@dataclass(frozen=True)
class Standing:
    done: int  # at most the medal's goal
    run_id: UUID | None  # the run that earned the medal, or None


# In the order of the profile page. A new medal is one entry here, and its drawing.
MEDALS = (
    Medal("first", "First response", "Finish your first run", lambda run: True),
    Medal(
        "good",
        "Good call",
        "Finish with rank A or S",
        lambda run: run.rank in ("A", "S"),
    ),
    Medal(
        "perfect", "Perfect command", "Finish with rank S", lambda run: run.rank == "S"
    ),
    Medal(
        "uptime",
        "Always online",
        "End with uptime 95 or more",
        lambda run: run.meters.uptime >= 95,
    ),
    Medal(
        "evidence",
        "Evidence keeper",
        "End with evidence 95 or more",
        lambda run: run.meters.evidence >= 95,
    ),
    Medal(
        "locked",
        "Locked down",
        "End with exposure 0",
        lambda run: run.meters.exposure == 0,
    ),
    Medal(
        "speed",
        "Rapid response",
        "End with speed 90 or more",
        lambda run: run.meters.speed >= 90,
    ),
    Medal(
        "explorer",
        "Explorer",
        "Finish 10 different paths",
        lambda run: run.story_id and (run.story_id, run.path),
        goal=10,
    ),
    Medal(
        "secret",
        "You're fired",
        "Finish with rank C",
        lambda run: run.rank == "C",
        secret=True,
    ),
)


def standings(runs: Iterable[FinishedRun]) -> dict[str, Standing]:
    """How far each medal is, by medal ID. `runs` are one user's, oldest first."""
    seen: dict[str, set] = {medal.id: set() for medal in MEDALS}
    earned_by: dict[str, UUID] = {}
    for run in runs:
        for medal in MEDALS:
            value = medal.counts(run)
            if value and medal.id not in earned_by:
                seen[medal.id].add(value)
                if len(seen[medal.id]) == medal.goal:
                    earned_by[medal.id] = run.id
    return {
        medal.id: Standing(len(seen[medal.id]), earned_by.get(medal.id))
        for medal in MEDALS
    }
```

- `app/api` turns records into `FinishedRun`, because `app/game` may not import `app/db`: `standings(finished_run(r) for r in reversed(db.list_runs(session, user.id)))`. Reversed is exactly oldest first, with the same fixed order for equal times.
- A run earned a medal first when `standing.run_id == run.id`.
- `counts` makes one rule for all medals: a plain medal has `goal=1`, and Explorer collects different `(story_id, path)` pairs. A live run has no `story_id`, so it never counts there.
- **The ID of the secret medal is `secret`,** in the database, the code and the file name. An ID such as `fired` would give the name away in an address.

## Database

Migration `0004`. It must use plain `op` calls:

```python
"""The displayed medal, the picture and uploaded pictures

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("medal", sa.String(32), nullable=True))
    op.add_column("users", sa.Column("picture", sa.String(32), nullable=True))
    op.create_table(
        "uploads",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(22), nullable=False),
        sa.Column("content_type", sa.String(10), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/webp')",
            name=op.f("ck_uploads_content_type"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_uploads_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_uploads")),
    )
    op.create_index(op.f("ix_uploads_key"), "uploads", ["key"], unique=True)


def downgrade() -> None:
    op.drop_table("uploads")
    # Not batch_alter_table: in SQLite it makes the table again without the index on
    # lower(username).
    op.drop_column("users", "picture")
    op.drop_column("users", "medal")
```

**Do not use `batch_alter_table` on `users`.** In SQLite, dropping a column in batch mode makes the table again and silently loses `uq_users_username_lower`, the index that keeps usernames unique. This was tried. `ADD COLUMN` and `DROP COLUMN` work directly in SQLite 3.35 and later.

| Table | Column | Notes |
|---|---|---|
| `users` | `medal` `String(32)`, null | ID of the displayed medal. Null: none |
| `users` | `picture` `String(32)`, null | ID of a ready-made picture, or `upload`. Null: the first letter |
| `uploads` | `user_id`, primary key | Foreign key to `users.id`, `ON DELETE CASCADE`. One row for each user |
| `uploads` | `key` `String(22)`, unique | The random part of the address |
| `uploads` | `content_type` `String(10)` | `image/png`, `image/jpeg` or `image/webp`, with a check |
| `uploads` | `data` `LargeBinary` | At most 300 KB; the API checks it |

The model is `Upload`, without a relationship from `User`, so that no query loads the content by accident. The lists of medals and pictures are in code, so the two columns in `users` have no check in the database: a new item needs no migration.

New file `app/db/profiles.py`:

| Function | What |
|---|---|
| `set_medal(session, user_id, medal)`, `set_picture(session, user_id, picture)` | One `UPDATE` of the user, and commit |
| `save_upload(session, user_id, key, content_type, data)` | `UPDATE users SET picture = 'upload'`, `DELETE` the old upload, `INSERT` the new one, one commit |
| `delete_upload(session, user_id)` | Sets `picture` to null only where it is `upload`, deletes the row, commit |
| `upload_key(session, user_id)` | The key or `None`; selects only the key |
| `find_upload(session, key)` | A row with `content_type` and `data`, or `None`. **The only query that selects `data`** |

- In `save_upload` the `UPDATE` comes first on purpose. It locks the user's row, so two uploads at once take turns, and neither breaks the primary key.
- `picture = 'upload'` without a row can happen if a choice and a removal cross. It is harmless: without a key, there is no picture, so the letter is shown.
- `leaderboard()` also selects `User.medal`, `User.picture` and `Upload.key.label("upload_key")`, with `.outerjoin(Upload, Upload.user_id == Run.user_id)`.

## Routes

New file `app/api/profile.py`, with its own router under `/api`. No route takes a username or a user ID.

| Route | Request | Success | Errors |
|---|---|---|---|
| `GET /api/profile` | | 200, the profile | 401 |
| `PUT /api/profile/medal` | `{"medal": "good"}` or `{"medal": null}` | 200, the profile | 401, 409 `you have not earned this medal`, 422 |
| `PUT /api/profile/picture` | `{"picture": "robot"}`, `"upload"` or `null` | 200, the profile | 401, 409 `you cannot choose this picture`, 422 |
| `PUT /api/profile/upload` | The bytes of the picture as the body | 200, the profile | 401, 413 `the picture is larger than 300 KB`, 415 `the picture must be PNG, JPEG or WebP` |
| `DELETE /api/profile/upload` | | 200, the profile, also if there was no upload | 401 |
| `GET /api/pictures/{key}` | No login | 200, the picture | 404 `picture not found` |

401 is always `not logged in`. 422 is for a body with a missing, extra or wrong field; `null` must be sent, not left out. An unknown medal, a medal that is not earned and the secret one all get the same 409.

```json
{"username": "Dana", "runs": 1, "best_score": 90,
 "medal": {"id": "good", "name": "Good call", "url": "/static/medals/good.svg"},
 "picture": {"id": "robot", "name": "Robot", "url": "/static/pictures/robot.svg"},
 "medals": [
   {"id": "first", "name": "First response", "url": "/static/medals/first.svg",
    "rule": "Finish your first run", "earned": true, "progress": null},
   {"id": "explorer", "name": "Explorer", "url": "/static/medals/explorer.svg",
    "rule": "Finish 10 different paths", "earned": false, "progress": {"done": 1, "goal": 10}},
   {"id": "hidden", "name": "???", "url": "/static/medals/hidden.svg",
    "rule": "A secret. Find it yourself.", "earned": false, "progress": null}],
 "pictures": [{"id": "robot", "name": "Robot", "url": "/static/pictures/robot.svg"}]}
```

- `medal` and `picture` are null if there is none, and `best_score` is null without runs. The example shows 3 of 9 medals and 1 of 8 pictures.
- `progress` is sent only for a medal with a goal above 1 that is not earned.
- `pictures` holds what this user can choose. The upload comes last, as `{"id": "upload", "name": "Uploaded picture", "url": "/api/pictures/<key>"}`.
- A locked secret medal has the ID `hidden`, which is not in `MEDALS`, so choosing it gives 409.

Changes to answers that exist:

| Answer | New field |
|---|---|
| `POST /api/login` | `picture`, so the first screen can show it |
| `GET /api/leaderboard`, each row | `picture` and `medal`, each null or as in the profile |
| `result` of a finished run, from both run routes | `medals`: a list of `{id, name, url}`, `[]` if this run earned none first |

**The secret medal on the leaderboard.** If a row displays a secret medal, the route sends the hidden one unless the user who asks has earned it. So the route needs the standings of that user. Work them out once per request.

### Medals in a result

`make_choice` and `read_run` ask for the standings only when the run is finished. In `make_choice`, do it after `runs.update(...)`, when the run is saved and its lock is free. If this query fails, the player sees "Can't reach the server. Your choice may not have been counted.", and "Try again" shows the debrief, because the record exists.

### Reading an upload

FastAPI's `UploadFile` needs `python-multipart`, a new dependency. The raw body needs nothing:

```python
UPLOAD_MAX = 300 * 1024


async def upload_body(request: Request) -> bytes | None:
    """The body, or None if it is too large. Stops reading there."""
    data = b""
    async for chunk in request.stream():
        data += chunk
        if len(data) > UPLOAD_MAX:
            return None
    return data
```

- The route is a normal `def` with `data: Annotated[bytes | None, Depends(upload_body)]` **before** `user: CurrentUser`. The body is then read before the login check takes a database connection, so slow uploads cannot use up the connections. The 413 is raised in the route, so without a login the answer is still 401.
- `image_type(data)` returns the type or `None`:

| Type | First bytes |
|---|---|
| `image/png` | `89 50 4E 47 0D 0A 1A 0A` |
| `image/jpeg` | `FF D8 FF` |
| `image/webp` | `RIFF`, any 4 bytes, `WEBP` |

The `Content-Type` of the request is not read.

### Serving an upload

`key = secrets.token_urlsafe(16)`: 128 random bits, 22 characters. The answer has:

| Header | Value | Why |
|---|---|---|
| `Content-Type` | The stored type | From the bytes, never from the request |
| `X-Content-Type-Options` | `nosniff` | The browser cannot treat the file as a page or a script |
| `Cache-Control` | `private, no-store` | After logout, no copy stays in the browser |

The page's policy has `img-src 'self'`, and this address is on the same site, so **the security header does not change**. `no-store` costs little: in Chrome, five new `img` elements with the same address on one page made one request.

## Drawings

Medals and ready-made pictures are SVG files in `app/web/static/medals` and `app/web/static/pictures`, shown with `<img>`. The upload is an `<img>` too, so the browser has one way to show everything, and a new item needs no JavaScript.

| Folder | Files, each `.svg` |
|---|---|
| `medals` | `first`, `good`, `perfect`, `uptime`, `evidence`, `locked`, `speed`, `explorer`, `secret` (the briefcase), `hidden` (the question mark) |
| `pictures` | `intruder`, `commander`, `analyst`, `forensics`, `on-call`, `red-team`, `blue-team`, `robot` |

The names of the pictures are those of the design file. Do not draw or copy by hand. This script, kept outside the repo, makes all 18 files from the design file: `node extract.mjs docs/mockup/profile-medals.html app/web/static`

```js
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
const [design, out] = process.argv.slice(2);
const script = readFileSync(design, "utf8").match(/const G='[\s\S]*?(?=const Y=\{)/)[0];
const { D, X } = new Function(`${script}; return { D, X };`)();
const save = (folder, id, size, body) => {
  mkdirSync(`${out}/${folder}`, { recursive: true });
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}">${body}</svg>\n`;
  writeFileSync(`${out}/${folder}/${id}.svg`, svg);
};
const medal = (id, color, lines) => save("medals", id, 48,
  `<path d="M24 2l19 11v22L24 46 5 35V13z" fill="${color}"/><path d="M24 6l15.5 9v18L24 42 8.5 33V15z" fill="#0b0f14"/><path d="M24 6l15.5 9L8.5 33V15z" fill="${color}" opacity=".16"/><g fill="none" stroke="${color}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">${lines}</g>`);
["first","good","perfect","uptime","evidence","locked","speed","explorer","hidden"]
  .forEach((id, i) => medal(id, D[i][2], D[i][3]));
medal("secret", D[8][2], '<rect x="15" y="20" width="18" height="13" rx="2"/><path d="M20 20v-3h8v3M24 25v3"/>');
for (const [name, [back, lines]] of Object.entries(X)) {
  save("pictures", name.toLowerCase().replace(" ", "-"), 64,
    `<rect width="64" height="64" fill="${back}"/><circle cx="32" cy="30" r="30" fill="#fff" opacity=".05"/><g stroke-linecap="round" stroke-linejoin="round">${lines}</g>`);
}
```

Set 2 of the design file (threats and tools) is not extracted.

## The browser

### Login of the tab

`api.js` keeps the picture with the login: `{ token, username, picture }`. `logIn()` takes it from the login answer. Every profile answer updates it before the screen is built. `setLogin(null)` deletes it at logout and at an ended login. A login that was saved before this change has no picture, which counts as null.

`request()` sends every request with `cache: "no-store"`. Without it, Chrome keeps the profile answer on disk after logout, with the medals and the address of the picture. This was seen in the Chrome checks.

New in `api.js`: `picture()`, `profile()`, `setMedal(id)`, `setPicture(id)`, `upload(blob)` and `removeUpload()`. `request()` gets an option for a body that is not JSON. It must not set `Content-Type` itself: `fetch` takes it from the blob.

### Preparing the picture

New file `picture.js`, with one exported function, `prepare(file)`. It returns a blob or throws an error with the text for the player.

1. `file.type` must be `image/png`, `image/jpeg` or `image/webp`: "Choose a PNG, JPEG or WebP picture."
2. `file.size` must be at most `10 * 1024 * 1024`: "This file is larger than 10 MB. Choose a smaller one."
3. `createImageBitmap(file)`. If it fails: "This picture can't be read. Choose another one."
4. Fill a canvas of 256 by 256 with `#111821`, then draw the centered square with `imageSmoothingQuality = "high"`.
5. `canvas.toBlob(..., "image/jpeg", 0.9)`.

- **Never use `URL.createObjectURL`,** as the design file does. The page's policy blocks `blob:` pictures. This was tried. `createImageBitmap` is not affected.
- JPEG works in every browser; Safari cannot write WebP. Transparent parts get the panel color. A picture of pure noise, the worst case, was 55 KB.
- Drawing again drops everything else in the file, such as the location of a photo. `createImageBitmap` turns the photo upright by default. That was not tried here: check it with a real phone photo.

### Pages and actions

`PROFILE = "#profile"` joins the addresses: `openList("profile", api.profile, screens.profile)`. The menu gets `{ act: "profile", icon: "person", text: "Profile" }` as the last line of `MENU`. The icon exists.

| Action | What |
|---|---|
| `profile` | `go(PROFILE)` |
| `medal`, `picture` | Sends the ID of the button, or `null` if it has `aria-pressed="true"` |
| `removeUpload` | `api.removeUpload()` |
| `change` event of the file input | `prepare()`, then `api.upload()` |

All four go through one function:

```js
/** One change on the profile page. `keep` is the control that keeps the focus. */
async function changeProfile(send, keep, spoken) {
  try {
    const profile = await send();
    show(screens.profile(profile, { keep }), { spoken: spoken(profile) });
  } catch (error) {
    if (error.status === 409) await loadPage(); // it changed in another tab
    else showPageError(error, "profile");
  }
}
```

- For an upload, an error of `prepare()`, a 413 or a 415 loads the profile again and shows it with the message on top, which gets the focus. For 413 and 415 it is "The server did not accept this picture. Choose another one."
- Do not keep the profile in a variable of `app.js`. Then there is nothing to forget at logout.
- The `change` listener must check `busy`, call `disableButtons()` and run in `whileBusy()`, as a click does. `disableButtons()` must also disable the file input.
- Status line: "Displaying Good call.", "No medal displayed.", "Picture: Robot.", "No picture. Your first letter is shown." and "Your upload was removed."
- The status line of a debrief adds "Medal earned: First response, Always online, You're fired."

**Focus and scrolling.** `show()` moves the focus to `[data-focus]` and scrolls to the top of the screen. After a choice that would throw a player from the pictures back to the top. So `profile(profile, { keep, message })` puts `data-focus` on the control named by `keep`, without `tabIndex = -1`, and returns `stays: true`. `show()` then leaves out the scrolling. After an upload or a removal, `keep` is the file input.

### Screens

```
div.me1
├ span.avatar      the picture or the letter
├ h2               the username, gets the focus when the page opens
│ p.shown          medal, "Displaying: Good call"; or "No medal displayed"
└ dl.stats         runs, best score ("–" if null), medals "6 / 9"
div.sub            h2 "Medals", "Choose one to show on the leaderboard. Press it again to show none."
ul.meds > li
├ button.medal     earned: aria-pressed, img, b name, small rule, span.tick if chosen
└ div.medal.locked not earned: the same, plus span.sr "Not earned"
div.sub            h2 "Picture", "Choose one, or upload your own. Press it again to show your first letter."
ul.pics > li > button.pic   aria-pressed, aria-label and title = the name, img, span.tick if chosen
div.up
├ label.go.upload  input[type=file].sr with accept, "Upload your own"
├ button.go.alt    "Remove my upload", only if there is one
└ p                "PNG, JPEG or WebP, up to 10 MB. It is cropped to a square."
```

- Page title `Profile - Incident Command`. Top bar `INCIDENT COMMAND // PROFILE` and `STANDBY`. `page: "profile"`.
- Explorer: `Finish 10 different paths: 4 of 10` while `progress` is there, otherwise the rule alone.
- Make numbers strings: `el()` skips the number 0.
- `avatar(username, picture)` builds the badge everywhere. With a picture: an `img` with the alt text `Picture: Robot`. If its `error` event fires, replace it with the letter. The letter is `aria-hidden`, because the username stands beside it.
- `menu()` and `show()` take the picture next to the username. The logo and the letter stay `aria-hidden`; a picture is not.
- Leaderboard: in the rows the avatar is the first child of `div.player`; in the podium it stands above it, between the score and the name. The medal is `img.pin` with the alt text `Medal: Good call` and the same `title`, between the username and "You".
- Debrief and saved run: `ul.won` between the score and the four results, left out if the list is empty. Each `li`: the medal, `span` "Medal earned", `b` the name.
- An `img` beside its own name in text has `alt=""`.

## Styles

Drawn and measured in Chrome. The `@media` block goes after the existing phone rules.

```css
/* Profile, medals and pictures */
.avatar img,.pic img{display:block;width:100%;height:100%;object-fit:cover}.avatar{overflow:hidden}
.me1{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:22px;align-items:center;background:linear-gradient(100deg,#17402a,#0d1712 60%);border:1px solid #1f3a28;border-radius:12px;padding:22px}
.me1 .avatar{width:112px;height:112px;border-radius:22px;font-size:60px}.me1 h2{font:700 30px/1.15 var(--mono);overflow-wrap:anywhere}
.shown{display:flex;align-items:center;gap:8px;margin-top:8px;color:var(--dim)}.shown img{width:30px;height:30px}
.stats{display:flex;gap:22px}.stats div{display:flex;flex-direction:column-reverse}.stats dd{font:700 28px/1.1 var(--mono)}.stats dt{color:var(--dim);font-size:14px}
.sub{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin:26px 0 12px}.sub h2{font-size:21px;font-weight:600}
.meds{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}
.medal{position:relative;width:100%;height:100%;display:grid;grid-template-columns:54px minmax(0,1fr);gap:2px 12px;align-items:center;text-align:left;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px;min-height:92px}
button.medal{cursor:pointer}button.medal:hover:enabled{border-color:var(--green)}button.medal:disabled{cursor:default}
.medal img{width:54px;height:54px;grid-row:span 2}.medal b{align-self:end;font-weight:600;line-height:1.25}.medal small{align-self:start;color:var(--dim);font-size:14px;line-height:1.35}
.medal[aria-pressed=true]{border-color:var(--green);background:#13211d;box-shadow:0 0 18px #39ff8826}
.locked img{filter:grayscale(1);opacity:.35}.locked b{color:var(--dim)}
.tick{position:absolute;top:4px;right:4px;width:20px;height:20px;display:grid;place-items:center;border-radius:50%;background:var(--green);color:#06120b;font:700 13px/1 var(--mono)}
.pics{display:grid;grid-template-columns:repeat(auto-fill,minmax(68px,1fr));gap:10px;max-width:560px}
.pic{position:relative;display:block;width:100%;aspect-ratio:1;padding:0;border:2px solid transparent;border-radius:16px;overflow:hidden;background:none;cursor:pointer}
.pic[aria-pressed=true]{border-color:var(--green);box-shadow:0 0 16px #39ff8855}
.up{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:center;border:2px dashed var(--line);border-radius:12px;padding:20px;margin-top:16px}.up p{flex-basis:100%;color:var(--dim);font-size:14px}
.upload{position:relative;cursor:pointer;display:inline-flex;align-items:center}.upload:focus-within{outline:2px solid var(--blue);outline-offset:3px}.upload:has(:disabled){opacity:.45;cursor:default}
.board .avatar{flex:none}.pin{flex:none;width:26px;height:26px}
.podium .avatar{width:48px;height:48px;border-radius:12px;font-size:24px}
.won{display:flex;flex-wrap:wrap;gap:10px 18px;margin-bottom:20px}.won li{display:flex;align-items:center;gap:10px;border:1px solid var(--green);border-radius:8px;background:#13211d;padding:8px 14px}.won img{width:40px;height:40px}.won b{display:block;line-height:1.25}.won span{color:var(--dim);font-size:14px}
@media(max-width:700px){
.me1{grid-template-columns:auto minmax(0,1fr);gap:14px;padding:16px}.me1 .avatar{width:76px;height:76px;border-radius:16px;font-size:42px}.me1 h2{font-size:22px}.stats{grid-column:1/-1}
.meds{grid-template-columns:minmax(0,1fr)}.medal{min-height:78px}.podium .avatar{width:40px;height:40px}}
```

## Where the build differs from the design file

| Design file | Build | Why |
|---|---|---|
| The chosen medal and picture have only a green border | Also a check mark | A choice must be marked with more than color |
| A ready-made choice drops the upload | The upload stays as a ninth picture until it is replaced or removed | It is one of the choices, next to the ready-made pictures |
| Medal and picture cannot be set to none | A second press does it | Both can be none |
| No way to remove an upload | "Remove my upload" | The user can remove it |
| Locked medals are disabled buttons | Plain boxes | They do nothing. Also, every button is disabled during a request, so earned medals would flash grey |
| A `blob:` preview of the upload | The picture from the server | The security header blocks `blob:` |
| Sample tabs with "Store" | No Store | #49 |
| Drawings as inline SVG | The same drawings as files | Text is never set as HTML, and new items need no code |

## Files and functions

| File | What |
|---|---|
| `app/game/medals.py` (new) | Above. Export `MEDALS`, `FinishedRun`, `Medal`, `Standing`, `standings` |
| `app/db/models.py`, `app/db/profiles.py` (new), `app/db/runs.py`, `app/db/__init__.py` | Above |
| `app/db/migrations/versions/0004_profile.py` (new) | Above |
| `app/api/medals.py` (new) | `HIDDEN`, `user_standings(session, user_id)`, `medal_name(medal_id, standings)` (the hidden one if it is secret and not earned, `None` for null or an unknown ID), `medals_of_run(standings, run_id)`, `medal_views(standings)` |
| `app/api/pictures.py` (new) | `PICTURES` (ID and name, in the order of the design), `picture_choices(upload_key)`, `picture_view(choice, upload_key)`, `UPLOAD_MAX`, `upload_body`, `image_type` |
| `app/api/profile.py` (new) | The six routes, and `profile_view(session, user)`, which five of them return |
| `app/api/schemas.py` | `MedalName`, `Progress`, `MedalView`, `PictureView`, `ProfileView`, `MedalChoice`, `PictureChoice`; `medals` in `Result`; `picture` in `LoginView`; both in `LeaderboardEntry`; `run_view(run, story, medals)` |
| `app/api/saved.py` | `saved_view(record, story, medals)`, `leaderboard_entry(row, story, user_id, standings)` |
| `app/api/routes.py` | `make_choice`, `read_run`, `leaderboard` |
| `app/api/accounts.py`, `app/auth/accounts.py` | `Login` gets the field `user` in place of `username`, so the route can build `picture` |
| `app/api/__init__.py`, `app/main.py` | The new router |
| `app/web/static` | `medals/`, `pictures/`, `picture.js` (new); `api.js`, `app.js`, `screens.js`, `style.css` |
| `tests/test_medals.py`, `tests/test_profile.py` (new) | The rules; the routes, with a migrated file and real tokens |
| `tests/test_db.py`, `tests/test_auth.py`, `tests/test_leaderboard.py`, `tests/test_api.py`, `tests/test_web.py` | The new table, fields and files. Four tests compare whole answers or the list of tables, and must change |

`app/api/medals.py` and `app/api/pictures.py` must not import `routes.py` or `profile.py`. No change to `app/web/routes.py` or the text of the security header test.

## Decisions

1. **Medals are worked out, not stored.** Older runs count, a medal cannot be given twice, and a wrong rule is fixed by changing code. A table would need a backfill and a guard against two awards at once. The price is one small query for each profile, leaderboard and debrief.
2. **The displayed medal is checked when it is chosen, not when it is shown.** Runs are never deleted, so an earned medal stays earned. Checking each row of the leaderboard would need the runs of 20 users.
3. **The secret stays secret on the leaderboard too.** Otherwise the first player to display it would tell everyone its name.
4. **409, not 403 or 404, for a choice that is not possible.** The request is valid but does not fit the user's state, as for a choice in a finished run. One answer for "not earned" and "unknown" hides the secret.
5. **An uploaded picture is public at a random address.** The alternatives: loading it with `fetch` and the token needs `blob:` in the security header; a cookie needs CSRF protection (ADR 0009); a token in the address would put a login in logs. The picture is shown to every player on the leaderboard anyway. Write this down as ADR 0010.
6. **Pictures live in their own table.** The login check loads the whole user on every request. A column in `users` would load up to 300 KB each time.
7. **The server does not decode the picture.** That needs an image library, and decoding files from strangers is a risk of its own. The recognized type and `nosniff` make a false picture harmless: it is only a broken image.
8. **The picture comes with the login answer.** A separate request at every page load would add a step that can fail before the first screen. The price: a change on another device appears here only after the profile is opened.
9. **Every change returns the whole profile.** The page then always shows what the server has, and the browser has no rules of its own.
10. **SVG files, not drawings in `screens.js`.** Some pictures have over ten shapes in several colors. As files they are checked, cached and added without code.

## Risks / Trade-offs

- [Nobody checks uploaded pictures, and every logged-in user sees those of the top 20] → Accepted for a course project, and written in `SECURITY.md`. To take one down: `DELETE FROM uploads WHERE user_id = ...`. The letter then appears by itself. Decide again before the deployment (#31).
- [A direct request can store any 300 KB that start like a picture] → One row for each user, replaced each time. Nothing limits the number of accounts, which is already so today.
- [Not run on Postgres] → Run the migration, two uploads at once and the leaderboard on a Postgres container if Docker is running. Otherwise say so in the PR and check it at the deployment (#31).
- [Two runs of one user that end in the same second can be saved in the other order, and the first debrief then loses a medal at a refresh] → Accepted: it needs two tabs, and the medal itself stays earned.
- [A changed rule can take away a medal that somebody displays] → The profile and the leaderboard would still show it as displayed. Clear the column in a migration if that ever happens.
- [The repo is public, so the secret medal can be found there] → Accepted. The game itself never tells.
- [With one story, a player who repeats known paths can collect everything in one evening] → Accepted until more stories exist (#28).

## Migration Plan

1. Run `uv run alembic upgrade head`, then start the new version. The new version cannot run without the new columns: every request with a login would fail.
2. The old version works with the new tables, so going back needs no downgrade.
3. `alembic downgrade 0003` deletes all uploads and choices. Medals are not affected, because they come from the runs.
