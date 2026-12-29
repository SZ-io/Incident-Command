# Security Policy

This is a student course project. Only the latest version on the main branch is supported.

## Reporting a problem

Please don't open a public issue for security problems. Contact the repository owner privately through GitHub.

## Secrets

API keys and database URLs are never committed. They are kept in environment variables.

## Passwords and logins

- **Passwords** are stored only as Argon2id hashes (19 MiB of memory, 2 passes, 1 thread). At most 4 hashes run at once, so many logins together cannot fill the server's memory.
- **Login tokens** are random and work for 24 hours or until logout. The database holds only their SHA-256.
- **Error answers** never repeat what was sent, so they cannot contain a password.
- A wrong password and an unknown username get the same answer after the same amount of hashing. Registration does show whether a username is taken.
- **In the browser**, the token is in `sessionStorage`, for one tab only. It is never in a URL. The password is not stored. A script injected into the page could read the token ([ADR 0009](docs/adr/0009-random-tokens-in-the-database.md)).
- **Copied tabs:** "Duplicate tab" and "Reopen closed tab" can copy the login. Logging out ends the token for every copy, but a copy keeps its last screen until its next request.
- **Logout without a server:** the tab deletes its token at once, but the token itself works until its 24 hours end. The page says so.
- **Known limit: there is no limit on login attempts.** The slow hash and the limit of 4 slow guessing down, but do not stop it. This is decided again before deployment (#31).
