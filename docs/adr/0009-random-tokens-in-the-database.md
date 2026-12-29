# 0009: Random login tokens, stored hashed in the database

**Context:** saved runs, the leaderboard and the live-run limit need to know who sends a request. A login lasts 24 hours, and logging out must end it at once.

**Decision:** a login gives a random token (`secrets.token_urlsafe(32)`). The database keeps only its SHA-256, the user and the expiry time. The client sends the token in the header `Authorization: Bearer`. The browser UI (#19) will keep it in `sessionStorage`.

**Alternatives:**
- A signed JWT needs no query, but it needs a secret and another dependency, and logout would only delete the browser's copy.
- An HttpOnly cookie cannot be read by a script, but an injected script could still act as the user. It also needs CSRF protection, and a `Secure` flag that differs between local HTTP and production.

**Consequences:**
- Logout works at once, a restart does not end a login, and a deleted user's tokens stop working. There is no secret to manage.
- The table cannot be used to log in. A fast hash is enough, because a random token cannot be guessed. Passwords use Argon2id instead.
- Each request that needs login costs one short query, so the game needs a migrated database, even offline.
- The browser never sends the token by itself, so there is no CSRF. A script injected into the page could read it. The page's Content-Security-Policy, text that is never set as HTML ([ADR 0008](0008-browser-ui-without-a-build-step.md)) and the 24-hour limit reduce that risk.
- A new browser tab needs a new login.
- The token is sent as it is, so the deployed app must use HTTPS only (#31).
