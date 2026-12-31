# profile Specification

## Purpose
Let players earn medals from their finished runs, display one of them, and choose or upload a picture that others see on the leaderboard.

## Requirements

### Requirement: Medal rules
The system SHALL have these medals, earned by finished runs: First response (any run), Good call (rank A or S), Perfect command (rank S), Always online (uptime 95 or more), Evidence keeper (evidence 95 or more), Locked down (exposure 0), Rapid response (speed 90 or more), Explorer (10 different paths of offline stories), Casebook (all three offline stories), and the secret medal You're fired (rank C). Meters are the final ones, and exposure is the raw meter. One run MAY earn several medals.

#### Scenario: First response
- **WHEN** Dana has no finished run, and then finishes one with any result
- **THEN** First response is not earned before it, and is earned after it

#### Scenario: Ranks
- **WHEN** four users each finish one run, with scores 90 (rank S), 89 (rank A), 74 (rank B) and 59 (rank C)
- **THEN** the first has Good call and Perfect command, the second has Good call only, the third has neither, and the fourth has You're fired
- **AND** none of the first three has You're fired

#### Scenario: Lowest scores of the ranks
- **WHEN** two users each finish one run, with scores 75 (rank A) and 60 (rank B)
- **THEN** the first has Good call, and the second has neither Good call nor You're fired

#### Scenario: Uptime border
- **WHEN** one run ends with uptime 94 and another user's run with uptime 95
- **THEN** only the run with 95 earns Always online

#### Scenario: Evidence border
- **WHEN** one run ends with evidence 94 and another user's run with evidence 95
- **THEN** only the run with 95 earns Evidence keeper

#### Scenario: Exposure border
- **WHEN** one run ends with exposure 1 and another user's run with exposure 0
- **THEN** only the run with 0 earns Locked down

#### Scenario: Speed border
- **WHEN** one run ends with speed 89 and another user's run with speed 90
- **THEN** only the run with 90 earns Rapid response

#### Scenario: Several medals in one run
- **WHEN** Dana's first run is `cicd-token-leak` with path A, A, C, which ends with uptime 95, exposure 0, evidence 95, speed 70 and rank S
- **THEN** it earns First response, Good call, Perfect command, Always online, Evidence keeper and Locked down, and not Rapid response

### Requirement: Explorer counts different paths
For Explorer, the system SHALL count each pair of an offline story and a path once. Live runs SHALL NOT count. Runs of a story that no longer exists SHALL still count.

#### Scenario: Path border
- **WHEN** Dana has finished 9 different paths of `cicd-token-leak`, and then finishes a 10th
- **THEN** Explorer shows 9 of 10 and is not earned before it, and is earned after it

#### Scenario: Repeated path
- **WHEN** Dana has finished 9 different paths and finishes one of them again
- **THEN** Explorer still shows 9 of 10

#### Scenario: Same letters in two stories
- **WHEN** Dana finishes path A, A, C in two different offline stories
- **THEN** they count as two paths

#### Scenario: Live run
- **WHEN** Dana finishes a live run with rank S
- **THEN** it does not count for Explorer
- **AND** it earns Good call and Perfect command

### Requirement: Casebook counts offline stories
Casebook SHALL be earned by finishing `cicd-token-leak`, `mailbox-takeover` and `ransomware-clinic` at least once each, with any path and rank. Each story SHALL count once, and live runs SHALL NOT count. A story that is added later SHALL NOT change this rule. Its rule text SHALL be "Finish all three offline stories", and its place SHALL be after Explorer and before the secret medal.

#### Scenario: Two stories
- **WHEN** Dana has finished `cicd-token-leak` and `mailbox-takeover`, and asks for the profile
- **THEN** Casebook is not earned and shows 2 of 3

#### Scenario: All three stories
- **WHEN** Dana then finishes `ransomware-clinic` with rank C
- **THEN** that run earns Casebook, and its debrief shows "Medal earned" with Casebook

#### Scenario: Repeated story
- **WHEN** Omer finishes `cicd-token-leak` twice, on two different paths, and `mailbox-takeover` once
- **THEN** Casebook shows 2 of 3

#### Scenario: Live run
- **WHEN** Dana has finished two of the three stories and then finishes a live run
- **THEN** Casebook still shows 2 of 3

