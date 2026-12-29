# Spec Delta

## ADDED Requirements

### Requirement: Login screen
The browser SHALL show a login screen with a "Log in" mode and a "Create an account" mode, and SHALL open it in "Log in" mode. Switching the mode SHALL keep the username. After a successful registration, the browser SHALL log the player in with the same username and password, without asking for them again.

#### Scenario: Dana registers
- **WHEN** Dana chooses "Create an account", enters `Dana` and `correct-horse` and presses Enter
- **THEN** the account is created and the story list is shown with "Dana" and "Log out"
- **AND** Dana typed the username and the password only once

#### Scenario: Name typed in another case
- **WHEN** the user registered as `Dana` logs in as `dana`
- **THEN** the browser shows the username "Dana"

#### Scenario: Login after registering fails
- **WHEN** Dana's registration succeeds and the login right after it gets no answer
- **THEN** the "Log in" mode is shown with both fields filled in and "Your account was created. Log in to continue."

#### Scenario: Switching the mode
- **WHEN** a visitor types `Omer` in "Log in" mode and chooses "Create an account"
- **THEN** the username field still holds `Omer`

#### Scenario: Double click on the button
- **WHEN** a player double-clicks "Log in"
- **THEN** one login request is sent, and no story is started by the second click

### Requirement: Checks before sending
In "Create an account" mode, the browser SHALL check the username and password rules before it sends anything, and SHALL count password characters as the server does. In "Log in" mode it SHALL check only that both fields are filled in. It SHALL remove spaces around the username, and SHALL NOT change or cut the password. The server SHALL still check every request.

#### Scenario: Broken rules
- **WHEN** a visitor registers with the username `da` and the password `secret7`
- **THEN** no request is sent
- **AND** "Use 3-20 characters: A-Z, a-z, 0-9 and _." and "Use 8-64 characters." are shown beside the fields, and the focus moves to the username

#### Scenario: Emoji in a password
- **WHEN** a visitor registers with a password of 4 emoji, and then with one of 8 emoji, each emoji being one Unicode character
- **THEN** the first is stopped in the browser as too short
- **AND** the second is sent and accepted

#### Scenario: Password of 64 Hebrew letters
- **WHEN** a visitor pastes a password of 65 Hebrew letters, and then one of 64
- **THEN** the first is stopped in the browser and is not cut to 64
- **AND** the second is accepted and logs in

#### Scenario: Spaces around the fields
- **WHEN** a visitor registers with the username `Dana ` and a password that starts and ends with a space
- **THEN** the account is `Dana`, and the password keeps both spaces

#### Scenario: Old rules do not block a login
- **WHEN** a player enters `Dana` and the 3-character password `abc` in "Log in" mode
- **THEN** the request is sent, and the answer is "Wrong username or password."

### Requirement: Login and registration messages
The login screen SHALL show a message for every failed attempt and SHALL keep what was typed. The message for a wrong login SHALL NOT say which part was wrong. When there is no answer within 15 seconds, the browser SHALL say that the server can't be reached.

#### Scenario: Wrong login
- **WHEN** someone logs in as `Dana` with a wrong password, or with a username that is not registered
- **THEN** both cases show "Wrong username or password."

#### Scenario: Username is taken
- **WHEN** a visitor registers `dana` and `Dana` is registered
- **THEN** "This username is taken. Choose another, or log in if it is yours." is shown

#### Scenario: Server rejects what the browser accepted
- **WHEN** the server answers a registration with a broken rule that the browser did not find
- **THEN** "The server did not accept this username or password. Check the rules." is shown

#### Scenario: Server cannot be reached during login
- **WHEN** a login fails to reach the server or gets no answer within 15 seconds
- **THEN** "Can't reach the server. Try again." is shown, and the player can send the form again

#### Scenario: Reply to a registration is lost
- **WHEN** the server creates the account `Dana` but the reply is lost, and Dana sends the form again
- **THEN** the first attempt shows "Can't reach the server. Try again. Your account may already exist."
- **AND** the second shows that the username is taken, with the advice to log in if it is yours

#### Scenario: Server problem
- **WHEN** the server answers a login or a registration with an internal error
- **THEN** "The server had a problem. Try again." is shown

### Requirement: Password entry
The login screen SHALL let password managers save and fill the username and password, SHALL let the player show the password, and SHALL accept Enter in either field. The browser SHALL never put the password in the page's address or keep it after the player is logged in.

#### Scenario: Password manager
- **WHEN** Dana logs in, saves the password in the browser's password manager, logs out and opens the login screen again
- **THEN** the password manager can fill in both fields

#### Scenario: Show password
- **WHEN** a player types a password and ticks "Show password"
- **THEN** the password is readable, and it is hidden again when the box is cleared

#### Scenario: Password leaves no trace
- **WHEN** Dana registers or logs in with `correct-horse`
- **THEN** `correct-horse` is not in the page's address, the browser tab's saved data or the console

### Requirement: Login kept in the tab
The browser SHALL keep the login for the current tab only. A refresh SHALL NOT end it, and a new tab SHALL need a new login. Saved login data that is damaged SHALL be treated as no login.

#### Scenario: Refresh after login
- **WHEN** Dana logs in and refreshes the page
- **THEN** Dana is still logged in

#### Scenario: New tab
- **WHEN** Dana is logged in and opens the game's address in a new empty tab
- **THEN** the new tab shows the login screen

#### Scenario: Damaged login data
- **WHEN** the saved token holds a character that no token has, and the page is loaded
- **THEN** the login screen is shown, not "Can't reach the server."

### Requirement: Account row
Every screen of a logged-in player SHALL show the player's username and "Log out", on a computer and on a phone. The login screen SHALL show neither.

#### Scenario: Every screen
- **WHEN** Dana is on the story list, the loading screen, a turn, the debrief, the lost run screen or "Can't reach the server."
- **THEN** "Dana" and "Log out" are shown above it

#### Scenario: Long name on a phone
- **WHEN** a user with a 20-character username plays on a screen 360 pixels wide
- **THEN** the whole username and "Log out" are visible, and the page does not scroll sideways

### Requirement: Ended login in the browser
When the server says that the player is not logged in, the browser SHALL delete the login of this tab and show the login screen with "Your login has ended. Log in again to continue." After the next login it SHALL NOT repeat the start or the choice that was rejected.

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

### Requirement: Logging out in the browser
Pressing "Log out" SHALL at once delete the login and the saved run from the tab and show the login screen, without a confirm step and without waiting for the server. While another request is on its way, "Log out" SHALL be disabled.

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
