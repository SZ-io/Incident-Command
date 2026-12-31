# store Specification

## Purpose
Let players earn points from their finished runs, spend them on pictures and frames that others see, and unlock two secrets that are not for sale.

## Requirements

### Requirement: Points of a run
A finished live run SHALL earn its score in points. A finished offline run SHALL earn only what its score adds to the user's best earlier score in the same story, and 0 if it adds nothing. Code SHALL compute the points, and the AI SHALL NOT decide them.

#### Scenario: Better and worse runs of one story
- **WHEN** Dana finishes `cicd-token-leak` with scores 58, 83, 70 and 90, in this order
- **THEN** the runs earn 58, 25, 0 and 7 points, 90 in total

#### Scenario: Same path again
- **WHEN** Dana finishes `cicd-token-leak` twice with path A, A, C and score 90
- **THEN** the first run earns 90 points and the second earns 0

#### Scenario: Equal score on another path
- **WHEN** Dana has 90 in a story from path A, A, C and finishes it with 90 on path C, B, A
- **THEN** the second run earns 0 points

#### Scenario: Two stories
- **WHEN** Dana's best score is 90 in one story, and Dana finishes another story for the first time with 60
- **THEN** that run earns 60 points

#### Scenario: Live runs
- **WHEN** Dana finishes two live runs, with scores 70 and 65
- **THEN** they earn 70 and 65 points

#### Scenario: Score zero
- **WHEN** the first finished run of a user has score 0
- **THEN** it earns 0 points

### Requirement: Balance
The balance SHALL be the points of all finished runs of the user minus the prices the user paid. It SHALL be worked out from the saved runs and purchases, and SHALL NOT be stored. Runs from before the store existed SHALL count, and so SHALL runs of a story that was removed later.

#### Scenario: Older runs
- **WHEN** Dana's only finished run was saved before the store existed, with score 90
- **THEN** Dana's balance is 90

#### Scenario: After a purchase
- **WHEN** Dana has earned 170 points and buys Bug for 40
- **THEN** the balance is 130, also after a new login and after a restart of the server

#### Scenario: New user
- **WHEN** Omer has no finished run
- **THEN** Omer's balance is 0

#### Scenario: Price changed later
- **WHEN** Dana bought Bug for 40 and the price of Bug is changed to 50
- **THEN** Dana's balance does not change

### Requirement: Items for sale
The store SHALL sell 12 pictures: Night coffee 20, Terminal 30, Bug 40, Phishing 40, Stolen key 60, Firewall 60, Siren 80, Radar 90, Shield 120, Malware 120, Server on fire 200 and Rubber duck 250. It SHALL sell four frames: Neon frame 50, Gold frame 150, Red alert frame 100 and Glitch frame 200. The price SHALL come from the server, and a purchase request SHALL NOT be able to name one.

#### Scenario: The list
- **WHEN** Dana opens the store
- **THEN** it holds these 16 items, in this order and with these prices

#### Scenario: Price in the request
- **WHEN** a purchase request for Rubber duck also holds a price of 1
- **THEN** it is rejected as not valid, and nothing is bought

### Requirement: Buying an item
A logged-in user SHALL be able to buy an item for sale if the balance is at least its price. The purchase SHALL be saved with the user, the item, the price paid and the time in UTC. A user SHALL own an item at most once. There SHALL be no refunds. A rejected purchase SHALL change nothing.

#### Scenario: Balance equal to the price
- **WHEN** Dana's balance is 90 and Dana buys Radar for 90
- **THEN** Dana owns Radar and the balance is 0

#### Scenario: One point missing
- **WHEN** Dana's balance is 89 and Dana asks to buy Radar for 90
- **THEN** the request is rejected for not enough points, and the balance is still 89

#### Scenario: Already owned
- **WHEN** Dana owns Bug, has 130 points and asks to buy Bug again
- **THEN** the request is rejected as already owned, and the balance is still 130

#### Scenario: Unknown item
- **WHEN** a request asks to buy an item that does not exist, or one of the two secrets
- **THEN** both get the same answer, that there is no such item

### Requirement: Purchases at the same moment
Purchases of one user SHALL count one after the other, on Postgres and on SQLite. The balance SHALL never become negative, an item SHALL never be charged twice, and a purchase SHALL be either saved in full or not at all.

#### Scenario: Two items, points for one
- **WHEN** Dana's balance is 90, and Stolen key for 60 and Firewall for 60 are bought at the same moment
- **THEN** one is bought and the other is rejected for not enough points
- **AND** the balance is 30

#### Scenario: Two items, points for both
- **WHEN** Dana's balance is 80, and Bug for 40 and Phishing for 40 are bought at the same moment
- **THEN** both are bought and the balance is 0