#### Scenario: Old runs
- **WHEN** Dana finished `cicd-token-leak` and `mailbox-takeover` before Casebook existed, and finishes `ransomware-clinic` after it
- **THEN** Casebook is earned by the run of `ransomware-clinic`

#### Scenario: Story added later
- **WHEN** Dana has earned Casebook and a fourth offline story is added
- **THEN** Casebook is still earned, by the same run

#### Scenario: Place on the profile page
- **WHEN** Omer, who has not earned the secret medal, asks for the profile
- **THEN** it holds ten medals: Explorer is the eighth, Casebook the ninth, and "???" the last

### Requirement: Medals come from saved runs
Code SHALL work out a user's medals from that user's saved runs only, each time they are needed. The AI SHALL NOT award a medal. A medal SHALL be earned once, by the earliest finished run that completes its rule, and later runs SHALL NOT change that.

#### Scenario: Runs from before the medals existed
- **WHEN** Dana finished a run with rank S before this feature was released, and opens the profile after it
- **THEN** Perfect command is earned

#### Scenario: Earned twice
- **WHEN** Dana finishes two runs with rank S
- **THEN** Perfect command is listed once and belongs to the first of them

#### Scenario: Run in progress
- **WHEN** Dana's only run is at Turn 3
- **THEN** no medal is earned

#### Scenario: Another user's runs
- **WHEN** Omer has finished no run and Dana has earned six medals
- **THEN** Omer has no medal

### Requirement: Secret medal
The API SHALL send the secret medal with its name and rule only to a user who has earned it. To every other user it SHALL send only "???" and "A secret. Find it yourself.", also when another player displays it. A try to display it before it is earned SHALL get the same answer as a medal that does not exist.

#### Scenario: Not earned
- **WHEN** Dana has no run with rank C and asks for the profile
- **THEN** the last medal is "???" with "A secret. Find it yourself."
- **AND** "You're fired" and its rule appear nowhere in the answer

#### Scenario: Earned
- **WHEN** Dana finishes `cicd-token-leak` with path A, B, B, which gives rank C, and asks for the profile
- **THEN** the last medal is "You're fired" with "Finish with rank C"

#### Scenario: Displayed by another player
- **WHEN** Dana displays You're fired, Omer has not earned it, and both open the leaderboard
- **THEN** Omer gets "???" as Dana's medal, and Dana gets "You're fired"

#### Scenario: Guessing
- **WHEN** Omer, who has not earned it, tries to display the secret medal, and then a medal that does not exist
- **THEN** both answers are the same

#### Scenario: Just earned
- **WHEN** Dana finishes the first run with rank C, and Omer finishes a first run with rank B
- **THEN** Dana's answer holds the name, the rule and a neutral effect name for the animation
- **AND** Omer's answer holds none of them

#### Scenario: Page files
- **WHEN** every page, script, style and drawing that the server gives to any visitor is searched
- **THEN** none holds the name or the rule of the secret medal, also not in a comment, a stamp, a class or a name in the code

### Requirement: Medal earned in the debrief
The result of a finished run SHALL hold the medals that this run was the first to earn, in the order of the profile page. The debrief and an opened saved run SHALL show "Medal earned" with the name of each, and nothing if there are none.

#### Scenario: Refresh
- **WHEN** Dana's first run is `cicd-token-leak` with path A, B, B, which ends with uptime 100 and rank C, and Dana refreshes the debrief, also after a server restart
- **THEN** "Medal earned" is shown with First response, Always online and You're fired each time

#### Scenario: Same result again
- **WHEN** Dana finishes path A, B, B a second time
- **THEN** its debrief shows no "Medal earned"
- **AND** the first run still shows its three medals when it is opened from "My runs"

#### Scenario: Screen reader
- **WHEN** the debrief of that first run appears
- **THEN** the status line also says "Medal earned: First response, Always online, You're fired."

### Requirement: Displayed medal
A user SHALL be able to display one earned medal, or none, and SHALL start with none. The server SHALL reject a medal that the user has not earned and leave the displayed medal unchanged.

#### Scenario: Display and change
- **WHEN** Dana has earned First response and Good call, displays First response and then Good call
- **THEN** only Good call is displayed

