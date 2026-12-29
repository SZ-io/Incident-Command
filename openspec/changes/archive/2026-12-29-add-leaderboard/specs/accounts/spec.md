# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Account row`
- TO: `### Requirement: Menu`

## MODIFIED Requirements

### Requirement: Menu
Every screen of a logged-in player SHALL show a menu with, in this order, "Play", "My runs", "Leaderboard", a badge with the first letter of the username, the username and a "Log out" button. The login screen SHALL show no menu. The menu SHALL mark the page that is open, for the eye and for screen readers. An opened saved run SHALL count as "My runs". While a request is on its way, every button of the menu SHALL be disabled.

#### Scenario: Every screen
- **WHEN** Dana is on the story list, the loading screen, a turn, the debrief, the lost run screen, "My runs", an opened saved run, the leaderboard or "Can't reach the server."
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

### Requirement: Login screen
The browser SHALL show a login screen with a "Log in" mode and a "Create an account" mode, and SHALL open it in "Log in" mode. Switching the mode SHALL keep the username. After a successful registration, the browser SHALL log the player in with the same username and password, without asking for them again.

#### Scenario: Dana registers
- **WHEN** Dana chooses "Create account", enters `Dana` and `correct-horse` and presses Enter
- **THEN** the account is created and the story list is shown with the menu, for the user "Dana"
- **AND** Dana typed the username and the password only once

#### Scenario: Name typed in another case
- **WHEN** the user registered as `Dana` logs in as `dana`
- **THEN** the browser shows the username "Dana"

#### Scenario: Login after registering fails
- **WHEN** Dana's registration succeeds and the login right after it gets no answer
- **THEN** the "Log in" mode is shown with both fields filled in and "Your account was created. Log in to continue."

#### Scenario: Switching the mode
- **WHEN** a visitor types `Omer` in "Log in" mode and chooses "Create account"
- **THEN** the username field still holds `Omer`

#### Scenario: Double click on the button
- **WHEN** a player double-clicks "Log in"
- **THEN** one login request is sent, and no story is started by the second click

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

## ADDED Requirements

### Requirement: Menu on a phone
On a phone, the menu SHALL show icons without words and leave out the username, but screen readers SHALL still get the name of every button and the username. Every button SHALL be at least 44 by 44 pixels.

#### Scenario: Icons only
- **WHEN** Dana opens the leaderboard on a screen 360 pixels wide
- **THEN** the menu shows an icon for each page, the badge "D" and an icon for logging out, and no words
- **AND** a screen reader reads "Play", "My runs", "Leaderboard", "Dana" and "Log out"

### Requirement: Login tabs and scene
Two tabs, "Log in" and "Create account", SHALL switch the mode and show which one is open, also to screen readers. A scene with the name of the game SHALL stand beside the form, and above it on a phone.

#### Scenario: Tab that is already open
- **WHEN** a visitor has typed a username and a password in "Log in" mode and presses the "Log in" tab
- **THEN** nothing changes, and both fields keep their text

#### Scenario: Login on a phone
- **WHEN** a visitor opens the login screen on a screen of 360 by 640 pixels
- **THEN** both tabs, both fields and the "Log in" button are visible without scrolling
