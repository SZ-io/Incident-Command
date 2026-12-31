# 0004: Live and offline modes

**Context:** live AI needs an API key, costs money and can fail. Course staff must be able to play and grade the game without a key.

**Decision:** offer two modes. In live mode the AI writes each turn. In offline mode the player picks a stored story. Offline mode is always available, even when a key is set.

**Consequences:**
- The offline game is built first (M1), and live AI later (M3).
- If live AI fails, the player gets a retry button. The app never switches to an offline story silently.
- Offline stories are written at build time and must pass the same validator.

Both modes are built. Live mode is offered only if the server has a usable key ([ADR 0014](0014-live-turns-in-the-background.md)). It has no AI debrief (#25) and no daily limit (#26) yet.
