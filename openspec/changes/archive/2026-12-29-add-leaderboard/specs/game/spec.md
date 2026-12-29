# Spec Delta

## MODIFIED Requirements

### Requirement: Page addresses
The game, "My runs", each opened saved run and the leaderboard SHALL have their own address in the browser. A refresh SHALL show the page of the address, and the browser's Back and Forward buttons SHALL move between these pages. An address that is none of them SHALL show the game. If the address changes while a request is on its way, the new page SHALL be shown once that request has ended.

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

### Requirement: Leaving a run in progress
Opening "My runs", a saved run or the leaderboard SHALL NOT change or end the run in progress, and SHALL NOT need a confirm step. Returning to the game SHALL show the run at the same turn, with the last meter movement and the "You chose" line.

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

## ADDED Requirements

### Requirement: Leaving a finished run
If the run on screen, or the last one played in the tab, is finished, "Play" and "Back to the game" SHALL show the story list, and the tab SHALL no longer hold that run. Its result SHALL stay in "My runs". A refresh and the browser's Back button SHALL still show the debrief, as long as neither button was pressed.

#### Scenario: Play on the debrief
- **WHEN** Dana is on the debrief of path A, A, C and presses "Play"
- **THEN** the story list is shown, and after a refresh too
- **AND** "My runs" lists the run with score 90

#### Scenario: Back to the game after a finished run
- **WHEN** Dana goes from the debrief to "My runs" and presses "Back to the game"
- **THEN** the story list is shown, not the debrief

#### Scenario: Refresh on the debrief
- **WHEN** Dana finishes a run, opens the leaderboard, presses the browser's Back button and refreshes the page
- **THEN** the debrief is shown both times

#### Scenario: Result not seen yet
- **WHEN** the server counts Dana's third choice, the reply is lost, and Dana opens the leaderboard and presses "Play"
- **THEN** the debrief of the run is shown
- **AND** pressing "Play" again shows the story list
