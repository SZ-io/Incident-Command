# Spec Delta

## ADDED Requirements

### Requirement: Page addresses
The game, "My runs" and each opened saved run SHALL have their own address in the browser. A refresh SHALL show the page of the address, and the browser's Back and Forward buttons SHALL move between these pages. An address that is none of them SHALL show the game. If the address changes while a request is on its way, the new page SHALL be shown once that request has ended.

#### Scenario: Back button
- **WHEN** Dana goes from the debrief to "My runs", opens a run and presses the browser's Back button twice
- **THEN** "My runs" is shown first, and then the debrief

#### Scenario: Refresh on My runs
- **WHEN** Dana refreshes the page on "My runs" or on an opened run
- **THEN** the same page is shown again

#### Scenario: Back button during a choice
- **WHEN** Dana came to Turn 2 from "My runs", chooses A and presses the browser's Back button before the reply arrives
- **THEN** the choice counts once, and "My runs" is shown after the reply

### Requirement: Leaving a run in progress
Opening "My runs" or a saved run SHALL NOT change or end the run in progress, and SHALL NOT need a confirm step. Returning to the game SHALL show the run at the same turn, with the last meter movement and the "You chose" line.

#### Scenario: Turn 2, My runs and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens "My runs", opens an old run and then returns to the game
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Server restarted in the meantime
- **WHEN** Dana is in Turn 2, opens "My runs", the server restarts and Dana presses "Back to the game"
- **THEN** the "This run is no longer available" screen is shown

## MODIFIED Requirements

### Requirement: Offline mode
The game SHALL be fully playable without an API key, and the player SHALL be able to choose offline mode even when a key is set. In offline mode the player SHALL pick one of the 2-3 stored stories, and the run SHALL make no AI calls and be marked OFFLINE on screen.

#### Scenario: Check 10 - offline run without a key
- **WHEN** no API key is set and a logged-in user picks a stored story and plays all three turns
- **THEN** the run finishes with a score, rank and debrief, without any AI call
- **AND** it is saved with mode offline and the ID of that story

#### Scenario: Offline by choice
- **WHEN** an API key is set and a logged-in user chooses offline mode
- **THEN** the run uses a stored story, makes no AI call and is saved with mode offline

### Requirement: Losing a run in progress
A run in progress SHALL NOT be kept across a server restart. The system SHALL keep at least the 1,000 most recently started runs while it is running. A run in progress that is no longer kept SHALL be treated as an unknown run. A finished run SHALL stay readable from its record.

#### Scenario: Server restarts during a run
- **WHEN** the server restarts after Turn 1 and the player sends the choice for Turn 2
- **THEN** the choice is rejected as not found
- **AND** the player can start a new run

#### Scenario: Older run is dropped
- **WHEN** 1,000 newer runs have been started since a run began
- **THEN** that run may be treated as unknown, and the 1,000 newer runs can still be played

#### Scenario: Server restarts after the end
- **WHEN** Dana finishes a run with path A, A, C, the server restarts and Dana reads the run
- **THEN** the answer is the finished run with score 90, rank S, path A, A, C and its three lessons

#### Scenario: Choice for a finished run after a restart
- **WHEN** a choice for that finished run arrives after the restart
- **THEN** it is rejected because the run is finished, not as not found
- **AND** the record is unchanged

### Requirement: Page refresh
After a page refresh in the same browser tab, the UI SHALL show a player who is still logged in the same page as before. In the game, this is the same run: a turn with the last meter movement and the "You chose" line, or the debrief with the total changes since the start.

#### Scenario: Refresh in Turn 2
- **WHEN** a player chooses A in Turn 1 of `cicd-token-leak` and refreshes the page
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and "You chose A: Isolate runner 07 but keep it switched on for evidence"

#### Scenario: Refresh while a choice is being sent
- **WHEN** a player refreshes after choosing A in Turn 1 but before the reply arrives, and the server counted the choice
- **THEN** Turn 2 is shown with the movement and the line for choice A

#### Scenario: Refresh after the end
- **WHEN** a player finishes `cicd-token-leak` with path A, A, C and refreshes the page
- **THEN** the debrief shows the same score 90, rank S, results, lessons and path
- **AND** it still shows low exposure +10, evidence +45 and speed +20

#### Scenario: Refresh after the login has ended
- **WHEN** Dana is in Turn 2, Dana's token expires and Dana refreshes the page
- **THEN** the login screen is shown with "Your login has ended. Log in again to continue."
- **AND** after Dana logs in, Turn 2 is shown with the last meter movement and the "You chose" line

