# Proposal

## Why

Anyone who has a run's ID can read and play that run, and the app does not know who its players are (issue #16). Saved runs (#17), the leaderboard (#18) and the live-run limit (#26) all need a known user, and the app is not deployed before login exists.

## What Changes

- Add registration, login and logout to the API.
- Store passwords only as hashes, and never repeat a password in an error answer. Today, the framework's default validation error repeats what was sent.
- Give a login token that works for 24 hours, until logout.
- **BREAKING**: starting, reading and continuing a run need a token. The browser game cannot be played until #19 adds the login screen, so this PR is held and merged right before #19.
- Tie each run in progress to the user who started it. To anyone else, it looks like an unknown run.
- Keep the story list public.

Out of scope: the login screen (#19), saving runs and My runs (#17), the leaderboard (#18), achievements (#48), the store (#49), live AI, password reset, email, social login, and a limit on login attempts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `accounts`: new requirements for logout and for error answers that never repeat the password. "Username and password rules" now defines a password character, "Login" says that the two kinds of failed login look the same, and "Token checking" covers a token that is still valid, a missing or invalid one, and a server restart.
- `runs`: "Login required to play" now includes reading a run and says that the story list is public. "Private runs" now says that another user's run looks the same as an unknown run.

## Impact

- Code: `app/auth` (new content), `app/db`, `app/api`, `app/game/run.py` (one field) and `app/main.py`. No change in `app/web`.
- API: three new routes; the three run routes can now return 401; validation errors no longer have the `input` and `ctx` fields.
- Database: migration `0002` adds a `tokens` table. The game now needs a migrated database.
- Dependency: `argon2-cffi`. No new environment variable.
- Docs: `docs/how-it-works.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/intent.md`, a new ADR 0009, ADR 0007 and the ADR index, `SECURITY.md`, `README.md` and `CLAUDE.md`.
