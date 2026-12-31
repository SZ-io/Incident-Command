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
Code SHALL set the rank from the rounded score: S for 90 and above, A for 75 and above, B for 60 and above, and C below 60. On a path of an offline story on which money is lost, the rank SHALL be at most C, and on which money may be lost, at most B. The cap SHALL NOT change the score, the meters or the points. The saved record SHALL hold the capped rank.

#### Scenario: Rank boundaries
- **WHEN** runs end with scores 90, 75, 60 and 59
- **THEN** their ranks are S, A, B and C

#### Scenario: Rank after rounding
- **WHEN** the average of a run is 89.5
- **THEN** the score is 90 and the rank is S

#### Scenario: Money is lost
- **WHEN** a player finishes `mailbox-takeover` with path B, A, A and score 74
- **THEN** the rank is C, and My runs and the leaderboard show score 74 and rank C

#### Scenario: Money may be lost
- **WHEN** a player finishes `mailbox-takeover` with path C, C, B and score 75
- **THEN** the rank is B

#### Scenario: Rank already within the cap
- **WHEN** a player finishes `mailbox-takeover` with path C, C, C and score 64, or with path A, B, B and score 53
- **THEN** the ranks are B and C, as without the cap

### Requirement: Offline mode
The game SHALL be fully playable without an API key, and the player SHALL be able to choose offline mode even when a key is set. In offline mode the player SHALL pick one of the 2-3 stored stories, and the run SHALL make no AI calls and be marked OFFLINE on screen.

#### Scenario: Check 10 - offline run without a key
- **WHEN** no API key is set and a logged-in user picks a stored story and plays all three turns
- **THEN** the run finishes with a score, rank and debrief, without any AI call
- **AND** it is saved with mode offline and the ID of that story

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

#### Scenario: Typing in a form
- **WHEN** a player types `abc` or "ש" in the username or password field, with any keyboard layout
- **THEN** the letters appear in the field and no choice is made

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

### Requirement: Login ends during a run
When the server rejects a choice because the player is not logged in, the UI SHALL add "That choice was not counted." to the message on the login screen. After the same user logs in, it SHALL show the run at the same turn and SHALL NOT send the choice again.

#### Scenario: Choice with an expired token
- **WHEN** Dana's token expires in Turn 2 and Dana chooses B
- **THEN** the login screen shows "Your login has ended. Log in again to continue. That choice was not counted."
- **AND** after Dana logs in, Turn 2 is shown with path A, and Dana can choose again

### Requirement: Page addresses
The game, "My runs", each opened saved run, the leaderboard, the profile, the store and the story map SHALL have their own address in the browser. A refresh SHALL show the page of the address, and the browser's Back and Forward buttons SHALL move between these pages. An address that is none of them SHALL show the game. If the address changes while a request is on its way, the new page SHALL be shown once that request has ended.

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

#### Scenario: Store address
- **WHEN** Dana goes from the profile to the store, buys an item, refreshes the page and presses the browser's Back button
- **THEN** the store with the item as owned is shown after the refresh, nothing is bought again, and the profile is shown after Back

#### Scenario: Story map address
- **WHEN** Dana goes from "My runs" to the story map, refreshes the page and presses the browser's Back button
- **THEN** the story map is shown after the refresh, and "My runs" after Back

### Requirement: Leaving a run in progress
Opening "My runs", a saved run, the leaderboard, the profile, the store or the story map SHALL NOT change or end the run in progress, and SHALL NOT need a confirm step. Returning to the game SHALL show the run at the same turn, with the last meter movement and the "You chose" line.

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

#### Scenario: Turn 2, store and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the store, buys an item and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, story map and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the story map from "My runs", opens a point and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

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

### Requirement: Points in the debrief
The debrief SHALL show "+N points" for the points that this run earned, also when N is 0, and SHALL show the same number after a refresh, after a server restart and when the run is opened from "My runs".

#### Scenario: First run
- **WHEN** Dana's first finished run is `cicd-token-leak` with path A, A, C and score 90
- **THEN** the debrief shows "+90 points", also after a refresh
- **AND** the status line says "Incident closed. Score 90, rank S. 90 points earned." before the medals

#### Scenario: Same path again in the debrief
- **WHEN** Dana finishes the same path a second time
- **THEN** the debrief shows "+0 points"
- **AND** the first run, opened from "My runs", still shows "+90 points"

#### Scenario: One point
- **WHEN** a run improves Dana's best score in a story from 89 to 90
- **THEN** the debrief shows "+1 point"

### Requirement: Secret unlocked in the debrief
The debrief SHALL show "Secret unlocked" and the name for every secret that this run unlocked, also after a refresh and when the run is opened from "My runs". No other run SHALL show it.

#### Scenario: Third rank C
- **WHEN** Dana's third different run with rank C unlocks The boss
- **THEN** its debrief shows "Secret unlocked" with "The boss" and its drawing, also after a refresh, and the status line says so

#### Scenario: Fourth rank C
- **WHEN** Dana then finishes a fourth different path with rank C
- **THEN** its debrief shows no unlocked secret

