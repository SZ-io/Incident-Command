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
Usernames SHALL be 3-20 characters, using only letters, digits and underscores, and SHALL NOT be case-sensitive. Passwords SHALL be 8-64 characters.

#### Scenario: Invalid username or password
- **WHEN** a visitor registers with a 2-character username, a username containing a space, or a 7-character password
- **THEN** the registration is rejected and no account is created

#### Scenario: Username in different case
- **WHEN** the username `Dana` is registered and someone tries to register `dana`
- **THEN** the second registration is rejected as a duplicate
- **AND** the first user can log in as either `Dana` or `dana`

### Requirement: Password storage
The system SHALL store passwords only as hashes, and SHALL NOT store, log or return them as plain text.

#### Scenario: Check 2 - passwords are hashed
- **WHEN** a user registers and the stored user record is read
- **THEN** the record holds a password hash that verifies against the password
- **AND** the plain-text password appears nowhere in the record

### Requirement: Login
The system SHALL return an access token for a correct username and password, and SHALL reject any other login attempt.

#### Scenario: Check 3 - wrong and correct passwords
- **WHEN** a registered user logs in with a wrong password, and then with the correct one
- **THEN** the first attempt is rejected and returns no token
- **AND** the second attempt returns a token

#### Scenario: Unknown username
- **WHEN** someone logs in with a username that is not registered
- **THEN** the attempt is rejected and returns no token

### Requirement: Token checking
Access tokens SHALL expire 24 hours after login, with no refresh token, and the system SHALL treat a request with a missing, invalid or expired token as not logged in.

#### Scenario: Expired token
- **WHEN** a request that needs login carries a token issued more than 24 hours ago
- **THEN** the request is rejected as not logged in
