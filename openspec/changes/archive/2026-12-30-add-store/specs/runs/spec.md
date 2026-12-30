# Spec Delta

## MODIFIED Requirements

### Requirement: Leaderboard rows
Each row SHALL hold the username, score, rank, mode, story ID and title, the player's picture, frame and displayed medal, and whether it is the user who asks. A row SHALL NOT hold the path, run ID, user ID or lessons. Neither the leaderboard nor the profile SHALL load the content of uploaded pictures.

#### Scenario: Nothing that gives away a path
- **WHEN** Omer asks for the leaderboard and Dana's run with path A, A, C is on it
- **THEN** the answer holds no path, run ID, user ID or lesson

#### Scenario: Own row
- **WHEN** Dana asks for the leaderboard, and Dana and Omer are on it
- **THEN** only Dana's row is marked as the user who asks

#### Scenario: Live run and removed story
- **WHEN** a live run and a run of a story that no longer exists are on the leaderboard
- **THEN** the live run has no story ID and no title, and the other one has its story ID and no title

#### Scenario: Picture and medal
- **WHEN** Dana uses Robot and displays Good call, Omer uses neither, and Noa asks for the leaderboard
- **THEN** Dana's row holds the picture Robot and the medal Good call, and Omer's row holds no picture and no medal

#### Scenario: Uploaded picture
- **WHEN** Dana's picture is an upload and Omer asks for the leaderboard
- **THEN** Dana's row holds the random address of the picture, and not the picture itself

#### Scenario: Frame
- **WHEN** Dana uses Gold frame, Omer uses none, and Noa asks for the leaderboard
- **THEN** Dana's row holds Gold frame, and Omer's row holds no frame
- **AND** no row holds a balance, a purchase or a list of items

#### Scenario: Number of queries
- **WHEN** the leaderboard holds 2 players and later 20, most of them with a picture, a frame and a medal
- **THEN** the server sends the same number of queries to the database both times

### Requirement: Leaderboard page
The browser SHALL show the leaderboard with the first three places large and the others as rows. Each player SHALL have a place from 1 to 20, a rank, score, username, mode and story title, with the picture or the first letter of the username, its frame, and the displayed medal if there is one. As in "My runs", the page SHALL show the story ID if the title is missing, and "Live incident" for a live run. The player's own row SHALL have the word "You". Screen readers SHALL read the places in order.

#### Scenario: Six players
- **WHEN** six players are on the leaderboard and Dana, in place 3, opens the page
- **THEN** places 1, 2 and 3 are large, with place 1 in the middle, and places 4, 5 and 6 are rows below them
- **AND** Dana's place has the word "You", and no other place has it

#### Scenario: One, two or three players
- **WHEN** one, two or three players are on the leaderboard
- **THEN** place 1 is in the middle, place 2 on its left and place 3 on its right, and no empty box or row is shown

#### Scenario: Screen reader
- **WHEN** a screen reader reads the page
- **THEN** it reads place 1 first, then 2, then 3 and then the rows

#### Scenario: Empty leaderboard
- **WHEN** nobody has finished a run and Dana opens the page
- **THEN** it says "No finished runs yet. Finish one and take first place."

#### Scenario: Leaderboard cannot be loaded
- **WHEN** the request for the leaderboard fails
- **THEN** "Can't reach the server." is shown with "Try again", which loads the leaderboard again

#### Scenario: Phone
- **WHEN** the page is open on a screen 360 pixels wide, and a player with a 20-character username is in the first three places
- **THEN** every part of each place is visible and the page does not scroll sideways

#### Scenario: Pictures and medals
- **WHEN** Dana in place 1 and Omer in place 5 each have a picture and a displayed medal, and Noa in place 2 has neither
- **THEN** the pictures and medals of Dana and Omer are shown beside their names, and Noa has the letter "N" and no medal
- **AND** a screen reader reads each picture and medal by its name

#### Scenario: Pictures and medals on a phone
- **WHEN** a player with a 20-character username, a picture and a medal is in place 2 and another one in place 5, on a screen 360 pixels wide
- **THEN** every part of both places is visible and the page does not scroll sideways

#### Scenario: Frames
- **WHEN** Dana in place 1 uses Gold frame and Omer in place 5 uses Neon frame around the letter "O"
- **THEN** both frames are shown in full, on a computer and on a screen 360 pixels wide
- **AND** a screen reader reads each frame by its name
