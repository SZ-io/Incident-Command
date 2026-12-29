# Spec Delta

## ADDED Requirements

### Requirement: Owner of the saved run
The run that a browser tab keeps for a refresh SHALL belong to the user who played it. After a login, the UI SHALL show that run only to the same user. If another user logs in, or the saved run has no owner, the UI SHALL delete it before showing anything and open the story list.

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

### Requirement: Login ends during a run
When the server rejects a choice because the player is not logged in, the UI SHALL add "That choice was not counted." to the message on the login screen. After the same user logs in, it SHALL show the run at the same turn and SHALL NOT send the choice again.

#### Scenario: Choice with an expired token
- **WHEN** Dana's token expires in Turn 2 and Dana chooses B
- **THEN** the login screen shows "Your login has ended. Log in again to continue. That choice was not counted."
- **AND** after Dana logs in, Turn 2 is shown with path A, and Dana can choose again

## MODIFIED Requirements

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

### Requirement: Page refresh
After a page refresh in the same browser tab, the UI SHALL show a player who is still logged in the same run as before: a turn with the last meter movement and the "You chose" line, or the debrief with the total changes since the start.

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

#### Scenario: Login has ended
- **WHEN** the server answers the start request with not logged in
- **THEN** the login screen is shown at once, without waiting for the two seconds
- **AND** after the same user logs in, the screen from before the start is shown and no new run has started
