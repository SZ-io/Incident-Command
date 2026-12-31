# runs Specification

## Purpose
Tie each run to a logged-in user, save finished runs, and show them in "My runs" and on the leaderboard.

## Requirements

### Requirement: Login required to play
The system SHALL allow only logged-in users to start, read or continue a run, in both live and offline mode. The list of stories SHALL be public in the API. The browser SHALL show the login screen to a visitor who is not logged in, before the story list.

#### Scenario: Check 4 - starting without login
- **WHEN** a visitor who is not logged in tries to start a run
- **THEN** the request is rejected as not logged in
- **AND** no run is created

#### Scenario: Reading or continuing without login
- **WHEN** a visitor who is not logged in tries to read a run in progress or make a choice in it
- **THEN** the request is rejected as not logged in
- **AND** the run is unchanged

#### Scenario: Story list without login
- **WHEN** a visitor who is not logged in opens the list of stories
- **THEN** the list is returned

#### Scenario: Opening the page without login
- **WHEN** a visitor who is not logged in opens the game page
- **THEN** the login screen is shown, not the story list

### Requirement: Saving a finished run
The system SHALL save exactly one record when a run finishes, holding the user, path, final meters, score, rank, mode (live or offline), story ID and time. An offline run SHALL always have a story ID, and a live run SHALL have none. The time SHALL be the finish date and time in UTC. The debrief text SHALL NOT be saved.

#### Scenario: Check 5 - one complete record
- **WHEN** a logged-in user makes the third and last choice of a run
- **THEN** exactly one record is saved for that run
- **AND** it holds the user, path, meters, score, rank, mode, story ID and time
- **AND** the time is when the run finished, in UTC

#### Scenario: Last choice sent twice
- **WHEN** the last choice of the same run is submitted twice
- **THEN** there is still exactly one record for that run
- **AND** its path, meters and score are those of the first submission

#### Scenario: Dana's record
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C
- **THEN** the record holds Dana, path A, A, C, uptime 95, exposure 0, evidence 95, speed 70, score 90, rank S, mode offline and story ID `cicd-token-leak`

#### Scenario: Last choice sent twice at the same moment
- **WHEN** the last choice of the same run arrives twice at the same moment
- **THEN** one is accepted, the other is rejected, and there is exactly one record

#### Scenario: Story ID does not fit the mode
- **WHEN** an offline run without a story ID, or a live run with one, is written to the database
- **THEN** the database rejects it

### Requirement: Private runs
The system SHALL give a user access only to their own runs, in "My runs", when opening a saved run and when playing a run in progress. To any other user, a run SHALL look the same as a run that does not exist.

#### Scenario: Check 6 - my runs
- **WHEN** two users have each finished runs and one of them opens "My runs"
- **THEN** the list shows all of that user's finished runs
- **AND** it shows none of the other user's runs

#### Scenario: Another user's run in progress
- **WHEN** a user tries to read or make a choice in a run that belongs to another user
- **THEN** the request is rejected and the run is unchanged
- **AND** the answer is the same as for a run that does not exist

#### Scenario: Omer after Dana
- **WHEN** Dana has finished a run, Omer has finished none, and Omer opens "My runs"
- **THEN** Omer gets an empty list

#### Scenario: Another user's saved run
- **WHEN** Omer reads Dana's finished run by its ID or sends a choice to it, before or after a server restart
- **THEN** the answer is the same 404 as for a run that does not exist
- **AND** Dana's record is unchanged

### Requirement: Leaderboard
The system SHALL provide a leaderboard with one row for each player who has a finished run: that player's best run, live or offline. The best run is the one with the highest score; if a player has several with that score, the one that finished first SHALL count. Rows SHALL be sorted by score, highest first, then by earlier finish time, and then in a fixed order. The leaderboard SHALL show the first 20 rows, and only to logged-in users.

#### Scenario: Check 7 - leaderboard order
- **WHEN** finished runs with scores 60, 90 and 75 are on the leaderboard
- **THEN** they are listed in the order 90, 75, 60

#### Scenario: Equal scores
- **WHEN** two players have the same best score
- **THEN** the player whose run finished earlier is listed first

