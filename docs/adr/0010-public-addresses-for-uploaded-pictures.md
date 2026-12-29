# 0010: Uploaded pictures at public random addresses

**Context:** a player can upload a picture, and the leaderboard shows it to every logged-in player. The browser UI shows pictures with `<img>`, and an `<img>` cannot send the login token ([ADR 0009](0009-random-tokens-in-the-database.md)).

**Decision:** `GET /api/pictures/<key>` needs no login. The key is random (`secrets.token_urlsafe(16)`, 128 bits), and each upload gets a new one. The picture is stored in the database, in its own table. The answer has the type recognized from the first bytes, `X-Content-Type-Options: nosniff` and `Cache-Control: private, no-store`.

**Alternatives:**
- Loading the picture with `fetch` and the token needs `blob:` in the page's Content-Security-Policy.
- A cookie is sent by `<img>`, but it needs CSRF protection.
- A token in the address would put a login in logs and in the browser's history.
- Files on disk are lost at each deployment on Render's free plan, and a storage service is one more account and key.

**Consequences:**
- Anyone who has the address can open the picture until it is replaced or removed. The address cannot be guessed and holds nothing about the user.
- The page's security header stays as it was.
- The browser keeps no copy, so nothing is left after logout. The price is a new request for each page that shows the picture.
- The server does not decode the picture, so it needs no image library. A false picture is only a broken image, and the page then shows the first letter of the username.
- Nobody checks what a picture shows. `SECURITY.md` says how to take one down.