#### Scenario: Same request twice
- **WHEN** Dana's balance is 90, and the request to buy Bug arrives twice at the same moment
- **THEN** one is accepted and the other is rejected as already owned
- **AND** the balance is 50

#### Scenario: Database fails during a purchase
- **WHEN** the database fails before the purchase is saved
- **THEN** the request is answered with an error, Dana does not own the item, and the balance is unchanged

#### Scenario: Two users
- **WHEN** Dana and Omer each have 90 points and buy Radar at the same moment
- **THEN** both own Radar, and each has a balance of 0

### Requirement: Own store only
The store, every purchase and every choice in it SHALL need a login and SHALL reach only the user who is logged in.

#### Scenario: Without login
- **WHEN** a visitor who is not logged in asks for the store, buys an item, or chooses a picture or a frame
- **THEN** each request is rejected as not logged in

#### Scenario: Dana and Omer
- **WHEN** Dana buys Neon frame and uses it
- **THEN** Omer's balance, items, picture and frame are unchanged

### Requirement: Using a frame
A user SHALL be able to use one frame or none, and only a bought frame or an unlocked secret one. The frame SHALL go around whatever stands for the user: a ready-made picture, a bought picture, an upload or the first letter. The picture and the frame SHALL be chosen independently.

#### Scenario: Frame around the letter
- **WHEN** Dana, who has no picture, buys Gold frame and uses it
- **THEN** the letter "D" is shown inside Gold frame

#### Scenario: Another picture
- **WHEN** Dana uses Gold frame and then chooses an uploaded picture
- **THEN** the uploaded picture is shown inside Gold frame

#### Scenario: One frame at a time
- **WHEN** Dana uses Gold frame and then uses Neon frame
- **THEN** only Neon frame is in use, and Dana still owns both

#### Scenario: No frame
- **WHEN** Dana uses Gold frame and presses "✓ In use" on it in the store
- **THEN** no frame is shown

#### Scenario: Frame that is not owned
- **WHEN** a request for Dana asks to use Glitch frame, which Dana does not own, a frame that does not exist or the secret frame that Dana has not unlocked
- **THEN** all three get the same answer, that Dana cannot use this frame, and Dana's frame is unchanged

### Requirement: Secret picture
The secret picture The boss SHALL be unlocked by three different finished runs with rank C. Offline runs SHALL be different if the story or the path is different. Every live run with rank C SHALL count as different.

#### Scenario: Two and three paths
- **WHEN** Dana finishes `cicd-token-leak` with rank C on the paths A, B, B and B, A, B, and then on C, C, C
- **THEN** The boss is locked after the second run and unlocked by the third

#### Scenario: Repeated path
- **WHEN** Dana finishes `cicd-token-leak` three times with path A, B, B and rank C
- **THEN** The boss is still locked

#### Scenario: Another rank
- **WHEN** Dana has two different rank C runs and finishes a third path with score 60 and rank B
- **THEN** The boss is still locked

#### Scenario: Live runs
- **WHEN** Dana finishes one offline run and two live runs, all with rank C and the same letters
- **THEN** The boss is unlocked by the third run

#### Scenario: Same letters in two stories
- **WHEN** Dana finishes two stories with path A, B, B and rank C, and then one of them with rank C on another path
- **THEN** The boss is unlocked by the third run

### Requirement: Secret frame
The secret frame Legend frame SHALL be unlocked once the user has earned these nine medals: First response, Good call, Perfect command, Always online, Evidence keeper, Locked down, Rapid response, Explorer and You're fired. A medal that is added later SHALL NOT change this rule. Its rule text SHALL be "Earn the nine original medals".

#### Scenario: Eight and nine medals
- **WHEN** Dana has earned eight of the nine medals, and then finishes a run that earns the ninth
- **THEN** Legend frame is locked before that run and unlocked by it

#### Scenario: New medal
- **WHEN** a tenth medal is added to the game and Dana has the nine but not the tenth
- **THEN** Legend frame is still unlocked for Dana

#### Scenario: Casebook does not count
- **WHEN** Dana has earned Casebook and eight of the nine original medals
- **THEN** Legend frame is still locked

#### Scenario: Unlocked before Casebook existed
- **WHEN** Dana had unlocked Legend frame before Casebook was added, and has not earned Casebook
- **THEN** Legend frame is still unlocked, and Dana can still use it

#### Scenario: Text of the unlocked frame
- **WHEN** Dana has unlocked Legend frame and opens the store
- **THEN** its card shows "Legend frame" and "Earn the nine original medals"

