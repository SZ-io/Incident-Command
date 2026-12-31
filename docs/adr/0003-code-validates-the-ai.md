# 0003: Code validates the AI

**Context:** an AI model can return broken JSON, real IP addresses or options with no trade-off.

**Decision:** the AI writes the turn, but code decides if it is accepted. A bad turn is rejected, not repaired, even where the design says to limit a value. Code, not the AI, computes the score.

**Consequences:**
- Live turns and offline stories follow the same rules.
- A rejection names every broken rule, so the error can go into a retry prompt.
- Strict rules mean more rejected turns. The chosen model must get at least 27 of 30 turns accepted on the first attempt.

The validator, the scoring and the retry of a rejected turn ([ADR 0014](0014-live-turns-in-the-background.md)) are built. In the first real run, only 1 of 14 turns passed, and all others had a few words too many. So the word limits of options, hints and lessons were raised, because an AI can't count words exactly, and the retry now holds the real counts and the rejected turn. In the last three real runs, 17 of 21 turns passed on the first attempt, 2 on the retry and 2 not at all. #27 measures it with 30 turns.