#### Scenario: Several runs by one user in both modes
- **WHEN** Dana has finished an offline run with score 90 and a live run with score 75, and Omer one run with score 83
- **THEN** the list is Dana with 90 and mode offline, and then Omer with 83
- **AND** Dana's run with score 75 is not listed

#### Scenario: Equal best scores of one player
- **WHEN** Dana finishes a run with score 90 at 12:00, Omer one with 90 at 12:05, and Dana another one with 90 at 12:10
- **THEN** Dana is listed once, before Omer

#### Scenario: More than 20 runs
- **WHEN** 21 players have each finished a run
- **THEN** only the first 20 in leaderboard order are listed

#### Scenario: One player with many good runs
- **WHEN** Dana has finished 25 runs with score 90, and Omer one with score 58
- **THEN** both are listed, Dana first

#### Scenario: No finished runs
- **WHEN** nobody has finished a run and Dana asks for the leaderboard
- **THEN** the answer is an empty list, not an error

#### Scenario: Leaderboard without login
- **WHEN** a visitor who is not logged in opens the leaderboard
- **THEN** the request is rejected as not logged in

### Requirement: Saved before the result is shown
The system SHALL save a finished run before it answers the third choice, and SHALL show a run as finished only when its record exists. If the save fails, the system SHALL answer that the service is unavailable, and the run SHALL stay at Turn 3 with its path and meters unchanged, so the player can choose again.

#### Scenario: Save fails
- **WHEN** Dana is in Turn 3 of `cicd-token-leak` with path A, A and chooses C, and the record cannot be written
- **THEN** the server answers 503, no record exists and the run is still at Turn 3 with path A, A
- **AND** Dana sees "Can't reach the server. Your choice may not have been counted." with "Try again"

#### Scenario: Choosing again after a failed save
- **WHEN** Dana presses "Try again" after that failure, once the database can be written, and chooses C again
- **THEN** Turn 3 is shown first, and then the debrief with score 90 and rank S
- **AND** My runs shows the run once

#### Scenario: Reading during a slow save
- **WHEN** Dana's run is read while its record is still being written
- **THEN** the answer comes at once and shows Turn 3, not a finished run

### Requirement: The saved record decides
Once a run has a record, the system SHALL never change it or add another one for that run. If the server had not noticed that the save worked, the same choice sent again SHALL return the saved result, and another choice SHALL be rejected because the run is finished. Reading the run SHALL show the saved result. This SHALL also hold when two saves of one run reach the database at the same moment, on Postgres and on SQLite.

#### Scenario: Reply is lost
- **WHEN** Dana's third choice C is saved, but the reply never reaches the browser, and Dana presses "Try again"
- **THEN** the debrief of path A, A, C is shown with score 90, and there is one record

#### Scenario: Same option after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and C is sent again
- **THEN** the answer is the finished run with path A, A, C and score 90
- **AND** there is one record, with its first finish time

#### Scenario: Different option after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and Dana chooses B
- **THEN** the choice is rejected with 409, and the record is unchanged
- **AND** Dana sees the debrief of path A, A, C with "That choice was already counted."

#### Scenario: Reading after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and Dana reads the run
- **THEN** the answer is the finished run with path A, A, C

#### Scenario: Two saves at the same moment
- **WHEN** path A, A, C and path A, A, B of the same run are written to the database at the same moment
- **THEN** there is one record, with one of the two paths
- **AND** both saves report the path of that record

### Requirement: Slow save affects only its own run
While the system saves one run, other runs SHALL stay playable: starting, reading and choosing in another run SHALL NOT wait for that save.

#### Scenario: Omer plays during Dana's slow save
- **WHEN** the save of Dana's third choice has not finished yet, and Omer chooses A in Turn 1 of another run
- **THEN** Omer gets Turn 2 before Dana's save has finished

#### Scenario: Second choice for the run that is being saved
- **WHEN** Dana's third choice is being saved, and another third choice for the same run arrives
- **THEN** the second one waits for the save and is then rejected with 409
- **AND** there is one record, with the first choice

