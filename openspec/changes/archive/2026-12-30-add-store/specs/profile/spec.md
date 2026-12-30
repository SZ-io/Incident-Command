# Spec Delta

## MODIFIED Requirements

### Requirement: Choosing a picture
Every user SHALL be able to choose one of eight ready-made pictures: Intruder, Commander, Analyst, Forensics, On call, Red team, Blue team and Robot. A user SHALL be able to choose an uploaded picture, a bought one and an unlocked secret one as well, and every user SHALL be able to choose none. Without a picture, the first letter of the username SHALL be shown. The server SHALL reject a picture that the user cannot choose.

#### Scenario: New user
- **WHEN** Dana has just registered and opens the profile
- **THEN** the letter "D" is shown in place of a picture

#### Scenario: Ready-made picture
- **WHEN** Dana chooses Robot, logs out and logs in again
- **THEN** Robot is Dana's picture

#### Scenario: No picture
- **WHEN** Dana has chosen Robot and then chooses none
- **THEN** the letter "D" is shown again

#### Scenario: Picture that cannot be chosen
- **WHEN** Dana has chosen Robot and a request for Dana asks for a picture that does not exist, or for an uploaded picture while Dana has none
- **THEN** the request is rejected, and Robot is still Dana's picture

#### Scenario: Bought picture
- **WHEN** Dana buys Bug and chooses it on the profile page
- **THEN** Bug is Dana's picture, as if it were chosen in the store

#### Scenario: Picture that was not bought
- **WHEN** a request for Dana asks for Radar, which Dana does not own, or for the secret picture that Dana has not unlocked
- **THEN** both get the same answer as for a picture that does not exist, and Dana's picture is unchanged

### Requirement: Profile page
The page SHALL show the picture in its frame, the full username, the displayed medal, the number of finished runs, the best score and the number of earned medals. Below them it SHALL show all medals with their rules, where medals that are not earned are grey and cannot be chosen, and Explorer shows its progress until it is earned. Below the medals it SHALL show the pictures and "Upload your own", and "Remove my upload" if there is one.

#### Scenario: Dana after one run
- **WHEN** Dana's only run is path A, A, C with score 90, and Dana opens the profile
- **THEN** it shows "Dana", "No medal displayed", 1 run, best score 90 and 6 / 9 medals
- **AND** Rapid response, Explorer with "Finish 10 different paths: 1 of 10" and "???" are grey

#### Scenario: No finished runs
- **WHEN** Omer has no finished run and opens the profile
- **THEN** it shows 0 runs, "–" as the best score and 0 / 9 medals, and every medal is grey

#### Scenario: Best score is zero
- **WHEN** a user's only run has score 0
- **THEN** the best score is shown as 0

#### Scenario: Page cannot be loaded
- **WHEN** the request for the profile, or a change on it, fails to reach the server
- **THEN** "Can't reach the server." is shown with "Try again", which loads the profile as it is now and does not repeat the change

#### Scenario: Something changed in another tab
- **WHEN** Dana removes the upload in one tab and chooses it in another tab that still shows it
- **THEN** the second tab shows the profile as it is now, without the upload

#### Scenario: Bought and secret pictures
- **WHEN** Dana owns Bug and Radar, has unlocked The boss, has an upload and opens the profile
- **THEN** after the eight ready-made pictures the page shows Bug, Radar, The boss and the uploaded picture
- **AND** no picture that Dana cannot choose is on the page

#### Scenario: Frame on the profile
- **WHEN** Dana uses Gold frame and opens the profile
- **THEN** the large picture at the top is shown inside Gold frame, and stays in it after Dana chooses another picture
