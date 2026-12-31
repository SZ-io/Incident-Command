# Design

## Context

See proposal.md for the reason and `specs/` for the behavior. The approved look is `docs/mockup/story-map.html`: open it in a browser. This file and the specs win where they differ.

What exists and shapes the approach:

- `finished_runs()` in `app/api/medals.py` turns one user's records into plain values, oldest first. Medals, points and secrets are worked out from them, and never stored.
- `make_choice` calls `outcome()` after the third choice, and `read_run` calls it for every later answer. So the server already knows both what a run unlocked first and which answer is the first one.
- The IDs of the secrets are already neutral: medal `secret`, picture `secret-picture`, frame `secret-frame`. Their drawings have the same names.
- `screens.show()` replaces everything inside `#game`, and `app.js` ignores input for 500 ms after a new screen.
- The database rejects an offline run without a story ID (migration `0003`). So a saved run without one is always a live run.
- `tests/test_web.py` checks every script: no HTML from text, no outside address, no `localStorage`, and no name of a secret.

**Tried in a copy outside the repo** (31 Dec 2026): the map logic on the three real stories, the design's techniques under the real security header, and the menu with one more button, the last two in headless Chrome. **Not tried:** the new page itself, the animations and sounds inside the app, Safari, and screen readers.

## Goals / Non-Goals

**Goals:**
- What must stay hidden is never sent. The page has nothing to hide and says "not found" by itself.
- "Play once" is decided by the server, so the browser needs no memory of what was played.
- The security header does not change.

**Non-Goals:**
- A story, a point or an open window in the address. A refresh shows the first story.
- A volume control, or an animation that can be played again.

## Decisions

### The route

`GET /api/story-map` in `routes.py`, with `CurrentUser`, `Stories` and `DbSession`: one query, `db.list_runs`. The work is in a new `app/api/story_map.py`. It is not in `app/game`, because it needs the stories, and `app/game` may not import them.

```python
def story_map(runs: Iterable[FinishedRun], stories: Mapping[str, Story]) -> StoryMap:
    """`runs` are one user's, oldest first, so the newest run of a path wins."""
    found: dict[str, dict[str, FinishedRun]] = {id: {} for id in stories}
    for run in runs:
        if run.story_id in found:  # not a live run, and not a removed story
            found[run.story_id][run.path] = run
    return StoryMap(
        stories=[story_progress(story, found[story.id]) for story in stories.values()]
    )
```

`story_progress` builds the situations from the prefixes of length 1 and 2 of the found paths, sorted, each once. `option` is the text of the option that leads to the point, so by its form the answer cannot hold an option that was not chosen.

| Object | Fields |
|---|---|
| `StoryMap` | `stories` |
| `StoryProgress` | `id`, `title`, `situations`, `endings` |
| `Situation` | `path` ("A" or "AB"), `option`, `title` |
| `Ending` | `path` ("ABC"), `option`, `score`, `rank` |

- The browser counts the endings and ranks. 27 is a constant there: it draws 27 tiles anyway.
- The answer has 0.3 KB without runs and about 15 KB with all 81 endings.
- The title of Turn 1 is not sent, because the page never shows it.
- *Not chosen:* a full tree with `null` for the rest. It is easier to leak from, and says nothing more.
- *Not chosen:* leaving out the words when a story was changed, as the lessons do. The lessons explain numbers that no longer fit, but the map only names a path. The stories have not changed since they were added.

### Rare unlocks from the server

New `app/api/rare.py`:

| Unlock | ID | `effect` |
|---|---|---|
| Perfect command | `perfect` | `burst` |
| Casebook | `stories` | `stack` |
| You're fired | `secret` | `impact` |
| The boss | `secret-picture` | `flicker` |
| Legend frame | `secret-frame` | `ring` |

The effect names say how it moves, not what it is for. `Result` gets `unlocks: list[RareUnlock]`, in the order of the table, with `effect`, `kind` (`medal`, `picture` or `frame`), `name`, `rule` and `url` (null for the frame).

- `make_choice` fills it. `read_run` always sends `[]`. `Outcome` gets the field with an empty default, and `outcome(..., just_finished=True)` fills it.
- The rule text is the one of `medals.py` and `items.py`. The design file has slightly other words for three of them.
- The stamp has no text of its own: it is `name`, in capitals through CSS.
- *Not chosen:* sending the list every time and remembering in the browser what was played. Another browser or a cleared tab would play it again.
- The cost: if the reply to the third choice is lost, the animation never plays. The debrief still shows the medal.

### What the security header blocks

Tried with the exact header of `app/web/routes.py`:

| In the design file | Under the header | Instead |
|---|---|---|
| Inline `<script>` and `<style>` | Blocked: the page stays empty | `map.js`, `effects.js` and `style.css` |
| Google Fonts | Blocked | The same fonts are already in `static/fonts` |
| `innerHTML` for the tree, window, lines and stage | Throws `TypeError` (Trusted Types) | `el()`, and `createElementNS` for the lines |
| `style="--p:41%"`, `style="--c:..."` | Ignored | Progress: `node.style.setProperty("--p", ...)`. Colors: a class for each rank and effect |
| Inline drawings | Need `innerHTML` | `<img>` with the files that exist |
| `element.animate()`, `node.style.left`, canvas, Web Audio | Work | Kept |

`setAttribute("style", ...)` is ignored too, so it must not be used. No new drawing is needed: the three story pictures are the same as `stolen-key`, `phishing` and `malware` in `static/pictures`. The Legend animation shows the player's own picture, or first letter, inside the ring.

### Files in the browser

