# Spec Delta

## ADDED Requirements

### Requirement: Loading screen
Before Turn 1 of every new run, the UI SHALL show a loading screen with "Loading incident" for about two seconds, and for longer if the server has not replied yet. It SHALL NOT show 100% before the reply has arrived. If the start fails, the UI SHALL show the error at once. Opening a run that already exists SHALL NOT show the loading screen.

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
- **WHEN** a player refreshes the page while the loading screen is shown
- **THEN** the screen from before the start is shown again: the story list, the debrief or the lost run screen
- **AND** the player can start a new run from there

#### Scenario: Refresh in Turn 1
- **WHEN** a player refreshes the page in Turn 1
- **THEN** Turn 1 is shown again without the loading screen

#### Scenario: Reduced motion
- **WHEN** the browser asks for reduced motion
- **THEN** the loading bar changes without animation, and the steps and the time stay the same

### Requirement: Debrief screen
When a run is finished, the UI SHALL show the rank, the score out of 100, the four final results, one "Lessons from your choices" list in turn order, the path, "Play again" and "Choose a story". Exposure SHALL be shown as "Low exposure", 100 minus the raw value. Each result SHALL show its total change since the start of the run with a plus or minus sign, and nothing when the change is 0. If the starting meters are not known, no change SHALL be shown.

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

## MODIFIED Requirements

### Requirement: Raw exposure
The game API SHALL return exposure as the raw meter, where lower is better, and the war room SHALL show the raw value labelled "lower is better". Only the score calculation, the meter color and the debrief screen reverse it.

#### Scenario: Exposure in a finished run
- **WHEN** a run ends with exposure 5
- **THEN** the API returns exposure 5, not 95

#### Scenario: Exposure in the war room
- **WHEN** a player chooses A in Turn 1 of `cicd-token-leak`
- **THEN** the war room shows exposure 20, not 80, with "lower is better"
- **AND** the bar is green, because 100 minus 20 is 80

#### Scenario: Exposure in the debrief
- **WHEN** a run ends with exposure 5
- **THEN** the debrief shows "Low exposure" 95

### Requirement: Meter movement after a choice
After the first and the second choice, the war room SHALL show how much each meter moved, with a plus or minus sign, and a line with the chosen letter and the option's text. An improvement SHALL be green and a decline red, where lower exposure is an improvement. A meter that did not move SHALL show no change.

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
- **THEN** the debrief is shown, with the total changes since the start
- **AND** it does not show the movement of the third choice (uptime +15, exposure −5, evidence +20, speed −10) or a "You chose" line

### Requirement: Meter colors
Each meter bar, in the war room and in the debrief, SHALL be green at 75 or more, amber from 40 to 74 and red below 40. For exposure, the color SHALL come from 100 minus exposure.

#### Scenario: Starting meters
- **WHEN** a run has just started
- **THEN** uptime 95 and exposure 10 are green, and evidence 50 and speed 50 are amber

#### Scenario: Exposure at a color limit
- **WHEN** a player finishes `cicd-token-leak` with path A, B, B
- **THEN** the debrief shows uptime 100 in green, low exposure 40 in amber, evidence 65 in amber and speed 25 in red

### Requirement: No accidental second choice
The UI SHALL send one choice at a time and ignore any other click or key until the reply is shown. It SHALL also ignore choices for 500 ms after a new turn appears, and the buttons of the debrief for 500 ms after it appears. A held key SHALL count as one press.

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
- **THEN** the debrief stays open and no new run starts

### Requirement: Page refresh
After a page refresh in the same browser tab, the UI SHALL show the same run as before: a turn with the last meter movement and the "You chose" line, or the debrief with the total changes since the start.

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
- **THEN** the debrief is shown with "That choice was already counted."
- **AND** it shows the total changes since the start, even if this tab missed two or more choices
