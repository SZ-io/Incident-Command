# Spec Delta

## MODIFIED Requirements

### Requirement: Login required to play
The system SHALL allow only logged-in users to start, read or continue a run, in both live and offline mode. The list of stories SHALL be public.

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
