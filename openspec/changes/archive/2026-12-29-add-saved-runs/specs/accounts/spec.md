# Spec Delta

## MODIFIED Requirements

### Requirement: Account row
Every screen of a logged-in player SHALL show "My runs", the player's username and "Log out", in this order, on a computer and on a phone. The login screen SHALL show none of them. While a request is on its way, "My runs" SHALL be disabled, like "Log out".

#### Scenario: Every screen
- **WHEN** Dana is on the story list, the loading screen, a turn, the debrief, the lost run screen, "My runs", an opened saved run or "Can't reach the server."
- **THEN** "My runs", "Dana" and "Log out" are shown above it

#### Scenario: Long name on a phone
- **WHEN** a user with a 20-character username plays on a screen 360 pixels wide
- **THEN** "My runs", the whole username and "Log out" are visible, and the page does not scroll sideways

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

### Requirement: Logging out in the browser
Pressing "Log out" SHALL at once delete the login and the saved run from the tab and show the login screen at the address of the game, without a confirm step and without waiting for the server. While another request is on its way, "Log out" SHALL be disabled.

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
