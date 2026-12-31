# Spec Delta

## MODIFIED Requirements

### Requirement: Loading screen
Before Turn 1 of every new run, the UI SHALL show a loading screen with "Loading incident" for about two seconds, and for longer until Turn 1 is there. It SHALL NOT show 100% before that. If the start fails, the UI SHALL show the error at once. Opening a run that already exists SHALL NOT show the loading screen.

#### Scenario: Fast reply
- **WHEN** a player presses "Start incident" and the server replies within a few milliseconds
- **THEN** the loading screen is shown for about two seconds, and then Turn 1 with the starting meters

#### Scenario: Every new run
- **WHEN** a player presses "Play again" in the debrief, or "Start a new run" on the lost run screen
- **THEN** the loading screen is shown before Turn 1

#### Scenario: Slow reply
- **WHEN** the server replies after five seconds
- **THEN** the loading screen stays at 75%, with its last step running, until the reply arrives
- **AND** it then shows 100% for a moment, and Turn 1 follows

#### Scenario: Server cannot be reached
- **WHEN** the start request fails after 100 ms
- **THEN** "Can't reach the server." and "Try again" are shown at once, without waiting for the two seconds

#### Scenario: Story no longer exists
- **WHEN** the server answers the start request with not found
- **THEN** the story list is loaded again and shown

#### Scenario: Refresh during loading
- **WHEN** a player refreshes the page while the loading screen of an offline run is shown
- **THEN** the screen from before the start is shown again: the story list, the debrief or the lost run screen
- **AND** the player can start a new run from there

#### Scenario: Refresh in Turn 1
- **WHEN** a player refreshes the page in Turn 1
- **THEN** Turn 1 is shown again without the loading screen

#### Scenario: Reduced motion
- **WHEN** the browser asks for reduced motion
- **THEN** the loading bar changes without animation, and the steps and the time stay the same

#### Scenario: Login has ended
- **WHEN** the server answers the start request with not logged in
- **THEN** the login screen is shown at once, without waiting for the two seconds
- **AND** after the same user logs in, the screen from before the start is shown and no new run has started

#### Scenario: Live run
- **WHEN** Dana starts a live run and the AI needs 12 seconds for Turn 1
- **THEN** the loading screen shows LIVE AI and stays at 75% until Turn 1 is ready, and Turn 1 follows

#### Scenario: Refresh while Turn 1 of a live run is written
- **WHEN** Dana refreshes the page on the loading screen of a live run that the server has started
- **THEN** the loading screen of the same run is shown again, and no second run is started

### Requirement: Lost run screen
When the server no longer has the run, the UI SHALL show "This run is no longer available" and offer to start a new run of the same story, or a new live run after a live run, or to choose a story.

#### Scenario: Server restarted
- **WHEN** the server restarts after Turn 1 and the player makes a choice or refreshes the page
- **THEN** the "This run is no longer available" screen is shown
- **AND** "Start a new run" opens Turn 1 of the same story with the starting meters

#### Scenario: Server restarted during a live run
- **WHEN** the server restarts while Turn 2 of a live run is being written
- **THEN** the "This run is no longer available" screen is shown at the next question of the page
- **AND** "Start a new run" starts a new live run
