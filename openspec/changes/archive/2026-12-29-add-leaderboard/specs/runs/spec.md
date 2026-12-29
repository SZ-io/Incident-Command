# Spec Delta

## MODIFIED Requirements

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

### Requirement: Opening a saved run
A user SHALL be able to open each of their saved runs, also after a server restart. The score, rank, final meters and path SHALL come from the record. The lessons SHALL be built from the story and the path. The page SHALL show no change since the start, and its only button besides the menu SHALL be "Back to My runs".

#### Scenario: Dana opens a run after a restart
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C, the server restarts, and Dana opens the run from "My runs"
- **THEN** the page shows "CI/CD token leak", score 90, rank S, uptime 95, low exposure 100, evidence 95 and speed 70, path A, A, C and its three lessons
- **AND** it shows no + or −, no "Play again" and no "Choose a story"

#### Scenario: Run that is not available
- **WHEN** Omer opens the address of Dana's saved run, or of a run that does not exist or is not finished
- **THEN** the page says "This run is not available." and offers "Back to My runs"

## ADDED Requirements

### Requirement: Leaderboard rows
Each row SHALL hold the username, score, rank, mode, story ID and title, and whether it is the user who asks. A row SHALL NOT hold the path, run ID, user ID or lessons.

#### Scenario: Nothing that gives away a path
- **WHEN** Omer asks for the leaderboard and Dana's run with path A, A, C is on it
- **THEN** the answer holds no path, run ID, user ID or lesson

#### Scenario: Own row
- **WHEN** Dana asks for the leaderboard, and Dana and Omer are on it
- **THEN** only Dana's row is marked as the user who asks

#### Scenario: Live run and removed story
- **WHEN** a live run and a run of a story that no longer exists are on the leaderboard
- **THEN** the live run has no story ID and no title, and the other one has its story ID and no title

### Requirement: Leaderboard page
The browser SHALL show the leaderboard with the first three places large and the others as rows. Each player SHALL have a place from 1 to 20, a rank, score, username, mode and story title. As in "My runs", the page SHALL show the story ID if the title is missing, and "Live incident" for a live run. The player's own row SHALL have the word "You". Screen readers SHALL read the places in order.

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
