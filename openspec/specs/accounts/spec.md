# accounts Specification

## Purpose
Let players register and log in, so that every run belongs to a known user and passwords stay safe.

## Requirements

### Requirement: Registration
The system SHALL let a visitor register with a username and password, and SHALL reject a username that is already taken.

#### Scenario: Check 1 - new and duplicate usernames
- **WHEN** a visitor registers a new username, and the same username is then registered again
- **THEN** the first registration succeeds
- **AND** the second is rejected and the first account is unchanged

### Requirement: Username and password rules
Usernames SHALL be 3-20 characters, using only the letters A-Z and a-z, digits and underscores, and SHALL NOT be case-sensitive. Passwords SHALL be 8-64 characters. A password character is one Unicode character, however many bytes it takes. Spaces in a password SHALL be kept and counted, including at its start and end.

#### Scenario: Invalid username or password
- **WHEN** a visitor registers with a 2-character username, a username containing a space, or a 7-character password
- **THEN** the registration is rejected and no account is created

#### Scenario: Username in different case
- **WHEN** the username `Dana` is registered and someone tries to register `dana`
- **THEN** the second registration is rejected as a duplicate
- **AND** the first user can log in as either `Dana` or `dana`

#### Scenario: Password of 64 Hebrew letters
- **WHEN** a visitor registers with a password of 64 Hebrew letters
- **THEN** the registration succeeds and the user can log in with that password
- **AND** a login with a different last letter is rejected

#### Scenario: Spaces in a password
- **WHEN** a user registered with a password that starts and ends with a space, and logs in without those spaces
- **THEN** the login is rejected
- **AND** a login with the spaces succeeds

### Requirement: Password storage
The system SHALL store passwords only as hashes, and SHALL NOT store, log or return them as plain text.

#### Scenario: Check 2 - passwords are hashed
- **WHEN** a user registers and the stored user record is read
- **THEN** the record holds a password hash that verifies against the password
- **AND** the plain-text password appears nowhere in the record

### Requirement: Login
The system SHALL return an access token for a correct username and password, and SHALL reject any other login attempt. The answer SHALL be the same for a wrong password and for an unknown username.

#### Scenario: Check 3 - wrong and correct passwords
- **WHEN** a registered user logs in with a wrong password, and then with the correct one
- **THEN** the first attempt is rejected and returns no token
- **AND** the second attempt returns a token

#### Scenario: Unknown username
- **WHEN** someone logs in with a username that is not registered
- **THEN** the attempt is rejected and returns no token
- **AND** the answer is the same as for a wrong password

### Requirement: Token checking
Access tokens SHALL expire 24 hours after login, with no refresh token, and the system SHALL treat a request with a missing, invalid or expired token as not logged in. A server restart SHALL NOT end a login.

#### Scenario: Expired token
- **WHEN** a request that needs login carries a token issued more than 24 hours ago
- **THEN** the request is rejected as not logged in

#### Scenario: Token that has not expired
- **WHEN** a request that needs login carries a token issued less than 24 hours ago that was not used to log out
- **THEN** the request is accepted

#### Scenario: Missing or invalid token
- **WHEN** a request that needs login carries no token, or one that the system never issued
- **THEN** the request is rejected as not logged in

#### Scenario: Server restarts after login
- **WHEN** the server restarts and a user sends a token issued before the restart that has not expired
- **THEN** the user is still logged in

### Requirement: Logout
The system SHALL let a logged-in user log out. The token used to log out SHALL stop working at once. The user's other tokens SHALL keep working.

#### Scenario: Token after logout
- **WHEN** a user logs out and then sends a request that needs login with the same token
- **THEN** the request is rejected as not logged in

#### Scenario: Logged in twice
- **WHEN** a user has logged in on two devices and logs out on one of them
- **THEN** the token of the other device still works

#### Scenario: Logout without login
- **WHEN** someone who is not logged in tries to log out
- **THEN** the request is rejected as not logged in

### Requirement: No password in error answers
An error answer SHALL NOT contain the password that was sent, whatever is wrong with the request.

#### Scenario: Password too short
- **WHEN** a visitor registers with the 7-character password `secret7`
- **THEN** the answer names the password field and the broken rule
- **AND** `secret7` appears nowhere in the answer

#### Scenario: Another field is missing
- **WHEN** a registration or login request holds a password but no username
- **THEN** the request is rejected and the password appears nowhere in the answer

#### Scenario: Password that is not valid text
- **WHEN** a visitor registers with a password that contains a broken Unicode character
- **THEN** the registration is rejected as invalid, not as a server error
- **AND** no part of the password appears in the answer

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