### Requirement: My runs list
The system SHALL give a logged-in user the list of all their finished runs, without a limit, newest first. Runs with the same finish time SHALL always come in the same order. Each entry SHALL hold the run ID, finish time in UTC, story ID and title, mode, score, rank and path. A story that no longer exists SHALL have no title. A live run SHALL have no story ID and no title.

#### Scenario: Order and content
- **WHEN** Dana finishes `cicd-token-leak` with path A, B, B and later with path A, A, C, and opens "My runs"
- **THEN** the list shows path A, A, C with score 90 and rank S first, and then path A, B, B with score 58 and rank C
- **AND** both show the title "CI/CD token leak", mode offline and their finish time

#### Scenario: Run in progress
- **WHEN** Dana has a run in Turn 2 and opens "My runs"
- **THEN** that run is not in the list

#### Scenario: My runs without login
- **WHEN** a visitor who is not logged in asks for the list
- **THEN** the request is rejected as not logged in

### Requirement: My runs page
The browser SHALL show each finished run with its rank, score, story title, mode, path and finish time in the player's own time zone, and an "Open" button. It SHALL show the story ID if the title is missing, and "Live incident" for a live run. "Back to the game" SHALL return to the game.

#### Scenario: Time zone
- **WHEN** Dana's run finished on 2026-12-29 at 12:05 UTC, and Dana's computer is set to the time zone of Israel
- **THEN** the page shows "29 Dec 2026, 14:05"

#### Scenario: Empty list
- **WHEN** Omer has no finished run and opens "My runs"
- **THEN** the page says "You have no finished runs yet. Finish a run and it appears here."

#### Scenario: List cannot be loaded
- **WHEN** the request for the list fails
- **THEN** "Can't reach the server." is shown with "Try again", which loads the list again

#### Scenario: Phone
- **WHEN** the page is open on a screen 360 pixels wide
- **THEN** every part of each run is visible and the page does not scroll sideways

#### Scenario: Screen reader
- **WHEN** a screen reader reaches the button of Dana's run
- **THEN** it reads "Open CI/CD token leak, 29 Dec 2026, 14:05"

### Requirement: Opening a saved run
A user SHALL be able to open each of their saved runs, also after a server restart. The score, rank, final meters and path SHALL come from the record. The lessons SHALL be built from the story and the path. The page SHALL show no change since the start, and its only button besides the menu SHALL be "Back to My runs".

#### Scenario: Dana opens a run after a restart
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C, the server restarts, and Dana opens the run from "My runs"
- **THEN** the page shows "CI/CD token leak", score 90, rank S, uptime 95, low exposure 100, evidence 95 and speed 70, path A, A, C and its three lessons
- **AND** it shows no + or −, no "Play again" and no "Choose a story"

#### Scenario: Run that is not available
- **WHEN** Omer opens the address of Dana's saved run, or of a run that does not exist or is not finished
- **THEN** the page says "This run is not available." and offers "Back to My runs"

### Requirement: Saved run without lessons
If the story of a saved offline run no longer exists, or the saved path no longer leads to the saved meters in it, the system SHALL send no lessons and the UI SHALL say why. The debrief of a saved live run SHALL NOT be available. The score, rank, meters and path SHALL still be shown.

#### Scenario: Story was changed
- **WHEN** the effects of an option on Dana's path A, A, C are changed after the run, so that the path gives other meters, and Dana opens the run
- **THEN** the score is still 90 with rank S and the saved meters
- **AND** in place of the lessons it says "The lessons are not shown because this story was changed or removed after the run."

#### Scenario: Story was removed
- **WHEN** `cicd-token-leak` no longer exists and Dana opens "My runs" and then the run
- **THEN** both pages show `cicd-token-leak` in place of the title
- **AND** the opened run shows score 90 and the same text in place of the lessons

#### Scenario: Only words were changed
- **WHEN** a lesson on Dana's path gets new words but every effect stays the same
- **THEN** the opened run shows the lessons with the new words

#### Scenario: Live run
- **WHEN** a user opens a saved live run
- **THEN** the page shows "Live incident", the saved result, and "The debrief of a live run is not saved."

