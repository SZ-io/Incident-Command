# Proposal

## Why

Players have saved runs and a leaderboard, but nothing to collect and no way to look different from each other (issue #48). Medals give a reason to try other paths, and a profile with a picture gives each player a face on the leaderboard. The store (#49) needs both before it can sell anything.

## What Changes

- Add eight medals and one secret medal. Code works them out from the user's saved runs each time, so older runs count and nothing about them is stored.
- Show "Medal earned" in the debrief of the run that earned a medal first.
- Let the user display one earned medal, or none.
- Add eight ready-made pictures, and one uploaded picture for each user. Without a choice, the badge keeps the first letter of the username.
- Add the profile page at `#profile`, and "Profile" in the menu.
- Show the picture in the menu badge, and the picture and the displayed medal on the leaderboard.
- Add routes to read the profile, choose a medal, choose a picture, and upload and remove a picture. Add one public route that serves an uploaded picture at a random address.
- The login answer, the leaderboard rows and the result of a finished run each get new fields. No field is removed.
- Add migration `0004`: two columns in `users`, and the table `uploads`.
- Add the approved design as `docs/mockup/profile-medals.html`.

Out of scope: the store, points and the pictures of threats and tools (#49), a check of what an uploaded picture shows, a way to report a picture, choosing the part of a picture to keep, other players' profile pages, and medals that need live runs (#23).

## Capabilities

### New Capabilities

- `profile`: medals and their rules, the secret medal, the displayed medal, ready-made and uploaded pictures, and the profile page.

### Modified Capabilities

- `accounts`: the menu has "Profile" and shows the picture in the badge. An ended login returns to the profile page, and logging out leaves no picture behind.
- `runs`: a leaderboard row holds the picture and the displayed medal, and the page shows them.
- `game`: the profile page has its own address, and opening it does not change a run in progress.

## Impact

- Code: `app/game` (medal rules), `app/db` (models, migration, queries), `app/api` (new routes, leaderboard, results, login), `app/auth` (the login result) and `app/web/static`. No change in `app/stories`, `index.html` or `app/web/routes.py`.
- Database: the migration must run before the new version starts.
- Dependencies: none. The upload is sent as the raw request body, so `python-multipart` is not needed. The browser crops the picture, so no image library is needed.
- Security header: unchanged.
- Privacy: every logged-in user can see the pictures and displayed medals of the top 20 players. Anyone who has the random address of an uploaded picture can open it until it is replaced or removed.
