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
- **The server log** does not show the values of a failed database query, so it cannot contain a password hash from one.
- A wrong password and an unknown username get the same answer after the same amount of hashing. Registration does show whether a username is taken.
- **In the browser**, the token is in `sessionStorage`, for one tab only. It is never in a URL. The password is not stored. A script injected into the page could read the token ([ADR 0009](docs/adr/0009-random-tokens-in-the-database.md)).
- **Copied tabs:** "Duplicate tab" and "Reopen closed tab" can copy the login. Logging out ends the token for every copy, but a copy keeps its last screen until its next request.
- **Logout without a server:** the tab deletes its token at once, but the token itself works until its 24 hours end. The page says so.
- **Known limit: there is no limit on login attempts.** The slow hash and the limit of 4 slow guessing down, but do not stop it. This is decided again before deployment (#31).

## Server load

Two known limits, to be fixed before the deployment (#30):

- **Many requests at once:** about 70 requests at the same moment, with a slow database, stop the whole server for 30 seconds. They hold a database connection while they wait for a thread.
- **Large request bodies:** the server reads a whole JSON body into memory, also without a login. A body of 300 MB raised the memory from 116 MB to 1.37 GB.

## Store

- **Who can buy:** only a logged-in user, and only for themselves. No store route takes a username or a user ID.
- **The price** comes from the list in the server's code. A request that names a price is refused.
- **The balance** is worked out by the server from saved runs and purchases. Purchases of one user are handled one after the other, so two at the same moment cannot spend the same points ([ADR 0011](docs/adr/0011-points-and-purchases.md)).
- **Pictures and frames** can be used only if the user bought or unlocked them. A locked secret gets the same answer as one that does not exist.
- **What is public about the two secrets:** the API sends the name, rule and drawing of a secret only to a user who has unlocked it. If another player uses it, everybody sees the drawing or the frame, named "???". The drawing of the secret picture and the style of the secret frame are public files, like every file of the page, so a curious player can find how they look. Their names and rules are not in those files, but they are in this public repository.

## Uploaded pictures

- **Public address:** an uploaded picture is served without a login, at a random address that cannot be guessed ([ADR 0010](docs/adr/0010-public-addresses-for-uploaded-pictures.md)). Anyone who has the address can open it until the picture is replaced or removed. The leaderboard gives the addresses of its players to every logged-in user.
- **What the server checks:** the size, at most 300 KB, and the first bytes, which must be those of a PNG, JPEG or WebP file. The type that the request claims is not used. The picture is served with the recognized type and `nosniff`, so a false picture cannot run as a page or a script.
- **What the browser removes:** it draws the picture again before the upload, so notes in a photo, such as its location, are not sent. A program that calls the API directly can skip this.
- **After logout** the browser keeps no copy, because the answer says `no-store`.
- **Known limit: nobody checks what a picture shows.** To take one down, run this on the database. The page then shows the first letter of the username:

  ```sql
  DELETE FROM uploads WHERE user_id = (SELECT id FROM users WHERE lower(username) = lower('Dana'));
  ```

  The user can upload again. This is decided again before deployment (#31).
