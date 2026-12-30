# 0011: Points worked out from runs, and purchases behind a lock

**Context:** finished runs earn points, and the store sells pictures and frames for them ([how it works](../how-it-works.md#points-and-the-store)). Two purchases can arrive at the same moment, on Neon Postgres and on local SQLite ([ADR 0002](0002-neon-and-sqlite.md)).

**Decision:**
- The balance is not stored. It is the points of the user's saved runs minus the prices the user paid, worked out each time.
- A purchase stores the price that was paid.
- A purchase is one transaction. It first runs an `UPDATE` of the user's row that changes nothing, and only then reads the purchases and the runs, checks the balance and inserts one row. The update makes a second purchase of the same user wait. On Postgres it locks the user's row, and on SQLite the file. The primary key, the user and the item, is a second guard.

**Alternatives:**
- A stored balance would make a purchase one conditional `UPDATE`, but every saved run would have to change it too, exactly once, and older runs would need a backfill.
- `SELECT ... FOR UPDATE` does nothing on SQLite, so it would look right and protect nothing there.
- Serializable transactions on Postgres need a loop that tries again.
- A lock in memory stops working with a second server process.

**Consequences:**
- Runs from before the store count, and points and purchases cannot drift apart.
- The price is one read of the user's runs for each store page and each purchase.
- A new price changes no old balance.
- The update must stay before the reads. `tests/test_store.py` fails without it: with 90 points, two items for 60 each are both bought, and the balance is −30. The same was tried on Postgres 17.
- A later change of the scoring or of the points rule changes balances, and can make one negative. Nothing can then be bought until it is above a price again. Decide this together with such a change.
- On SQLite, a purchase that waits more than 5 seconds gets 503.