#### Scenario: None
- **WHEN** Dana displays Good call and then chooses none
- **THEN** no medal is displayed

#### Scenario: Not earned
- **WHEN** Dana displays Good call and a request for Dana asks to display Rapid response, which Dana has not earned
- **THEN** the request is rejected, and Good call is still displayed

#### Scenario: Earned by another user
- **WHEN** Dana has earned Good call, Omer has not, and Omer asks to display it
- **THEN** the request is rejected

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

### Requirement: Preparing an upload in the browser
The browser SHALL accept a PNG, JPEG or WebP file of up to 10 MB (10,485,760 bytes). It SHALL cut the largest centered square out of the picture, scale it to 256 by 256 pixels and send only that. For any other file it SHALL say what is wrong and send no picture.

#### Scenario: Wide photo
- **WHEN** Dana uploads a photo of 3000 by 1000 pixels
- **THEN** the picture is the middle 1000 by 1000 pixels, scaled to 256 by 256

#### Scenario: Photo from a phone
- **WHEN** Dana uploads a JPEG that is stored on its side with a note about its rotation
- **THEN** the picture is upright
- **AND** the sent file holds none of the photo's other notes, such as its location

#### Scenario: File too large
- **WHEN** Dana chooses a file of 10,485,761 bytes
- **THEN** "This file is larger than 10 MB. Choose a smaller one." is shown, and nothing is uploaded
- **AND** a file of 10,485,760 bytes is accepted

#### Scenario: Other kind of file
- **WHEN** Dana chooses a GIF or an SVG file
- **THEN** "Choose a PNG, JPEG or WebP picture." is shown, and nothing is uploaded

#### Scenario: Damaged file
- **WHEN** Dana chooses a text file that was renamed to `me.png`
- **THEN** "This picture can't be read. Choose another one." is shown, and nothing is uploaded

### Requirement: Checking an upload on the server
The server SHALL accept an uploaded picture only if it is at most 300 KB (307,200 bytes) and its first bytes are those of a PNG, JPEG or WebP file, whatever type the request claims. It SHALL NOT check what the picture shows. The size SHALL be checked before the login. A rejected upload SHALL leave the user's picture unchanged, and the profile page SHALL say why it was rejected.

#### Scenario: Size border
- **WHEN** Dana sends a JPEG of 307,201 bytes, and then one of 307,200 bytes
- **THEN** the first is rejected as too large, and the second is accepted

#### Scenario: Claimed type is wrong
- **WHEN** Dana sends an HTML or SVG file that is declared as `image/png`
- **THEN** it is rejected as an unsupported type

#### Scenario: Type comes from the bytes
- **WHEN** Dana sends a PNG file that is declared as `image/jpeg`
- **THEN** it is accepted, and is later served as `image/png`

#### Scenario: Empty upload
- **WHEN** Dana sends an empty upload
- **THEN** it is rejected as an unsupported type

#### Scenario: Upload without login
- **WHEN** a visitor who is not logged in sends a picture of 307,200 bytes, and then one of 307,201 bytes
- **THEN** the first is rejected as not logged in, and the second as too large

#### Scenario: Message for a picture that is too large
- **WHEN** the server rejects Dana's upload as too large
- **THEN** the profile page shows "This picture is too large. Choose a smaller one." and the old picture

#### Scenario: Message for another file
- **WHEN** the server rejects Dana's upload as an unsupported type
- **THEN** the profile page shows "The server did not accept this picture. Choose another one." and the old picture

### Requirement: Replacing and removing an upload
Each user SHALL have at most one uploaded picture. An accepted upload SHALL replace the last one and become the user's picture at once. Choosing another picture SHALL keep the upload. Removing the upload SHALL delete it, and if it was the user's picture, the user SHALL have none. An uploaded picture SHALL survive a server restart.

#### Scenario: Second upload
- **WHEN** Dana uploads a picture and then another one
- **THEN** the second is Dana's picture, and the first is no longer stored

#### Scenario: Two uploads at the same moment
- **WHEN** two uploads of Dana arrive at the same moment
- **THEN** both are answered without a server error, and exactly one of them is stored

