# Spec Delta

## MODIFIED Requirements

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

#### Scenario: Login that is too large
- **WHEN** someone logs in as `Dana` with a password of 20,000 characters, which the server answers with 413
- **THEN** "Wrong username or password." is shown