#### Scenario: Medal and secret together
- **WHEN** one run earns the last of the nine medals
- **THEN** its debrief shows that medal and "Secret unlocked" with "Legend frame"

### Requirement: Reason for a lowered rank
When the cap lowers a rank, the debrief and the status line SHALL say why in one line, also after a refresh, after a server restart and when the run is opened from "My runs". Without a lowered rank, no such line SHALL be shown.

#### Scenario: Lowered to C
- **WHEN** a player finishes `mailbox-takeover` with path B, A, A
- **THEN** the debrief shows "Rank lowered from B to C because the money was lost."

#### Scenario: Lowered to B
- **WHEN** a player finishes `mailbox-takeover` with path C, C, B
- **THEN** the debrief shows "Rank lowered from A to B because the money may be lost."

#### Scenario: Not lowered
- **WHEN** a player finishes `mailbox-takeover` with path A, B, B, on which the money is lost, or with path B, A, B
- **THEN** the debrief shows no such line

### Requirement: Rare unlocks in the debrief
Five unlocks are rare: Perfect command, Casebook, You're fired, The boss and Legend frame. When the third choice of a run brings one of them for the first time, the browser SHALL play its own animation over the debrief, with its name and rule. Several SHALL play one after another, in the order of this list. All other medals SHALL keep their calm look, and the debrief SHALL show every medal and secret as before.

#### Scenario: First rank S
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C as the first run
- **THEN** the animation of Perfect command plays over the debrief, and no other
- **AND** the debrief shows all six medals of that run

#### Scenario: Two unlocks in one run
- **WHEN** Dana's third story ends with the first rank C, so that the run brings Casebook and You're fired
- **THEN** the animation of Casebook plays first and then the one of You're fired

#### Scenario: Common medals only
- **WHEN** a run earns First response and Good call, and nothing rare
- **THEN** no animation plays

#### Scenario: Earned before
- **WHEN** Dana earned Perfect command in an earlier run, also one from before the animations existed, and finishes another run with rank S
- **THEN** no animation plays

### Requirement: Rare unlocks play once
The server SHALL send the list of rare unlocks only in the answer to the choice that finished the run. In every later answer about that run the list SHALL be empty. The animation SHALL NOT play if the player has left the game before the answer arrives, and leaving the debrief SHALL end it.

#### Scenario: Refresh and saved run
- **WHEN** Dana sees the animation of Perfect command, refreshes the debrief, and later opens the run from "My runs"
- **THEN** no animation plays again, and "Medal earned" with Perfect command is shown both times

#### Scenario: Save failed first
- **WHEN** the save of a run with rank S fails, and Dana chooses again and it works
- **THEN** the animation plays once

#### Scenario: Reply is lost
- **WHEN** the server counts the third choice, the reply is lost, and Dana presses "Try again"
- **THEN** the debrief shows the medal, and no animation plays

#### Scenario: Back button
- **WHEN** Dana presses the browser's Back button before the reply arrives, or while an animation plays
- **THEN** the other page is shown without an animation and without its sound

### Requirement: Length and skipping
Each animation SHALL last about three seconds, and never more than four. A click or Escape SHALL end the one that is playing, with its sound, and the next one SHALL follow. Both SHALL be ignored in the first 500 ms of each animation. The click SHALL NOT reach a button of the debrief below.

#### Scenario: Skipping one of two
- **WHEN** Casebook and You're fired are waiting, and Dana presses Escape one second into the first
- **THEN** You're fired starts at once, and a second Escape after 500 ms shows the debrief

#### Scenario: Double click on the third choice
- **WHEN** Dana double-clicks the third choice of a run with a rare unlock
- **THEN** the animation plays and is not skipped

#### Scenario: Click over a button
- **WHEN** Dana clicks during an animation at the place of "Play again"
- **THEN** the animation ends and no new run starts

### Requirement: Safe and calm animations
No part of an animation SHALL flash more than three times in any one second, for any player and also when animations are skipped. When the browser asks for reduced motion, each rare unlock SHALL be a still card with the same picture, name and rule for the same time, without movement, flashes, shaking or sparks, and with one calm tone.

#### Scenario: Count of flashes
- **WHEN** each of the five animations is recorded and its flashes are counted
- **THEN** no window of one second has more than three

#### Scenario: Reduced motion
- **WHEN** the browser asks for reduced motion and Dana unlocks The boss
- **THEN** a still card with "The boss", its rule and its drawing is shown for about three seconds, and nothing on it moves

### Requirement: Debrief stays readable
While an animation plays, the debrief SHALL stay available to screen readers, and the animation SHALL be hidden from them, because the status line already says what was unlocked. The focus SHALL be on the score heading during and after the animations. Moving the focus into the debrief with Tab SHALL end all animations.

#### Scenario: Screen reader
- **WHEN** a run brings You're fired
- **THEN** the status line says "Medal earned: You're fired." with the other medals, and the score heading can be read while the animation plays

#### Scenario: After the animations
- **WHEN** the last animation ends by itself or is skipped
- **THEN** the focus is on the score heading

#### Scenario: Tab
- **WHEN** Dana presses Tab during the first of two animations
- **THEN** both are gone, and the focus is on the next button, which is visible
