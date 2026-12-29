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
The system SHALL save exactly one record when a run finishes, holding the user, path, final meters, score, rank, mode (live or offline) and time. The time SHALL be the finish date and time in UTC. The debrief text SHALL NOT be saved.

#### Scenario: Check 5 - one complete record
- **WHEN** a logged-in user makes the third and last choice of a run
- **THEN** exactly one record is saved for that run
- **AND** it holds the user, path, meters, score, rank, mode and time
- **AND** the time is when the run finished, in UTC

#### Scenario: Last choice sent twice
- **WHEN** the last choice of the same run is submitted twice
- **THEN** there is still exactly one record for that run
- **AND** its path, meters and score are those of the first submission

### Requirement: Private runs
The system SHALL give a user access only to their own runs, both in "My runs" and when playing a run in progress. To any other user, a run SHALL look the same as a run that does not exist.

#### Scenario: Check 6 - my runs
- **WHEN** two users have each finished runs and one of them opens "My runs"
- **THEN** the list shows all of that user's finished runs
- **AND** it shows none of the other user's runs

#### Scenario: Another user's run in progress
- **WHEN** a user tries to read or make a choice in a run that belongs to another user
- **THEN** the request is rejected and the run is unchanged
- **AND** the answer is the same as for a run that does not exist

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
