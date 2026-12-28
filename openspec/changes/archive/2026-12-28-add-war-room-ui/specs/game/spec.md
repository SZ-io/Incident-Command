# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