### Requirement: Secrets come from saved runs
Both secrets SHALL be worked out from the user's saved runs and SHALL NOT be stored, for sale or awarded by the AI. An unlocked secret SHALL be used like an owned item and SHALL cost nothing.

#### Scenario: Older runs
- **WHEN** Dana's three different rank C runs were saved before the store existed
- **THEN** The boss is unlocked when Dana first opens the store

#### Scenario: Balance
- **WHEN** Dana unlocks The boss with a run that earns 0 points
- **THEN** Dana can use The boss, and the balance is unchanged

### Requirement: Locked secret
For a secret that the user has not unlocked, the server SHALL send only "???" and whether it is a picture or a frame. It SHALL NOT send the name, the rule or the drawing.

#### Scenario: Both locked
- **WHEN** Omer, who has unlocked nothing, asks for the store, the profile and a finished run
- **THEN** no answer holds the name, the rule or the address of the drawing of either secret
- **AND** the store holds one secret picture and one secret frame, both named "???"

#### Scenario: One unlocked
- **WHEN** Dana has unlocked The boss but not Legend frame, and asks for the store
- **THEN** it holds The boss with its rule "Get fired in 3 different ways" and its drawing, and "???" for the frame

#### Scenario: Just unlocked
- **WHEN** Dana's third different run with rank C unlocks The boss
- **THEN** the answer to its last choice holds the name, the rule, the drawing and a neutral effect name
- **AND** the answers of Dana's first two runs held none of them

#### Scenario: Page files
- **WHEN** every page, script, style and drawing that the server gives to any visitor is searched
- **THEN** none holds the name or the rule of either secret, also not in a comment, a class or a name in the code

### Requirement: Secret used by another player
When a player uses a secret picture or frame, everybody SHALL see it. Its name SHALL stay "???" for a user who has not unlocked it, also for screen readers.

#### Scenario: Omer has not unlocked it
- **WHEN** Dana uses The boss and Legend frame, and Omer, who has unlocked neither, opens the leaderboard
- **THEN** Omer sees the picture and the frame, both named "???", and the answer holds neither name

#### Scenario: Noa has unlocked one
- **WHEN** Dana uses The boss and Legend frame, and Noa, who has unlocked only The boss, opens the leaderboard
- **THEN** the picture is named "The boss" and the frame is named "???"

### Requirement: Store page
The page SHALL show the balance with the text "A live run earns its score in points. An offline story pays only when you beat your best score in it.", then the pictures, then the frames around the user's own picture or letter, and at the bottom the two secrets under "Not for sale". A locked secret SHALL be shown as a question mark with "???" and "Secret picture" or "Secret frame".

#### Scenario: Dana's store
- **WHEN** Dana has earned 170 points, owns Bug and uses it, and opens the store
- **THEN** the balance is 130, the frames are shown around Bug, and both secrets are shown as "???"
- **AND** the text beside the balance is "A live run earns its score in points. An offline story pays only when you beat your best score in it."

#### Scenario: Unlocked secret on the page
- **WHEN** Dana has unlocked The boss and opens the store
- **THEN** its card at the bottom of the page shows the drawing, "The boss", "Get fired in 3 different ways" and "Use"

#### Scenario: Store cannot be loaded
- **WHEN** the request for the store fails
- **THEN** "Can't reach the server." is shown with "Try again", which loads the store

### Requirement: State of an item on the page
Each card SHALL show in words or with a symbol, not only with color, whether the item is owned, in use, for sale or too expensive. An item that is too expensive SHALL have a disabled button and say how many points are missing.

#### Scenario: Four states
- **WHEN** Dana has 130 points, owns Bug and Radar and uses Bug
- **THEN** Bug shows "✓ In use", Radar shows "Use", and Shield shows its price of 120
- **AND** Rubber duck, which costs 250, shows "120 points missing" and its button is disabled

#### Scenario: One point missing on the page
- **WHEN** Dana's balance is 89
- **THEN** Radar for 90 says "1 point missing", and Siren for 80 can be bought

### Requirement: Two presses to buy
The first press on a price SHALL only change the button to "Buy for N?" and send nothing. A second press on it SHALL send one purchase. A press anywhere else or the Escape key SHALL bring the price back. A double click, or holding a key down, SHALL count as the first press only.

#### Scenario: Buying
- **WHEN** Dana presses the price of Bug, sees "Buy for 40?" and presses it again
- **THEN** one request is sent, Bug shows "Use", the new balance is shown, and the status line says "You bought Bug. 90 points left." if 90 are left

#### Scenario: Changing one's mind
- **WHEN** Dana presses the price of Bug and then the price of Phishing
- **THEN** Bug shows its price again, Phishing shows "Buy for 40?", and nothing was sent

