# 0007: Runs in progress live in memory

**Context:** a run takes about 90 seconds and three requests. Between them, the server must remember the path, the meters and the turns shown. The `runs` table holds finished runs only.

**Decision:** keep runs in the memory of the server process, in `RunStore` (`app/api/store.py`). Each run has its own lock, held for the whole of a choice, so two choices sent at the same moment cannot both count. The third choice includes the save to the database, so a slow save holds up only its own run. A shared lock covers only finding, adding and dropping runs. Only the newest 1,000 runs are kept, finished ones included.

**Alternatives:**
- A database table would survive a restart, but needs a migration and a cleanup of abandoned runs. Prepared turns (#24) are lost in a restart anyway.
- The browser could send its whole path each time, with nothing stored. But a player could then undo a choice, and live turns would have to be signed and hidden from the player.

**Consequences:**
- The app must run as one server process. With two, a request can reach the process that does not have the run, and the player gets 404. #31 must set one worker.
- A restart or deployment loses every run in progress. The player gets 404 and starts again. A finished run survives through its record in the database (#17): it is saved before memory changes, so a run never looks finished without a record.
- If the server misses that a save worked, memory still has the run at turn 3 while the record exists. Then the record decides.
- When a new run goes over the 1,000, the oldest run is dropped, even if it is still being played. Starting a run needs login (#16), but any logged-in user can still push out other players' runs by starting many.
- The prepared turns of a live run hang on its entry in `RunStore`. When the run is dropped, its AI calls are cancelled ([ADR 0014](0014-live-turns-in-the-background.md)).
