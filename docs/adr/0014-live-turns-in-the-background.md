# 0014: Live turns are written in the background

**Context:** one AI call can take 20 seconds, and a turn can need two of them. The browser gives up on a request after 15 seconds, and [ADR 0012](0012-limits-on-requests.md) forbids an AI call while holding a database place, a thread or a run's lock. The player should also wait as little as possible between two turns.

**Decision:** no request waits for the AI.
- **The page asks.** Starting, choosing and "Try again" answer at once, with the status `writing` if the turn is not there. The page then reads the run every second. The other new status is `failed`.
- **Two worlds** (`app/api/live.py`). Routes run in threads and own the runs and their locks. The calls run as tasks in the server's event loop, and a task only fills in its own `Draft`. A route takes a finished turn over when it reads the run or handles a choice, under the run's lock. So two tabs cannot start the next calls twice, and nothing is prepared for a player who is gone.
- **Prefetch:** when Turn 1 or 2 is taken over, the next turn is written for all three options. A choice keeps one of them and cancels the other two. A choice before its turn is ready waits for the same call.
- **Limits:** at most 12 AI calls at once on the server, and a turn that a player waits for gets the next free place. A turn has 60 seconds, with both attempts and every wait. One automatic retry, and at most 3 presses of "Try again" for each turn, each with its own automatic retry.
- **An error that a retry can't fix**, such as a wrong key or a spent budget, is never tried again. The player sees that live mode isn't available, and is never moved to an offline story.
- **The end of a run:** when a run is dropped from memory, or the server stops, its calls are cancelled. This is decided in the event loop, because a request can start drafts in the same moment and holds a lock that the other thread does not.
- **Secrets:** no answer before the last choice holds an effect, a lesson, the letter of the sound option, an idea of a mistake or a sign of the prepared turns. The log has the names of broken rules, and no text of the AI.

**Alternatives:**
- One request that waits up to 60 seconds: it needs a second kind of login check, a longer time limit in the browser, and still a way back after a reload.
- Server-sent events or WebSockets: the same login problem, and one open connection for each player, for at most three waits in a run.
- A task that adds the turn to the run itself: the event loop would have to wait for the run's lock, and a slow save would stop the whole server.
- Playwright for the page: the hard parts are on the server and have tests without a browser. The page was checked by hand with a pretend AI.

**Consequences:**
- A normal run makes 7 calls, and the worst one 32. Two of three prepared turns are thrown away. At the price limit that is about 1 cent and 11 cents.
- A cancelled call can still cost money.
- Asking adds up to one second of waiting, but only if the turn was not ready.
- Drafts are lost in a restart, like the run itself ([ADR 0007](0007-runs-in-memory.md)).
- In the first real run, on 2026-12-31, the validator rejected 13 of 14 turns, only because of too many words, and the run could not be finished. The word limits, the prompt and the retry were then changed ([ADR 0003](0003-code-validates-the-ai.md)), and three runs in a row were finished without "Try again". Later, one run ended because the AI got its rejected turn again after each press and only repeated it. So a press now asks for a new turn. With 9 to 12 seconds of reading, every next turn was ready at the choice. With a choice at once, the player waited 2 to 3 seconds.
- Until #26 there is no limit for each player, so live mode is not for a public server.
