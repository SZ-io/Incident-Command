# game Specification

## Purpose
Define how a run is played and scored by code: three turns, four meters, score, rank and offline mode.

## Requirements

### Requirement: Three-turn run
A run SHALL have exactly three turns. Each turn SHALL show a title, situation, log lines, a MITRE technique, the current meters and three options (A, B, C) with their hints, and SHALL accept exactly one choice.

#### Scenario: Playing to the end
- **WHEN** a player makes one valid choice in each of three turns
- **THEN** the run finishes and shows the final score, rank, meters, path and debrief

#### Scenario: Invalid choice
- **WHEN** a player submits a choice other than A, B or C, or a choice for a turn that is not the current one
- **THEN** the choice is rejected
- **AND** the turn, path and meters are unchanged

#### Scenario: Same choice sent twice
- **WHEN** a player's choice of A for Turn 1 is sent twice, one after the other or at the same moment
- **THEN** one is accepted and the other is rejected
- **AND** the run is at Turn 2 with path A, and the meters changed only once

#### Scenario: Choice after the end
- **WHEN** a player submits a choice for a finished run
- **THEN** the choice is rejected
- **AND** the path, meters, score, rank and debrief are unchanged

### Requirement: Meters
Every run SHALL start with uptime 95, exposure 10, evidence 50 and speed 50. Code SHALL add the chosen option's changes to the meters after each choice and keep every meter within 0-100.

#### Scenario: Applying a choice
- **WHEN** a player at the starting meters picks an option with uptime -10, exposure -5, evidence 0 and speed +10
- **THEN** the meters become uptime 85, exposure 5, evidence 50 and speed 60

#### Scenario: Meter at its limit
- **WHEN** uptime is 95 and the chosen option changes it by +20
- **THEN** uptime becomes 100

### Requirement: Score
Code SHALL compute the final score as the equal-weight average of uptime, 100 minus exposure, evidence and speed, rounded to a whole number with halves rounded up. The AI SHALL NOT set or change the score.

#### Scenario: Score calculation
- **WHEN** a run ends with uptime 80, exposure 20, evidence 70 and speed 70
- **THEN** the score is 75

#### Scenario: Rounding
- **WHEN** the averages of three runs are 73.25, 74.5 and 76.5
- **THEN** their scores are 73, 75 and 77

#### Scenario: Check 8 - same path, same score
- **WHEN** the same turns are played twice with the same choices
- **THEN** both runs end with the same meters, score and rank

### Requirement: Rank
Code SHALL set the rank from the rounded score: S for 90 and above, A for 75 and above, B for 60 and above, and C below 60.

#### Scenario: Rank boundaries
- **WHEN** runs end with scores 90, 75, 60 and 59
- **THEN** their ranks are S, A, B and C

#### Scenario: Rank after rounding
- **WHEN** the average of a run is 89.5
- **THEN** the score is 90 and the rank is S

### Requirement: Offline mode
The game SHALL be fully playable without an API key, and the player SHALL be able to choose offline mode even when a key is set. In offline mode the player SHALL pick one of the 2-3 stored stories, and the run SHALL make no AI calls and be marked OFFLINE on screen.

#### Scenario: Check 10 - offline run without a key
- **WHEN** no API key is set and a logged-in user picks a stored story and plays all three turns
- **THEN** the run finishes with a score, rank and debrief, without any AI call
- **AND** it is saved with mode offline

#### Scenario: Offline by choice
- **WHEN** an API key is set and a logged-in user chooses offline mode
- **THEN** the run uses a stored story, makes no AI call and is saved with mode offline

### Requirement: Offline debrief
In offline mode, code SHALL build the debrief from the lesson notes of the three options the player picked. The debrief SHALL be one list in turn order, where each entry holds the turn number and title, the chosen option and its text, and its lesson note.

#### Scenario: Debrief follows the path
- **WHEN** an offline run ends with path A, C, B
- **THEN** the debrief is built from the lesson notes of those three chosen options and no others
- **AND** it lists them in the order Turn 1, Turn 2, Turn 3

### Requirement: Unknown run or story
The system SHALL reject a request for a run or story that does not exist as not found.

#### Scenario: Unknown story
- **WHEN** a player starts an offline run with a story ID that does not exist
- **THEN** the request is rejected as not found
- **AND** no run is created

#### Scenario: Unknown run
- **WHEN** a player reads a run that does not exist, or makes a choice in it
- **THEN** the request is rejected as not found

