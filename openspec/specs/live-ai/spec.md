# live-ai Specification

## Purpose
Define how the AI writes turns and the debrief during a live run, what happens when it fails, and how cost and the API key are controlled.

## Requirements

### Requirement: Live turns
When an API key is set, the system SHALL offer live runs, marked LIVE AI on screen. Each turn SHALL be written by one AI call that receives the earlier turns and chosen options, and SHALL be shown only after the validator accepts it.

#### Scenario: Starting a live run
- **WHEN** a logged-in user under the daily limit starts a live run
- **THEN** a loading screen is shown while the AI writes Turn 1
- **AND** Turn 1 is shown once the validator accepts it

### Requirement: Prefetch
While the player reads Turn 1 or Turn 2, the system SHALL prepare the next turn three times in parallel, once for each option. After the choice it SHALL show only the version written for that choice and discard the other two.

#### Scenario: Next turn is ready
- **WHEN** the player picks B and the next turn for B is ready
- **THEN** that turn is shown without a new AI call
- **AND** the versions for A and C are discarded

#### Scenario: Player picks before the turn is ready
- **WHEN** the player picks B while the next turn for B is still being written
- **THEN** the player waits, and then sees the turn for B
- **AND** a version for A or C is never shown, even if it is ready first

#### Scenario: Unused version fails
- **WHEN** the version for A fails and the player picks B
- **THEN** the run continues with the turn for B and shows no error

### Requirement: Retry
When an AI call for a turn fails or the validator rejects the turn, the system SHALL retry once automatically, adding the error to the prompt. If the retry also fails, the player SHALL see a retry button, and the system SHALL NOT switch to an offline story. The player SHALL be able to press the retry button at most 3 times per turn.

#### Scenario: Automatic retry succeeds
- **WHEN** the validator rejects a turn because option B improves every meter
- **THEN** the system makes one more call with that error in the prompt
- **AND** the new turn is used if the validator accepts it

#### Scenario: Automatic retry fails
- **WHEN** both attempts fail for the turn the player needs
- **THEN** the player sees a retry button and no offline content
- **AND** the path and meters are kept

#### Scenario: Player presses retry
- **WHEN** the player presses the retry button
- **THEN** the system tries to write the same turn again for the same path

#### Scenario: Retry presses used up
- **WHEN** the player has pressed retry 3 times for a turn and it still fails
- **THEN** a further retry for that turn is rejected and no AI call is made

### Requirement: Live debrief
After the last choice of a live run, one AI call SHALL receive the path, final meters, score and rank, and return what went well, what to improve and why. The debrief SHALL NOT change the score or rank. If the call fails, the system SHALL retry once automatically; if that also fails, it SHALL show the score and rank with a retry button for the debrief only, which the player can press at most 3 times per run.

#### Scenario: Debrief states another score
- **WHEN** code computes a score of 75 and the debrief text mentions a different score
- **THEN** the displayed and saved score is still 75

#### Scenario: Debrief fails
- **WHEN** the debrief call and its automatic retry both fail
- **THEN** the player sees the score, rank and a retry button for the debrief
- **AND** the saved run is unchanged, and pressing retry does not save it again

#### Scenario: Debrief retry presses used up
- **WHEN** the player has pressed the debrief retry button 3 times and the debrief still fails
- **THEN** a further retry is rejected and no AI call is made
- **AND** the score and rank are still shown

### Requirement: AI call timeout
An AI call that takes longer than 20 seconds SHALL be stopped and treated as failed.

#### Scenario: Slow AI call
- **WHEN** an AI call for a turn has not finished after 20 seconds
- **THEN** it counts as a failed attempt and the retry rules apply

### Requirement: Daily live-run limit
The system SHALL allow each user at most 10 live runs per day. A live run SHALL count when it starts, and the count SHALL reset at 00:00 UTC. Offline runs SHALL NOT count toward this limit.

#### Scenario: Check 11 - over the limit
- **WHEN** a user who has used all 10 live runs for the day starts another live run
- **THEN** the request is rejected with a "too many requests" error (HTTP 429)
- **AND** no AI call is made

#### Scenario: Limit is per user
- **WHEN** one user has reached the limit and another user has not
- **THEN** the other user can still start a live run

#### Scenario: Unfinished run counts
- **WHEN** a user starts a live run and does not finish it
- **THEN** it still counts as one of that day's 10 live runs

#### Scenario: Daily reset
- **WHEN** a user reached the limit before 00:00 UTC and starts a live run after 00:00 UTC
- **THEN** the run is allowed

### Requirement: API key safety
The API key SHALL come from an environment variable, stay on the server and have a spend cap of $5, set on the OpenRouter key. It SHALL NOT appear in responses, browser code, error messages, logs or the repository.

#### Scenario: AI call fails
- **WHEN** an AI call fails and an error is returned to the browser
- **THEN** the response does not contain the API key

### Requirement: Safe display of AI text
The browser UI SHALL show AI-written text as plain text and SHALL NOT run or render it as HTML.

#### Scenario: AI text contains HTML
- **WHEN** a turn or debrief contains `<script>alert(1)</script>`
- **THEN** the characters are shown as text and no script runs