#### Scenario: Double click on a price
- **WHEN** Dana double-clicks the price of Bug
- **THEN** the button shows "Buy for 40?" and nothing was sent

#### Scenario: Holding Enter on a price
- **WHEN** Dana moves to the price of Bug with the keyboard and holds the Enter key down
- **THEN** the button shows "Buy for 40?" and nothing was sent until Dana lets go and presses again

#### Scenario: Double click on the second press
- **WHEN** Dana double-clicks "Buy for 40?"
- **THEN** one request is sent

### Requirement: Using an item on the store page
One press on "Use" SHALL put an owned picture or frame, or an unlocked secret, in use. A press on "✓ In use" SHALL use no frame if it is a frame, and SHALL change nothing if it is a picture. The page and the menu badge SHALL show the change after the server has accepted it. The focus SHALL stay on what was pressed, and the page SHALL NOT jump.

#### Scenario: Using a bought picture
- **WHEN** Dana presses "Use" on Radar
- **THEN** Radar shows "✓ In use" and keeps the focus, the menu badge shows Radar, and the frames on the page are shown around Radar

#### Scenario: Pressing the picture in use
- **WHEN** Dana presses "✓ In use" on Radar
- **THEN** Radar stays Dana's picture and nothing is sent. On the profile page Dana can choose no picture

#### Scenario: Pressing the frame in use
- **WHEN** Dana presses "✓ In use" on Neon frame
- **THEN** no frame is in use, and the badge shows Radar without a frame

### Requirement: Purchase that did not go through
After a purchase that was rejected or got no answer, the page SHALL load the store as it is now and say what happened above it. It SHALL NOT send the purchase again by itself. If the store cannot be loaded either, "Can't reach the server. Your purchase may not have been counted." SHALL be shown with "Try again", which only loads the store.

#### Scenario: Not enough points because of another tab
- **WHEN** Dana spends points in one tab and buys Radar in another tab that still shows the old balance
- **THEN** the second tab shows the balance of now and "Not enough points for Radar: 30 points missing.", if 30 are missing

#### Scenario: Already bought in another tab
- **WHEN** Dana buys Bug in one tab and then again in another tab that still shows its price
- **THEN** the second tab says "You already own Bug.", and Bug was paid for once

#### Scenario: Lost reply, purchase saved
- **WHEN** the server saves the purchase of Bug and the reply is lost
- **THEN** the page loads the store and says "The server did not answer in time, but you own Bug."
- **AND** Bug was paid for once

#### Scenario: Lost reply, purchase not saved
- **WHEN** the request to buy Bug never reaches the server, which answers again a moment later
- **THEN** the page loads the store and says "The server did not answer in time. You do not own Bug yet. Check before you buy again."
- **AND** nothing is sent again until Dana presses twice

#### Scenario: Server is down
- **WHEN** the server stops and Dana buys Bug
- **THEN** "Can't reach the server. Your purchase may not have been counted." is shown, and "Try again" loads the store without buying anything

### Requirement: Store names and phone size
Every item SHALL have a name for screen readers, and every button SHALL say which item it is for and what it does. On a screen 360 pixels wide every part of the store SHALL be visible without sideways scrolling, and every button SHALL be at least 44 by 44 pixels.

#### Scenario: Screen reader in the store
- **WHEN** a screen reader reads the buttons of Dana's store
- **THEN** it reads the price of Shield as "Buy Shield for 120 points", and Bug as "Use Bug", pressed

#### Scenario: Keyboard in the store
- **WHEN** Dana moves through the page with the Tab key
- **THEN** every button that is not disabled can be reached and used, with a visible focus

#### Scenario: Phone
- **WHEN** Dana opens the store on a screen 360 pixels wide
- **THEN** the cards stand in two columns, and the page does not scroll sideways

### Requirement: Frames are never cut off
No frame, including the glow of Legend frame, SHALL be cut off or cover the text beside it, in the menu, in the store, on the profile and on the leaderboard, at any width from 360 pixels. A frame SHALL have a name for screen readers wherever it is shown around a player's picture.

#### Scenario: Legend frame on a phone
- **WHEN** a player with a 20-character username uses Legend frame, and is seen in the menu, on the profile, in the first three places and in a row of the leaderboard, on a screen 360 pixels wide
- **THEN** the whole glow is visible in each place and touches no text, and the menu stays in one line

#### Scenario: Name of a frame
- **WHEN** a screen reader reads the badge of Dana, who uses Bug and Gold frame
- **THEN** it reads "Picture: Bug" and "Frame: Gold frame"