### Requirement: Losing a run in progress
A run in progress SHALL NOT be kept across a server restart. The system SHALL keep at least the 1,000 most recently started runs while it is running. A run that is no longer kept SHALL be treated as an unknown run.

#### Scenario: Server restarts during a run
- **WHEN** the server restarts after Turn 1 and the player sends the choice for Turn 2
- **THEN** the choice is rejected as not found
- **AND** the player can start a new run

#### Scenario: Older run is dropped
- **WHEN** 1,000 newer runs have been started since a run began
- **THEN** that run may be treated as unknown, and the 1,000 newer runs can still be played

### Requirement: Hidden effects and lessons
The system SHALL NOT send any option's meter changes to the player, before or after a choice. The UI MAY show the movement between two meter states that the player has already received. The system SHALL send lesson notes only in the debrief of a finished run, and only those of the chosen options.

#### Scenario: While playing
- **WHEN** a player lists the stories, starts a run, reads it or makes the first or second choice
- **THEN** the response contains no option's meter changes and no lesson note

#### Scenario: After the last choice
- **WHEN** a player makes the third choice of an offline run
- **THEN** the response contains the lesson notes of the three chosen options and no others
- **AND** it contains no option's meter changes

#### Scenario: Movement comes from two meter states
- **WHEN** uptime is 95 and the chosen option changes it by +20
- **THEN** the UI shows uptime 100 with +5, the movement between the two states

### Requirement: Raw exposure
The game API SHALL return exposure as the raw meter, where lower is better, and the war room SHALL show the raw value labelled "lower is better". Only the score calculation, the meter color and the debrief screen reverse it.

#### Scenario: Exposure in a finished run
- **WHEN** a run ends with exposure 5
- **THEN** the API returns exposure 5, not 95

#### Scenario: Exposure in the war room
- **WHEN** a player chooses A in Turn 1 of `cicd-token-leak`
- **THEN** the war room shows exposure 20, not 80, with "lower is better"
- **AND** the bar is green, because 100 minus 20 is 80

### Requirement: Meter movement after a choice
After each choice, the UI SHALL show how much each meter moved, with a plus or minus sign, and a line with the chosen letter and the option's text. An improvement SHALL be green and a decline red, where lower exposure is an improvement. A meter that did not move SHALL show no change.

#### Scenario: Story 1, Turn 1, choice A
- **WHEN** a player starts `cicd-token-leak` and chooses A
- **THEN** the war room shows uptime 90 with −5 in red, exposure 20 with +10 in red, evidence 70 with +20 in green and speed 60 with +10 in green
- **AND** it shows "You chose A: Isolate runner 07 but keep it switched on for evidence" and Turn 2

#### Scenario: Meter that did not move
- **WHEN** a player starts `cicd-token-leak` and chooses C
- **THEN** exposure shows 0 with −10 in green, and evidence shows 50 with no change

#### Scenario: First turn
- **WHEN** a run has just started
- **THEN** the war room shows uptime 95, exposure 10, evidence 50 and speed 50, with no changes and no "You chose" line

#### Scenario: Third choice
- **WHEN** a player has played A, A in `cicd-token-leak` and chooses C
- **THEN** the screen shows uptime 95 with +15, exposure 0 with −5, evidence 95 with +20 and speed 70 with −10
- **AND** it shows score 90, rank S and the line for choice C

### Requirement: Meter colors
Each meter bar SHALL be green at 75 or more, amber from 40 to 74 and red below 40. For exposure, the color SHALL come from 100 minus exposure.

#### Scenario: Starting meters
- **WHEN** a run has just started
- **THEN** uptime 95 and exposure 10 are green, and evidence 50 and speed 50 are amber

#### Scenario: Exposure at a color limit
- **WHEN** a player finishes `cicd-token-leak` with path A, B, B
- **THEN** uptime 100 is green, exposure 60 is amber, evidence 65 is amber and speed 25 is red

### Requirement: A choice is final
One click on an option, or one press of A, B or C, SHALL make the choice without a confirm step. The keys SHALL work with any keyboard layout. The war room SHALL always show the text "A choice is final."

#### Scenario: One key press
- **WHEN** a player presses A in Turn 1
- **THEN** option A is chosen and Turn 2 appears, with no confirm step

#### Scenario: Hebrew keyboard layout
- **WHEN** the Hebrew layout is active and the player presses the physical A key, which types "ש"
- **THEN** option A is chosen

#### Scenario: Browser shortcut
- **WHEN** a player presses C together with Ctrl, Cmd or Alt
- **THEN** no choice is made

