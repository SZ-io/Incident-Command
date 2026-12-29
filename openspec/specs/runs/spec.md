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
The system SHALL provide a leaderboard of every finished run, live and offline together, sorted by score, highest first. Runs with equal scores SHALL be ordered by earlier finish time. The leaderboard SHALL show the top 20 runs, each with its username, score and mode, and only to logged-in users.

#### Scenario: Check 7 - leaderboard order
- **WHEN** finished runs with scores 60, 90 and 75 are on the leaderboard
- **THEN** they are listed in the order 90, 75, 60

#### Scenario: Equal scores
- **WHEN** two runs have the same score
- **THEN** the run that finished earlier is listed first

#### Scenario: Several runs by one user in both modes
- **WHEN** one user has finished a live run and an offline run, and both scores are in the top 20
- **THEN** both runs are listed, each with its mode

#### Scenario: More than 20 runs
- **WHEN** 21 runs have been finished
- **THEN** only the first 20 in leaderboard order are listed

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
Once a run has a record, the system SHALL never change it or add another one for that run. If the server had not noticed that the save worked, the same choice sent again SHALL return the saved result, and another choice SHALL be rejected because the run is finished. Reading the run SHALL show the saved result.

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
A user SHALL be able to open each of their saved runs, also after a server restart. The score, rank, final meters and path SHALL come from the record. The lessons SHALL be built from the story and the path. The page SHALL show no change since the start, and its only button besides the account row SHALL be "Back to My runs".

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
