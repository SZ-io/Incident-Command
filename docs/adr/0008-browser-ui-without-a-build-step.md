# 0008: Browser UI without a build step

**Context:** the game needs a few browser screens: a story picker, the war room, an end screen and some messages. Story text, and later AI text (#23), must never run as HTML.

**Decision:** write the UI as plain HTML, CSS and JavaScript modules in `app/web/static`, served by FastAPI. All text is set with `textContent`, and the page's Content-Security-Policy allows scripts only from the app itself. The fonts are in the repo.

**Alternatives:**
- A framework such as React would add Node, packages and a build to CI and deployment, which is too much for this few screens.
- Escaping text into `innerHTML`, as the mockup does, is unsafe if one call is forgotten.
- Fonts from Google would need internet access and an exception in the policy.

**Consequences:**
- `uv run uvicorn app.main:app` is still all that is needed to run the game.
- Tests check the page's header, its files and that no script writes HTML. The behavior of the screens is checked by hand in Chrome. Browser tests are decided again at #23.
- The page has no inline scripts, `style` attributes or outside URLs. New code must keep to this, or the browser blocks it.
