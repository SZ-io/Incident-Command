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