#### Scenario: Other choice and back
- **WHEN** Dana uploads a picture, chooses Robot and then chooses the upload again
- **THEN** the uploaded picture is shown, without a new upload

#### Scenario: Removing the picture in use
- **WHEN** Dana's uploaded picture is in use and Dana removes it
- **THEN** the letter "D" is shown, and the file is no longer stored

#### Scenario: Removing a picture that is not in use
- **WHEN** Dana has uploaded a picture, uses Robot and removes the upload
- **THEN** Robot is still Dana's picture

### Requirement: Address of an uploaded picture
The server SHALL serve an uploaded picture without a login at a random address that cannot be guessed and holds nothing about the user. Each upload SHALL get a new address, and the old one SHALL stop working. The answer SHALL carry the type recognized from the bytes, forbid the browser to guess another type, and forbid storing the picture in a cache.

#### Scenario: Serving
- **WHEN** a browser asks for the address of Dana's uploaded JPEG
- **THEN** the answer is exactly the uploaded bytes with the type `image/jpeg`, and with `nosniff` and `no-store`

#### Scenario: Old address
- **WHEN** Dana uploads a new picture or removes the upload, and someone opens the last address
- **THEN** the answer is not found, the same as for an address that never existed

#### Scenario: Security header of the page
- **WHEN** a browser requests the game page
- **THEN** its Content-Security-Policy is the same as before this feature

### Requirement: Own profile only
The profile, and every change to it, SHALL need a login and SHALL reach only the user who is logged in.

#### Scenario: Without login
- **WHEN** a visitor who is not logged in asks for the profile, chooses a medal or a picture, or removes an upload
- **THEN** each request is rejected as not logged in

#### Scenario: Dana and Omer
- **WHEN** Dana changes medal and picture, uploads a picture and removes it
- **THEN** Omer's medal, picture and upload are unchanged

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

### Requirement: Choosing on the profile page
One press on an earned medal or a picture SHALL choose it, and a press on the chosen one SHALL choose none. The page, the menu badge and the status line SHALL show the change after the server has accepted it. The focus SHALL stay on what was pressed, and the page SHALL NOT jump. The chosen medal and picture SHALL each be marked with a sign, not only with color, and as pressed for screen readers.

#### Scenario: Choosing a picture
- **WHEN** Dana scrolls to the pictures and presses Robot
- **THEN** Robot has a check mark and keeps the focus, the page stays where it was, and the menu badge shows Robot

#### Scenario: Pressing the chosen medal
- **WHEN** Good call is displayed and Dana presses it
- **THEN** no medal has a check mark, and the page says "No medal displayed"

#### Scenario: Double click
- **WHEN** Dana double-clicks Robot
- **THEN** one request is sent, and Robot is chosen

### Requirement: Names and phone size
Every medal and every picture SHALL have a name for screen readers wherever it is shown. A medal that is not earned SHALL say so. The uploaded picture SHALL be named "Uploaded picture". On a screen 360 pixels wide, every part of the profile page SHALL be visible without sideways scrolling, and every button SHALL be at least 44 by 44 pixels.

#### Scenario: Screen reader on the profile page
- **WHEN** a screen reader reads the page of Dana, who displays Good call and uses Robot
- **THEN** Good call and Robot are read as pressed, Rapid response is read with "Not earned", and each picture is read by its name

#### Scenario: Keyboard
- **WHEN** Dana moves through the page with the Tab key
- **THEN** every earned medal, every picture and "Upload your own" can be reached and used, with a visible focus

#### Scenario: Phone
- **WHEN** a user with a 20-character username opens the profile on a screen 360 pixels wide
- **THEN** the full username is visible, and the page does not scroll sideways

### Requirement: Picture that cannot be loaded
If a picture cannot be loaded, the browser SHALL show the first letter of the username in its place. The menu badge SHALL show the user's picture right after a login and after a refresh.

#### Scenario: Upload replaced on another device
- **WHEN** Dana is logged in on two devices, uploads a new picture on one and refreshes "My runs" on the other
- **THEN** the other device shows the letter "D" in the badge, not a broken picture
- **AND** it shows the new picture once Dana opens the profile there

#### Scenario: Right after login
- **WHEN** Dana, whose picture is Robot, logs in
- **THEN** the first screen already shows Robot in the menu badge
