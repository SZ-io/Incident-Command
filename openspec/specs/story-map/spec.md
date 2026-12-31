# story-map Specification

## Purpose
Show each player which endings of the offline stories they have found, and that there are more, without giving away anything about the paths they have not played.

## Requirements

### Requirement: Map from saved runs
The system SHALL give a logged-in user one map with every offline story, in the order of the story list. It SHALL be worked out from that user's finished offline runs each time, and SHALL NOT be stored. An ending is found when a finished run has its path. A situation is reached when a finished run passed through it.

#### Scenario: Two runs
- **WHEN** Dana has finished `cicd-token-leak` with path A, A, C (score 90, rank S) and `mailbox-takeover` with path B, A, A (score 74, rank C), and asks for the map
- **THEN** the first story has the situations A and A, A and one ending, A, A, C with 90 and S
- **AND** the second has the situations B and B, A and one ending, B, A, A with 74 and C, and the third has none

#### Scenario: No runs
- **WHEN** Omer has no finished run and asks for the map
- **THEN** the map holds the ID and title of all three stories, with no situations and no endings

#### Scenario: Same path twice
- **WHEN** Dana finishes path A, A, C of `cicd-token-leak` twice
- **THEN** the map holds that ending once

#### Scenario: Two endings of one situation
- **WHEN** Dana has finished paths A, B, A and A, B, B of `cicd-token-leak`
- **THEN** the map holds two endings, and the situations A and A, B once each

#### Scenario: Run in progress
- **WHEN** Dana's only run is at Turn 3
- **THEN** the map holds no situations and no endings

### Requirement: Score and rank of an ending
A found ending SHALL have the score and rank of the saved run, so a rank that was lowered because of money stays lowered. If a path was finished more than once with different results, the newest run SHALL count.

#### Scenario: Money is lost
- **WHEN** Dana finishes `mailbox-takeover` with path B, A, A, which has score 74 and would be rank B without the cap
- **THEN** the ending has rank C

#### Scenario: Same path, other results
- **WHEN** Dana has an older run with path A, A, C, score 80 and rank A, and a newer one with score 90 and rank S
- **THEN** the ending has score 90 and rank S

### Requirement: Nothing about paths not played
The answer SHALL hold titles only of situations that the user has reached, option texts only of options that the user has chosen in a finished run, and scores and ranks only of found endings. It SHALL NOT hold anything else about a story besides its ID and title, such as an empty entry, a count or a hint for a part that is not found.

#### Scenario: Search of the whole answer
- **WHEN** a user has finished one path, for every one of the 81 paths in turn, and the whole answer is searched for every title, option, hint, situation, log line and lesson of the story files
- **THEN** it holds the titles of the two situations and the texts of the three options on that path, and no other text except the story titles

#### Scenario: Text that two paths share
- **WHEN** Dana has finished path B, A, A of `cicd-token-leak`, whose last option has the same words as an option on C, C
- **THEN** the words are sent once, for B, A, A, and nothing says that C, C has them too

### Requirement: Own map only
The map SHALL need a login and SHALL be worked out only from the runs of the user who asks.

#### Scenario: Without login
- **WHEN** a visitor who is not logged in asks for the map
- **THEN** the request is rejected as not logged in

#### Scenario: Another player's runs
- **WHEN** Dana has finished ten paths and Omer none, and Omer asks for the map
- **THEN** Omer's map holds no situations and no endings

### Requirement: Runs that are not on the map
A run without a story ID SHALL be left out, and so SHALL every live run. A run whose story no longer exists SHALL be left out without an error, and the map SHALL NOT name that story. All of them SHALL stay in "My runs".

#### Scenario: Live run
- **WHEN** Dana has finished one live run and no offline run
- **THEN** the map holds no situations and no endings

#### Scenario: Story was removed
- **WHEN** Dana has finished `cicd-token-leak` and `mailbox-takeover`, and `cicd-token-leak` no longer exists
- **THEN** the map holds the two other stories, with Dana's ending of `mailbox-takeover`
- **AND** `cicd-token-leak` is nowhere in the answer

### Requirement: Story changed after a run
If a story was changed after a run, the ending SHALL stay found with its saved score and rank. The titles and option texts on its path SHALL be those of the story as it is now.

#### Scenario: New effects and new words
- **WHEN** the effects and the words of an option on Dana's path A, A, C are changed after the run
- **THEN** the ending still has score 90 and rank S, and the option has the new words

