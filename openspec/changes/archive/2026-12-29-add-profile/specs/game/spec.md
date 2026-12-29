# Spec Delta

## MODIFIED Requirements

### Requirement: Page addresses
The game, "My runs", each opened saved run, the leaderboard and the profile SHALL have their own address in the browser. A refresh SHALL show the page of the address, and the browser's Back and Forward buttons SHALL move between these pages. An address that is none of them SHALL show the game. If the address changes while a request is on its way, the new page SHALL be shown once that request has ended.

#### Scenario: Back button
- **WHEN** Dana goes from the debrief to "My runs", opens a run and presses the browser's Back button twice
- **THEN** "My runs" is shown first, and then the debrief

#### Scenario: Refresh on My runs
- **WHEN** Dana refreshes the page on "My runs" or on an opened run
- **THEN** the same page is shown again

#### Scenario: Leaderboard address
- **WHEN** Dana goes from "My runs" to the leaderboard, refreshes the page and presses the browser's Back button
- **THEN** the leaderboard is shown after the refresh, and "My runs" after Back

#### Scenario: Back button during a choice
- **WHEN** Dana came to Turn 2 from "My runs", chooses A and presses the browser's Back button before the reply arrives
- **THEN** the choice counts once, and "My runs" is shown after the reply

#### Scenario: Profile address
- **WHEN** Dana goes from the leaderboard to the profile, chooses a picture, refreshes the page and presses the browser's Back button
- **THEN** the profile with the new picture is shown after the refresh, and the leaderboard after Back

### Requirement: Leaving a run in progress
Opening "My runs", a saved run, the leaderboard or the profile SHALL NOT change or end the run in progress, and SHALL NOT need a confirm step. Returning to the game SHALL show the run at the same turn, with the last meter movement and the "You chose" line.

#### Scenario: Turn 2, My runs and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens "My runs", opens an old run and then returns to the game
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, leaderboard and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the leaderboard and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, leaderboard and Back to the game
- **WHEN** Dana is in Turn 2, opens the leaderboard, then "My runs", and presses "Back to the game"
- **THEN** the same Turn 2 is shown

#### Scenario: Server restarted in the meantime
- **WHEN** Dana is in Turn 2, opens "My runs", the server restarts and Dana presses "Back to the game"
- **THEN** the "This run is no longer available" screen is shown

#### Scenario: Turn 2, profile and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the profile, chooses a picture and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line
