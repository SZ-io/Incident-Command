# 0004: Live and offline modes

**Context:** live AI needs an API key, costs money and can fail. Course staff must be able to play and grade the game without a key.

**Decision:** offer two modes. In live mode the AI writes each turn. In offline mode the player picks a stored story. Offline mode is always available, even when a key is set.

**Consequences:**
- The offline game is built first (M1), and live AI later (M3).
- If live AI fails, the player gets a retry button. The app never switches to an offline story silently.
- Offline stories are written at build time and must pass the same validator.

An offline run can be played through the API with one stored story, but there is no UI yet. Live mode is not built.
