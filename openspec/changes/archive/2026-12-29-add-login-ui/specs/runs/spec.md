# Spec Delta

## MODIFIED Requirements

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
