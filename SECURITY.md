# Security Policy

This is a student course project. Only the latest version on the main branch is supported.

## Reporting a problem

Please don't open a public issue for security problems. Contact the repository owner privately through GitHub.

## Secrets

API keys and database URLs are never committed. They are kept in environment variables.

The key of OpenRouter (`OPENROUTER_API_KEY`) is used only in `app/llm` ([ADR 0013](docs/adr/0013-openrouter-client.md)):

- It is sent only to `openrouter.ai`. Redirects and proxies from the environment are not used.
- It is in no error, traceback or log line of the client. The same holds for the prompt and the answer. Tests check this for every kind of error.
- A key with the wrong form gives a warning that does not show it.
- Set a spend cap of $5 on the key at OpenRouter. The code can't do this.
- The browser learns only whether live mode is offered, and never why a call failed.

## Live mode

- **Known limit: until #26 there is no limit for each player.** Any registered user can start live runs until the cap of the key is used up. So don't set the key on a public server yet.
- **What limits the cost now:** at most 12 AI calls at once on the server, a price limit for each call, one automatic retry and 3 presses of "Try again" for each turn. A run costs at most about 11 cents ([ADR 0014](docs/adr/0014-live-turns-in-the-background.md)).
- **What is sent to the AI:** the turns, the choices and the meters of the run. No username, ID or text of a player.
- **What the AI writes is not trusted.** Code checks each turn, and the page shows it only as text, never as HTML.
- **What the player can't see before the last choice:** the effects, the lessons, the letter of the sound option and the prepared turns. The letter is also in no log line.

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

- **Many requests at once:** at most 15 requests use the database at the same time. Others wait up to 5 seconds and then get 503. The page and `GET /health` need no place, so they always answer ([ADR 0012](docs/adr/0012-limits-on-requests.md)).
- **Clients that never read their answer** hold no database connection, because it is given back before the answer is sent.
- **Large requests:** a body can have at most 16 KB, or 300 KB for a picture upload. A larger one gets 413 before the login check, also if it declares no length or a false one. The answer never repeats what was sent.

Known limits, looked at again before the deployment (#31):

- **Very many connections at once:** each can hold up to 300 KB of an upload. About 1,000 of them could fill the 512 MB of Render's free plan.
- **Clients that send very slowly** hold a connection and up to 300 KB of memory, but no thread and no database place.
- **Many logins at once:** a login keeps its database place while its password is hashed, at most 4 at a time. On a slow processor, others can then get 503.

## Store

- **Who can buy:** only a logged-in user, and only for themselves. No store route takes a username or a user ID.
- **The price** comes from the list in the server's code. A request that names a price is refused.
- **The balance** is worked out by the server from saved runs and purchases. Purchases of one user are handled one after the other, so two at the same moment cannot spend the same points ([ADR 0011](docs/adr/0011-points-and-purchases.md)).
- **Pictures and frames** can be used only if the user bought or unlocked them. A locked secret gets the same answer as one that does not exist.
- **What is public about the two secrets:** the API sends the name, rule and drawing of a secret only to a user who has unlocked it. If another player uses it, everybody sees the drawing or the frame, named "???". The drawing of the secret picture and the style of the secret frame are public files, like every file of the page, so a curious player can find how they look. Their names and rules are not in those files, but they are in this public repository.

## Uploaded pictures

- **Public address:** an uploaded picture is served without a login, at a random address that cannot be guessed ([ADR 0010](docs/adr/0010-public-addresses-for-uploaded-pictures.md)). Anyone who has the address can open it until the picture is replaced or removed. The leaderboard gives the addresses of its players to every logged-in user.
- **What the server checks:** the size, at most 300 KB, before the login, and then the first bytes, which must be those of a PNG, JPEG or WebP file. The type that the request claims is not used. The picture is served with the recognized type and `nosniff`, so a false picture cannot run as a page or a script.
- **What the browser removes:** it draws the picture again before the upload, so notes in a photo, such as its location, are not sent. A program that calls the API directly can skip this.
- **After logout** the browser keeps no copy, because the answer says `no-store`.
- **Known limit: nobody checks what a picture shows.** To take one down, run this on the database. The page then shows the first letter of the username:

  ```sql
  DELETE FROM uploads WHERE user_id = (SELECT id FROM users WHERE lower(username) = lower('Dana'));
  ```

  The user can upload again. This is decided again before deployment (#31).
