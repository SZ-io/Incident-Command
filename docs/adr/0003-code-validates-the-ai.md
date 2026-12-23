# 0003: Code validates the AI

**Context:** an AI model can return broken JSON, real IP addresses or options with no trade-off.

**Decision:** the AI writes the turn, but code decides if it is accepted. A bad turn is rejected, not repaired, even where the design says to limit a value. Code, not the AI, computes the score.

**Consequences:**
- Live turns and offline stories follow the same rules.
- A rejection names every broken rule, so the error can go into a retry prompt.
- Strict rules mean more rejected turns. The chosen model must get at least 27 of 30 turns accepted on the first attempt.

The validator exists. Scoring (#8) and retry (#23) are not built yet.