### Requirement: Opening the map
The story list and "My runs" SHALL each have a "Story map" button that opens the map at its own address, also when "My runs" is empty. The menu SHALL get no new page for it, and SHALL mark "My runs" while the map is open.

#### Scenario: From the story list
- **WHEN** Dana presses "Story map" on the story list
- **THEN** the map is shown at `#story-map`, and the browser's Back button returns to the story list

#### Scenario: From My runs without runs
- **WHEN** Omer has no finished run, opens "My runs" and presses "Story map"
- **THEN** the map is shown with "0 / 27 endings"

#### Scenario: Map cannot be loaded
- **WHEN** the request for the map fails
- **THEN** "Can't reach the server." is shown with "Try again", which loads the map again

### Requirement: Map page
The page SHALL show one button for each story, with its picture and progress, and the map of the chosen story, at first the first one. The map SHALL show "N / 27 endings", how many endings of each rank are found, and the tree. The tree SHALL show only letters for situations, the rank for found endings and "?" for all others. Choosing another story SHALL send no request.

#### Scenario: Eleven endings
- **WHEN** Dana has found 11 endings of `mailbox-takeover`, one with S, three with A, four with B and three with C, and chooses that story
- **THEN** the page shows "11 / 27 endings", S 1, A 3, B 4 and C 3
- **AND** the tree has 11 tiles with a rank and 16 tiles with "?"

#### Scenario: No runs on the page
- **WHEN** Omer has no finished run and opens the map
- **THEN** each story shows "0 / 27 endings", and every one of its 27 tiles is "?"

#### Scenario: Story text contains HTML
- **WHEN** a title or an option on the map contains `<img src=x onerror=alert(1)>`
- **THEN** the characters are shown as text and no script runs

### Requirement: Details of a point
A click or key press on a situation or an ending SHALL open one small window next to it. For a found ending it SHALL show the rank, the score and the chosen options that lead there. For a reached situation it SHALL show the title and those options. The lines from the start to that point SHALL light up. For any other point it SHALL show only "Not found yet" and "Play again and choose differently.", and no line SHALL light up.

#### Scenario: Found ending
- **WHEN** Dana presses the tile of A, A, C in `cicd-token-leak`
- **THEN** the window shows "Rank S, score 90" and the three options with their letters, and the lines from the start to that tile light up

#### Scenario: Reached situation
- **WHEN** Dana presses the second A on that path
- **THEN** the window shows "A stolen key logs in" and the first two options

#### Scenario: Not found
- **WHEN** Dana presses a "?" next to a found ending, and then a situation that Dana has not reached
- **THEN** both windows show the same words, and nothing about the story

### Requirement: Closing the window
A click outside the window, Escape, "×" or a second press on the same point SHALL close it and put out the lines. A press on another point SHALL move the window there. Choosing another story SHALL close it.

#### Scenario: Three ways to close
- **WHEN** Dana opens a point and clicks an empty part of the page, opens it again and presses Escape, and opens it again and presses "×"
- **THEN** the window is closed each time and no line is lit

#### Scenario: Another point
- **WHEN** the window of one point is open and Dana presses another point
- **THEN** one window is open, with the details of the second point

### Requirement: Map with keyboard and screen reader
Every point SHALL be a button that says its letters and what is known about it. Opening the window SHALL move the focus into it. Closing it with Escape or "×" SHALL return the focus to the point. The story buttons SHALL say their progress and which one is chosen.

#### Scenario: Names of points
- **WHEN** a screen reader reaches the points of A, A, C and A, A, B, and only the first is found
- **THEN** it reads "Ending A, A, C: rank S, score 90" and "Ending A, A, B: not found yet"

#### Scenario: Keyboard only
- **WHEN** Dana goes to a point with Tab, presses Enter and then Escape
- **THEN** the window opens with the focus inside, and closes with the focus on the same point

### Requirement: Map on a phone
On a screen 360 pixels wide, the whole tree and an open window SHALL be visible without scrolling sideways, and every point SHALL react in an area at least 44 pixels high and 42 pixels wide.

#### Scenario: Phone
- **WHEN** Dana opens the map on a screen 360 pixels wide and presses the last ending, C, C, C
- **THEN** all 27 tiles fit the width, the window is fully visible, and the page does not scroll sideways

### Requirement: Calm map
Found tiles MAY fade in when a story is shown, but SHALL NOT blink. When the browser asks for reduced motion, nothing on the map SHALL move or fade.

#### Scenario: Reduced motion
- **WHEN** the browser asks for reduced motion and Dana chooses another story
- **THEN** its map appears at once, without an animation
