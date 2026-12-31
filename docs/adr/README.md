# Decision records

One short file per important decision: context, decision, consequences. To change a decision, add a new record and mark the old one as replaced.

0001 to 0007 were recorded on 2026-12-23, 0008 on 2026-12-28, 0009 and 0010 on 2026-12-29, 0011 on 2026-12-30, and 0012 to 0014 on 2026-12-31.

| # | Decision | In use now |
|---|---|---|
| [0001](0001-python-fastapi.md) | Python and FastAPI | Yes |
| [0002](0002-neon-and-sqlite.md) | Neon Postgres, with SQLite locally | Yes. All tests run on SQLite, and those of the database also on Postgres 18 |
| [0003](0003-code-validates-the-ai.md) | Code validates the AI | Yes, also for live turns |
| [0004](0004-live-and-offline-modes.md) | Live and offline modes | Yes. Live mode has no AI debrief and no daily limit yet |
| [0005](0005-render-hosting.md) | Host on Render | Not deployed |
| [0006](0006-normal-merge.md) | Merge PRs with a normal merge | Yes |
| [0007](0007-runs-in-memory.md) | Runs in progress live in memory | Yes |
| [0008](0008-browser-ui-without-a-build-step.md) | Browser UI without a build step | Yes |
| [0009](0009-random-tokens-in-the-database.md) | Random login tokens, stored hashed in the database | Yes |
| [0010](0010-public-addresses-for-uploaded-pictures.md) | Uploaded pictures at public random addresses | Yes |
| [0011](0011-points-and-purchases.md) | Points worked out from runs, and purchases behind a lock | Yes |
| [0012](0012-limits-on-requests.md) | Limits on requests, and no waiting while holding one | Yes |
| [0013](0013-openrouter-client.md) | The OpenRouter client | Yes |
| [0014](0014-live-turns-in-the-background.md) | Live turns are written in the background | Yes |