### Requirement: Leaderboard rows
Each row SHALL hold the username, score, rank, mode, story ID and title, the player's picture, frame and displayed medal, and whether it is the user who asks. A row SHALL NOT hold the path, run ID, user ID or lessons. Neither the leaderboard nor the profile SHALL load the content of uploaded pictures.

#### Scenario: Nothing that gives away a path
- **WHEN** Omer asks for the leaderboard and Dana's run with path A, A, C is on it
- **THEN** the answer holds no path, run ID, user ID or lesson

#### Scenario: Own row
- **WHEN** Dana asks for the leaderboard, and Dana and Omer are on it
- **THEN** only Dana's row is marked as the user who asks

#### Scenario: Live run and removed story
- **WHEN** a live run and a run of a story that no longer exists are on the leaderboard
- **THEN** the live run has no story ID and no title, and the other one has its story ID and no title

#### Scenario: Picture and medal
- **WHEN** Dana uses Robot and displays Good call, Omer uses neither, and Noa asks for the leaderboard
- **THEN** Dana's row holds the picture Robot and the medal Good call, and Omer's row holds no picture and no medal

#### Scenario: Uploaded picture
- **WHEN** Dana's picture is an upload and Omer asks for the leaderboard
- **THEN** Dana's row holds the random address of the picture, and not the picture itself

#### Scenario: Frame
- **WHEN** Dana uses Gold frame, Omer uses none, and Noa asks for the leaderboard
- **THEN** Dana's row holds Gold frame, and Omer's row holds no frame
- **AND** no row holds a balance, a purchase or a list of items

#### Scenario: Number of queries
- **WHEN** the leaderboard holds 2 players and later 20, most of them with a picture, a frame and a medal
- **THEN** the server sends the same number of queries to the database both times

### Requirement: Leaderboard page
The browser SHALL show the leaderboard with the first three places large and the others as rows. Each player SHALL have a place from 1 to 20, a rank, score, username, mode and story title, with the picture or the first letter of the username, its frame, and the displayed medal if there is one. As in "My runs", the page SHALL show the story ID if the title is missing, and "Live incident" for a live run. The player's own row SHALL have the word "You". Screen readers SHALL read the places in order.

#### Scenario: Six players
- **WHEN** six players are on the leaderboard and Dana, in place 3, opens the page
- **THEN** places 1, 2 and 3 are large, with place 1 in the middle, and places 4, 5 and 6 are rows below them
- **AND** Dana's place has the word "You", and no other place has it

#### Scenario: One, two or three players
- **WHEN** one, two or three players are on the leaderboard
- **THEN** place 1 is in the middle, place 2 on its left and place 3 on its right, and no empty box or row is shown

#### Scenario: Screen reader
- **WHEN** a screen reader reads the page
- **THEN** it reads place 1 first, then 2, then 3 and then the rows

#### Scenario: Empty leaderboard
- **WHEN** nobody has finished a run and Dana opens the page
- **THEN** it says "No finished runs yet. Finish one and take first place."

#### Scenario: Leaderboard cannot be loaded
- **WHEN** the request for the leaderboard fails
- **THEN** "Can't reach the server." is shown with "Try again", which loads the leaderboard again

#### Scenario: Phone
- **WHEN** the page is open on a screen 360 pixels wide, and a player with a 20-character username is in the first three places
- **THEN** every part of each place is visible and the page does not scroll sideways

#### Scenario: Pictures and medals
- **WHEN** Dana in place 1 and Omer in place 5 each have a picture and a displayed medal, and Noa in place 2 has neither
- **THEN** the pictures and medals of Dana and Omer are shown beside their names, and Noa has the letter "N" and no medal
- **AND** a screen reader reads each picture and medal by its name

#### Scenario: Pictures and medals on a phone
- **WHEN** a player with a 20-character username, a picture and a medal is in place 2 and another one in place 5, on a screen 360 pixels wide
- **THEN** every part of both places is visible and the page does not scroll sideways

#### Scenario: Frames
- **WHEN** Dana in place 1 uses Gold frame and Omer in place 5 uses Neon frame around the letter "O"
- **THEN** both frames are shown in full, on a computer and on a screen 360 pixels wide
- **AND** a screen reader reads each frame by its name