#### Scenario: Phone
- **WHEN** the war room is open on a touch screen
- **THEN** "A choice is final." is visible

### Requirement: No accidental second choice
The UI SHALL send one choice at a time and ignore any other click or key until the reply is shown. It SHALL also ignore choices for 500 ms after a new turn appears, and the buttons of the end screen for 500 ms after it appears. A held key SHALL count as one press.

#### Scenario: Double click in Turn 1
- **WHEN** a player double-clicks option A in Turn 1
- **THEN** the run is at Turn 2 with path A

#### Scenario: Choice too early
- **WHEN** a player presses B 300 ms after Turn 2 appears
- **THEN** nothing happens and the run stays at Turn 2
- **AND** pressing B again after 500 ms chooses it

#### Scenario: Held key
- **WHEN** a player holds A for three seconds in Turn 1
- **THEN** the run is at Turn 2 with path A

#### Scenario: Double click on the third choice
- **WHEN** a player double-clicks an option in Turn 3
- **THEN** the end screen stays open and no new run starts

### Requirement: Page refresh
After a page refresh in the same browser tab, the UI SHALL show the same run at its current turn or its end screen, with the last meter movement and the "You chose" line.

#### Scenario: Refresh in Turn 2
- **WHEN** a player chooses A in Turn 1 of `cicd-token-leak` and refreshes the page
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and "You chose A: Isolate runner 07 but keep it switched on for evidence"

#### Scenario: Refresh while a choice is being sent
- **WHEN** a player refreshes after choosing A in Turn 1 but before the reply arrives, and the server counted the choice
- **THEN** Turn 2 is shown with the movement and the line for choice A

#### Scenario: Refresh after the end
- **WHEN** a player finishes a run and refreshes the page
- **THEN** the end screen shows the same meters, movement, score and rank

### Requirement: Choice already counted
When the server rejects a choice because it is not for the current turn or the run is finished, the UI SHALL load the run again, show it as it is now and say that the choice was already counted.

#### Scenario: Same run in two tabs
- **WHEN** a run is open at Turn 1 in two tabs, the first chooses A and then the second chooses C
- **THEN** the second tab shows Turn 2 with "That choice was already counted. This is the current turn."
- **AND** it shows the movement and the "You chose" line of choice A, which is the one that counted

#### Scenario: Other tab is two choices ahead
- **WHEN** the first tab has made two choices and the second tab, still at Turn 1, makes one
- **THEN** the second tab shows Turn 3 and the message, with no movement and no "You chose" line

#### Scenario: Run already finished
- **WHEN** the rejected choice belongs to a run that is finished
- **THEN** the end screen is shown with "That choice was already counted."

### Requirement: Lost run screen
When the server no longer has the run, the UI SHALL show "This run is no longer available" and offer to start a new run of the same story or to choose a story.

#### Scenario: Server restarted
- **WHEN** the server restarts after Turn 1 and the player makes a choice or refreshes the page
- **THEN** the "This run is no longer available" screen is shown
- **AND** "Start a new run" opens Turn 1 of the same story with the starting meters

### Requirement: Server cannot be reached
When a request fails or gets no answer within 15 seconds, the UI SHALL show "Can't reach the server." and a "Try again" button. After a failed choice it SHALL add "Your choice may not have been counted." Trying again SHALL load the run and SHALL NOT send the choice again.

#### Scenario: Choice was not counted
- **WHEN** a choice in Turn 1 never reaches the server, and the player presses "Try again" once the server can be reached
- **THEN** Turn 1 is shown and the player can choose again

#### Scenario: Choice was counted but the reply was lost
- **WHEN** the server counts choice A but the reply is lost, and the player presses "Try again"
- **THEN** Turn 2 is shown with the movement and the line for choice A
- **AND** the meters changed only once

#### Scenario: Story list cannot be loaded
- **WHEN** the story list fails to load
- **THEN** "Can't reach the server." is shown with "Try again", which loads the list again

### Requirement: Safe display of story text
The UI SHALL show all story text as plain text and SHALL NOT run or render it as HTML. The page SHALL be sent with a security header that allows scripts only from the app's own files.

#### Scenario: Story text contains HTML
- **WHEN** a story has `<script>alert(1)</script>` or `<img src=x onerror=alert(1)>` in its title, intro, situation, logs, options or hints
- **THEN** the characters are shown as text and no script runs

#### Scenario: Security header
- **WHEN** a browser requests the game page
- **THEN** the response has a Content-Security-Policy that allows scripts only from the app itself, with no inline scripts