#### Scenario: Refresh of the debrief after a restart
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C, the server restarts and Dana refreshes the page
- **THEN** the debrief shows the same score 90, rank S, results, lessons and path
- **AND** it still shows low exposure +10, evidence +45 and speed +20

### Requirement: Debrief screen
When a run is finished, the UI SHALL show the rank, the score out of 100, the four final results, one "Lessons from your choices" list in turn order, the path, "Play again" and "Choose a story". Exposure SHALL be shown as "Low exposure", 100 minus the raw value. Each result SHALL show its total change since the start of the run with a plus or minus sign, and nothing when the change is 0. If the starting meters are not known, no change SHALL be shown. Without lessons, the UI SHALL say why.

#### Scenario: Path A, A, C
- **WHEN** a player finishes `cicd-token-leak` with path A, A, C, with final meters uptime 95, exposure 0, evidence 95 and speed 70
- **THEN** the debrief shows score 90 / 100 and rank S
- **AND** it shows uptime 95 with no change, low exposure 100 with +10, evidence 95 with +45 and speed 70 with +20, all changes in green
- **AND** it shows the path T1: A, T2: A, T3: C

#### Scenario: Path A, B, B
- **WHEN** a player finishes `cicd-token-leak` with path A, B, B, with final meters uptime 100, exposure 60, evidence 65 and speed 25
- **THEN** the debrief shows score 58 / 100 and rank C
- **AND** it shows uptime 100 with +5 in green, low exposure 40 with −50 in red, evidence 65 with +15 in green and speed 25 with −25 in red

#### Scenario: Lessons
- **WHEN** a player finishes `cicd-token-leak` with path A, A, C
- **THEN** the list has three entries, for Turn 1, Turn 2 and Turn 3, each with the turn title, the chosen option and its lesson
- **AND** the first entry shows "T1: A", "Build credentials used from outside", "Isolate runner 07 but keep it switched on for evidence" and "Isolating runner 07 kept the proof of how the theft happened. But isolating a server does not cancel credentials that were already stolen, so the intruder kept access."

#### Scenario: Starting meters are not known
- **WHEN** a finished run is shown in a tab that does not know its starting meters
- **THEN** the score, rank, results, lessons and path are shown without any change
- **AND** the text that explains the + and − is left out

#### Scenario: Buttons
- **WHEN** a player presses "Play again" in the debrief
- **THEN** a new run of the same story starts
- **AND** "Choose a story" shows the story list instead

#### Scenario: Screen reader
- **WHEN** the debrief of path A, A, C appears
- **THEN** the focus moves to the score heading, and the status line says "Incident closed. Score 90, rank S."

#### Scenario: Lesson contains HTML
- **WHEN** a turn title, an option or a lesson in the debrief contains `<script>alert(1)</script>`
- **THEN** the characters are shown as text and no script runs

#### Scenario: Story changed before a refresh
- **WHEN** Dana finishes a run, the server restarts with other effects on Dana's path, and Dana refreshes the debrief
- **THEN** the saved score, rank, results and path are shown
- **AND** in place of the lessons it says "The lessons are not shown because this story was changed or removed after the run."

### Requirement: Owner of the saved run
The run that a browser tab keeps for a refresh SHALL belong to the user who played it. After a login, the UI SHALL show that run only to the same user. If another user logs in, or the saved run has no owner, the UI SHALL delete it before showing anything, and the game SHALL open at the story list.

#### Scenario: Same user returns
- **WHEN** Dana's token expires in Turn 2 of `cicd-token-leak`, after choice A, and Dana logs in again on the same tab
- **THEN** Turn 2 is shown with uptime 90 (−5), exposure 20 (+10), evidence 70 (+20) and speed 60 (+10), and the "You chose A" line

#### Scenario: Different user logs in
- **WHEN** Dana's token expires in Turn 2 and Omer logs in on the same tab
- **THEN** Omer sees the story list and nothing of Dana's run
- **AND** the tab no longer holds Dana's run

#### Scenario: Server lost the run in the meantime
- **WHEN** Dana's token expires in Turn 2, the server restarts and Dana logs in again
- **THEN** the "This run is no longer available" screen is shown

#### Scenario: Saved run without an owner
- **WHEN** the tab holds a run that was saved before accounts existed, and Dana logs in
- **THEN** that run is deleted and the story list is shown

#### Scenario: Different user logs in on My runs
- **WHEN** Dana's token expires on "My runs" while Dana has a run in Turn 2, and Omer logs in on the same tab
- **THEN** Omer sees Omer's own "My runs"
- **AND** "Back to the game" shows the story list, and the tab no longer holds Dana's run