- `map.js`: the screen of the map. It gets the answer and returns a screen like those in `screens.js`.
- `effects.js`: the sounds, the mute setting and the animations.
- Both import `el` and other helpers from `screens.js`, which exports them. `screens.js` imports neither, so there is no cycle. `app.js` passes the mute state to the menu together with the username and picture.
- `app.js`: the address `#story-map`, the action of the button, the mute button, and the moments at which something plays.
- New classes start with `map-` and `fx-`, because `.sit`, `.pic` and `.in` of the design already mean something else in `style.css`.

### The map page

- Points carry `data-point`, never `data-act` or `data-option`. So a press sends nothing, disables nothing, and the keys A, B and C do nothing here.
- The lines are drawn from the real positions, again after a change of size (`ResizeObserver`) and after the fonts are loaded.
- The listeners on the page for a click outside and for Escape end themselves when the map is no longer in the document.
- The window opens below its point, inside the width of the map, and scrolls into view if it is below the screen.
- On a phone the rows are 8 pixels apart, not 5, so the areas of 44 pixels do not overlap.
- Found tiles fade in once. The design lets them blink, and up to 27 blinking tiles are hard to square with the limit on flashes.

### Animations

`effects.play(unlocks, user)` puts a fixed layer over the whole window, outside `#game`, and shows one unlock after another. Each lasts 3.4 seconds. `app.js` calls it only in `choose()`, after a reply with a finished run, and not if the address changed in the meantime. `effects.stop()` is called on `hashchange`.

**The layer is not a dialog.** It has `aria-hidden="true"` and takes no focus, so the debrief stays readable and the focus stays on the score heading. It catches clicks, so none reaches the debrief. When the focus moves in the debrief, all animations end, so a keyboard user never stands on a covered button. *Not chosen:* `<dialog>` with `showModal()`. It would return the focus by itself, but it hides the debrief from screen readers for up to ten seconds.

Large flashes, in milliseconds from the start of each animation:

| Effect | Flashes at | Most in one second |
|---|---|---|
| `burst` | 650 | 1 |
| `stack` | 1950 | 1 |
| `impact` | 1200 | 1 |
| `flicker` | 690, 1380, 1840 (the light goes on) | 2 |
| `ring` | 1450 | 1 |

- In `flicker`, the white flash of the design right after the light is left out.
- Each animation can be skipped only after 500 ms, and none flashes before 650 ms. So skipping cannot bring more than three into one second either.
- `impact`: the stamp leaves at 2000 ms, not 2500, so that the name below it can be read.
- The circle of the shock wave is hidden until the wave starts. In the design it stands still around the picture before that.
- With reduced motion, `play` builds the same card without `animate()`, canvas and stamp, for the same time.

### Sounds

- The five sounds of the rare unlocks are those of the design file. The boss gets three low notes and no voice. The file has none for the other events, so these are new. Their values stand in one table in `effects.js`, and the user judges them by ear after the build:

| Event | Sound |
|---|---|
| Start of an incident, when the loading screen appears | 196 Hz for 0.18 s, then 294 Hz for 0.35 s, triangle |
| Choice, at the press | 660 Hz for 0.07 s, triangle |
| Common medal, once for each debrief | 523 Hz, and 784 Hz from 0.15 s on, 0.3 s each, sine |

- One main volume of 0.5 lies behind everything, also the echo. Muting sets it to 0, so a playing sound stops at once. Skipping fades out only the sound of that animation.
- The `AudioContext` is created at the first sound. Every sound follows a click or a key press of the same page, so nothing is prepared before it.
- Every call is inside `try`, and the promise of `resume()` has its own `catch`: the design file leaves it out, and a refusal would be an error in the console. A sound is scheduled only once the audio runs, and dropped if that takes more than 300 ms.
- Sounds are on from the start, at this low volume.
- **The mute setting is in `localStorage`,** under `incident-command-muted`. `sessionStorage` would forget it in a new tab. The ban on `localStorage` in `tests/test_web.py` protects the login token, so it stays for every other script, and a test checks that `effects.js` uses only this key.

### The menu

Today's menu is exactly full at 360 pixels. One more button of 44 pixels overflows by 41. Measured in headless Chrome with the real `style.css`, a 20-character name and the widest frames:

- **Up to 700 pixels:** the menu goes from edge to edge, without side borders. All seven buttons and the badge fit at 360 pixels, each at least 44 wide.
- **From 1001 pixels:** the words take the place of the name, which shrinks to 18 pixels. With 9 instead of 13 pixels beside each word, and slightly smaller gaps, 74 pixels are left with the widest frame.
- **Between them:** 80 pixels are left for the name.

*Not chosen:* a second line on phones, or the button in the bar below the menu, because the menu is on every screen.

The button has `aria-pressed` and a name that never changes. `disableButtons()` and `act()` skip it, so it works during a request.

## Risks / Trade-offs

- [A later change adds a field and leaks a path] → One test plays each of the 81 paths and searches the whole answer for all other texts of the stories. Two options have the same words (`cicd-token-leak`, B, A and C, C), so the test compares sets of texts.
- [A comment or class in the new files names a secret] → The existing test already searches every file in `static/`. It gets the rule texts of the design file too. Words such as "fired" are forbidden also in "the event fired".
- [Flashes cannot be checked by a unit test] → The table above, and a recording of each animation in the browser check.
- [Safari can treat audio, `subgrid` or `color-mix` differently] → A check in Safari. If that is not possible, the PR says so.
- [The other branch changes the same docs] → Edits of a few lines, and `main` is merged into this branch before the final checks.
- [The layer covers "Play again" for up to about ten seconds with three unlocks] → Click, Escape and Tab.

## Migration Plan

No migration and no setting. Going back to the version before needs nothing: the only thing that stays behind is one unused value in `localStorage`.
