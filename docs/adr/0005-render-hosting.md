# 0005: Host on Render

**Context:** the project scope asks for free hosting (`docs/intent.md`).

**Decision:** host the app on Render. The database stays on Neon ([0002](0002-neon-and-sqlite.md)).

**Why:** Render runs a FastAPI server on a free plan and deploys from GitHub.

**Considered:** Netlify, rejected because it doesn't fit a long-running Python server.

**Consequences:**
- The free site sleeps when it is not used, so the first load is slow.
- Secrets are set as environment variables on the host, never in the repo.
- Deployment is issue #31. Nothing is deployed and the repo has no Render configuration yet.
