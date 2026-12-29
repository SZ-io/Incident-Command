# 0007: Runs in progress live in memory

**Context:** a run takes about 90 seconds and three requests. Between them, the server must remember the path, the meters and the turns shown. The `runs` table holds finished runs only.

**Decision:** keep runs in the memory of the server process, in `RunStore` (`app/api/store.py`). One lock covers each update, so two choices sent at the same moment cannot both count. Only the newest 1,000 runs are kept, finished ones included, so a player can reload the debrief.

**Alternatives:**
- A database table would survive a restart, but needs a migration and a cleanup of abandoned runs. Prefetched turns (#24) would be lost in a restart anyway.
- The browser could send its whole path each time, with nothing stored. But a player could then undo a choice, and live turns would have to be signed and hidden from the player.

**Consequences:**
- The app must run as one server process. With two, a request can reach the process that does not have the run, and the player gets 404. #31 must set one worker.
- A restart or deployment loses every run in progress, and finished runs too until #17 saves them. The player gets 404 and starts again.
- When a new run goes over the 1,000, the oldest run is dropped, even if it is still being played. Starting a run needs login (#16), but any logged-in user can still push out other players' runs by starting many.
