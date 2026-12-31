# Spec Delta

## MODIFIED Requirements

### Requirement: Menu
Every screen of a logged-in player SHALL show a menu with, in this order, "Play", "My runs", "Leaderboard", "Profile", "Store", a badge with the user's picture or the first letter of the username, the username, a "Mute sounds" button and a "Log out" button. The login screen SHALL show no menu. The menu SHALL mark the page that is open, for the eye and for screen readers. An opened saved run SHALL count as "My runs". While a request is on its way, only "Mute sounds" SHALL work.

#### Scenario: Every screen
- **WHEN** Dana is on the story list, the loading screen, a turn, the debrief, the lost run screen, "My runs", an opened saved run, the leaderboard, the profile, the store, the story map or "Can't reach the server."
- **THEN** the menu is shown above it, with "Dana"

#### Scenario: Play during a run
- **WHEN** Dana is in Turn 2 of a run, opens the leaderboard and presses "Play"
- **THEN** Turn 2 of the same run is shown

#### Scenario: Play after a run
- **WHEN** Dana has finished a run, opens the leaderboard and presses "Play"
- **THEN** the story list is shown

#### Scenario: Current page
- **WHEN** Dana opens "My runs", then one of the runs, and then the story map
- **THEN** on all three pages "My runs", and no other button, is marked as the current page

#### Scenario: Long name on a phone
- **WHEN** a user with a 20-character username plays on a screen 360 pixels wide
- **THEN** every button of the menu and the badge are visible in one line, and the page does not scroll sideways

#### Scenario: Long name on a computer
- **WHEN** a user with a 20-character username plays on a screen of any width above that of a phone
- **THEN** the menu stays in one line, and a name that does not fit is shortened with "…", but at least 60 pixels of it are visible

#### Scenario: Request on its way
- **WHEN** a choice is being sent or the loading screen is shown
- **THEN** every button of the menu except "Mute sounds" is disabled until the reply is shown

#### Scenario: Picture in the badge
- **WHEN** Dana chooses Robot on the profile page and then opens the leaderboard
- **THEN** the badge shows Robot on both pages, with the name "Picture: Robot" for screen readers
- **AND** it shows "D" again after Dana chooses no picture

#### Scenario: Frame in the badge
- **WHEN** Dana uses Gold frame in the store, opens "My runs" and refreshes the page
- **THEN** the badge has Gold frame around Dana's picture on both pages and after the refresh

### Requirement: Menu on a phone
On a phone, the menu SHALL show icons without words and leave out the username, but screen readers SHALL still get the name of every button and the username. Every button SHALL be at least 44 by 44 pixels.

#### Scenario: Icons only
- **WHEN** Dana opens the leaderboard on a screen 360 pixels wide
- **THEN** the menu shows an icon for each page, the badge with Dana's picture or "D", an icon for the sounds and an icon for logging out, and no words
- **AND** a screen reader reads "Play", "My runs", "Leaderboard", "Profile", "Store", the names of the picture and the frame if there are any, "Dana", "Mute sounds" and "Log out"

#### Scenario: Widest menu
- **WHEN** a user whose picture is in the widest frame opens any page on a screen 360 pixels wide
- **THEN** all seven buttons and the badge are in one line, none covers another, and the page does not scroll sideways

### Requirement: Ended login in the browser
When the server says that the player is not logged in, the browser SHALL delete the login of this tab and show the login screen with "Your login has ended. Log in again to continue." After the next login it SHALL show the page of the current address, and SHALL NOT repeat the start or the choice that was rejected.

#### Scenario: On the story list
- **WHEN** Dana's token has expired, and Dana presses "Start incident" on the story list
- **THEN** the login screen is shown with the message
- **AND** after logging in, the story list is shown and no run has started

#### Scenario: On the debrief
- **WHEN** Dana's token has expired, and Dana presses "Play again" in the debrief or refreshes it
- **THEN** the login screen is shown with the message
- **AND** after Dana logs in again, the same debrief is shown

#### Scenario: Logged out on a copy of the tab
- **WHEN** Dana duplicates the tab, logs out in one copy and makes a choice in the other
- **THEN** the other copy shows the login screen with the message

#### Scenario: On My runs
- **WHEN** Dana's token has expired, and Dana opens or refreshes "My runs" or a saved run
- **THEN** the login screen is shown with the message
- **AND** after Dana logs in again, the same page is shown

#### Scenario: On the leaderboard
- **WHEN** Dana's token has expired, and Dana opens or refreshes the leaderboard
- **THEN** the login screen is shown with the message
- **AND** after the next login the leaderboard is shown, with "You" on the row of the user who logged in

#### Scenario: On the profile
- **WHEN** Dana's token has expired, and Dana opens or refreshes the profile, or chooses a medal or a picture on it
- **THEN** the login screen is shown with the message
- **AND** after the next login the profile of the user who logged in is shown, and the rejected choice is not repeated

#### Scenario: On the store
- **WHEN** Dana's token has expired, and Dana opens or refreshes the store, buys an item or uses one
- **THEN** the login screen is shown with the message
- **AND** after the next login the store of the user who logged in is shown, nothing was bought, and the rejected request is not repeated

#### Scenario: On the story map
- **WHEN** Dana's token has expired, and Dana opens or refreshes the story map
- **THEN** the login screen is shown with the message
- **AND** after the next login the map of the user who logged in is shown
