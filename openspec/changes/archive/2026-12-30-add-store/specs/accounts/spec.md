# Spec Delta

## MODIFIED Requirements

### Requirement: Menu
Every screen of a logged-in player SHALL show a menu with, in this order, "Play", "My runs", "Leaderboard", "Profile", "Store", a badge with the user's picture or the first letter of the username, the username and a "Log out" button. The login screen SHALL show no menu. The menu SHALL mark the page that is open, for the eye and for screen readers. An opened saved run SHALL count as "My runs". While a request is on its way, every button of the menu SHALL be disabled.

#### Scenario: Every screen
- **WHEN** Dana is on the story list, the loading screen, a turn, the debrief, the lost run screen, "My runs", an opened saved run, the leaderboard, the profile, the store or "Can't reach the server."
- **THEN** the menu is shown above it, with "Dana"

#### Scenario: Play during a run
- **WHEN** Dana is in Turn 2 of a run, opens the leaderboard and presses "Play"
- **THEN** Turn 2 of the same run is shown

#### Scenario: Play after a run
- **WHEN** Dana has finished a run, opens the leaderboard and presses "Play"
- **THEN** the story list is shown

#### Scenario: Current page
- **WHEN** Dana opens "My runs" and then one of the runs
- **THEN** on both pages "My runs", and no other button, is marked as the current page

#### Scenario: Long name on a phone
- **WHEN** a user with a 20-character username plays on a screen 360 pixels wide
- **THEN** every button of the menu and the badge are visible in one line, and the page does not scroll sideways

#### Scenario: Long name on a computer
- **WHEN** a user with a 20-character username plays on a screen of any width above that of a phone
- **THEN** the menu stays in one line, and a name that does not fit is shortened with "…"

#### Scenario: Request on its way
- **WHEN** a choice is being sent or the loading screen is shown
- **THEN** every button of the menu is disabled until the reply is shown

#### Scenario: Picture in the badge
- **WHEN** Dana chooses Robot on the profile page and then opens the leaderboard
- **THEN** the badge shows Robot on both pages, with the name "Picture: Robot" for screen readers
- **AND** it shows "D" again after Dana chooses no picture

#### Scenario: Frame in the badge
- **WHEN** Dana uses Gold frame in the store, opens "My runs" and refreshes the page
- **THEN** the badge has Gold frame around Dana's picture on both pages and after the refresh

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

### Requirement: Logging out in the browser
Pressing "Log out" SHALL at once delete the login, the picture, the frame and the saved run from the tab and show the login screen at the address of the game, without a confirm step and without waiting for the server. While another request is on its way, "Log out" SHALL be disabled.

#### Scenario: Dana logs out and Omer logs in
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, logs out, and Omer logs in on the same tab
- **THEN** Dana sees "You are logged out." and Dana's token stops working
- **AND** Omer sees the story list with "Omer", and nothing of Dana's run

#### Scenario: Refresh after logout
- **WHEN** Dana logs out during a run and refreshes the page
- **THEN** the login screen is shown

#### Scenario: Server cannot be reached during logout
- **WHEN** Dana logs out while the server is stopped
- **THEN** the login screen is shown at once, and the login and the run are gone from the tab
- **AND** the message becomes "You are logged out in this tab. The server could not be reached, so this login ends by itself within 24 hours."

#### Scenario: Login had already ended
- **WHEN** Dana logs out with a token that has expired
- **THEN** "You are logged out." is shown, without an error

#### Scenario: Request on its way
- **WHEN** a choice is being sent or the loading screen is shown
- **THEN** "Log out" is disabled until the reply is shown

#### Scenario: Logging out on My runs
- **WHEN** Dana logs out on "My runs" or on an opened run, and Omer logs in on the same tab
- **THEN** Omer sees the story list, not "My runs" and nothing of Dana's runs

#### Scenario: Back button after logging out
- **WHEN** Dana logs out and presses the browser's Back button to reach a page of Dana's runs
- **THEN** the login screen stays, and nothing of Dana's runs is shown

#### Scenario: Logging out on the profile
- **WHEN** Dana, who has an uploaded picture, logs out on the profile, and Omer, who has none, logs in on the same tab
- **THEN** Omer sees the story list with "O" in the badge
- **AND** nothing of Dana's medals or picture is on the page, in the tab's saved data or in the browser's cache, also after pressing the browser's Back button

#### Scenario: Logging out on the store
- **WHEN** Dana, who uses Gold frame, logs out on the store, and Omer, who has no frame, logs in on the same tab
- **THEN** Omer sees the story list with "O" in the badge and no frame
- **AND** nothing of Dana's balance, items or frame is on the page, in the tab's saved data or in the browser's cache, also after pressing the browser's Back button

### Requirement: Menu on a phone
On a phone, the menu SHALL show icons without words and leave out the username, but screen readers SHALL still get the name of every button and the username. Every button SHALL be at least 44 by 44 pixels.

#### Scenario: Icons only
- **WHEN** Dana opens the leaderboard on a screen 360 pixels wide
- **THEN** the menu shows an icon for each page, the badge with Dana's picture or "D" and an icon for logging out, and no words
- **AND** a screen reader reads "Play", "My runs", "Leaderboard", "Profile", "Store", the names of the picture and the frame if there are any, "Dana" and "Log out"
