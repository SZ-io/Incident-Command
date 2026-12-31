# live-ai Specification

## Purpose
Define how the AI writes turns and the debrief during a live run, what happens when it fails, and how cost and the API key are controlled.

## Requirements

### Requirement: Live turns
The system SHALL offer live runs, marked LIVE AI on screen. Each turn SHALL be written by an AI call that receives the earlier turns, the chosen options and the current meters, and SHALL be shown only after the validator accepts it. A live run SHALL use the same meters, score, rank and saving as an offline run, without a cap on the rank.

#### Scenario: Starting a live run
- **WHEN** a logged-in user under the daily limit starts a live run
- **THEN** a loading screen is shown while the AI writes Turn 1
- **AND** Turn 1 is shown once the validator accepts it

#### Scenario: Whole live run
- **WHEN** Dana starts a live run and chooses B, C and A, and every turn is accepted
- **THEN** the run is finished with the score and rank that code computes from the effects of the three chosen options
- **AND** one record is saved with mode live, no story ID and path B, C, A

#### Scenario: Turn is not ready
- **WHEN** a choice arrives for a turn that is still being written
- **THEN** it is rejected with 409, and the path and meters are unchanged

#### Scenario: Effects and lessons stay on the server
- **WHEN** a live run is started, read, continued or tried again before its last choice
- **THEN** no answer contains a meter change of an option, a lesson, or the letter of the sound option

### Requirement: Prefetch
While the player reads Turn 1 or Turn 2, the system SHALL prepare the next turn three times in parallel, once for each option. Each version SHALL have its own automatic retry. After the choice it SHALL show only the version written for that choice, and cancel and discard the other two. No answer SHALL tell the browser about the other versions.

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

#### Scenario: Chosen version has already failed
- **WHEN** both attempts for B have failed and the player picks B
- **THEN** the player sees the retry button at once, with 3 presses left

#### Scenario: All three versions fail
- **WHEN** the versions for A, B and C all fail while the player reads Turn 1
- **THEN** the player sees nothing of it until the choice, and then the retry button
- **AND** a press writes one new version, only for the chosen option

#### Scenario: Cancelled calls
- **WHEN** the player picks B while the calls for A and C are running or waiting
- **THEN** both are cancelled, and their places are free for other calls

#### Scenario: Nothing is prepared for a player who is gone
- **WHEN** Turn 2 is ready, but the player left before the page asked for it
- **THEN** no version of Turn 3 is written

### Requirement: Retry
When an AI call for a turn fails or the validator rejects the turn, the system SHALL retry once automatically. After a rejected turn, the prompt SHALL name the broken rules. If the retry also fails, the player SHALL see a retry button, and each press SHALL be a new try with its own automatic retry. The system SHALL NOT switch to an offline story. The player SHALL be able to press the retry button at most 3 times per turn.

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

#### Scenario: Presses left
- **WHEN** Turn 2 has failed, and fails again after each press
- **THEN** the page shows 3, 2, 1 and then 0 tries left
- **AND** with 0 left there is no retry button, but "Start a new live run" and "Choose a story"

#### Scenario: Double click or two tabs
- **WHEN** two retry requests for the same failed turn arrive at the same moment
- **THEN** one is accepted and the other gets 409, one press is counted, and one AI call starts

#### Scenario: New turn, new presses
- **WHEN** a player used 2 presses in Turn 1, and Turn 2 fails
- **THEN** 3 presses are left for Turn 2

#### Scenario: Service was busy
- **WHEN** the first attempt fails because the AI service is busy
- **THEN** the automatic retry waits as long as the service asks, or 2 seconds, and never more than 5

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
An AI call that takes longer than 20 seconds SHALL be stopped and treated as failed. A turn that is not written within 60 seconds, with both attempts and every wait, SHALL count as failed.

#### Scenario: Slow AI call
- **WHEN** an AI call for a turn has not finished after 20 seconds
- **THEN** it counts as a failed attempt and the retry rules apply

#### Scenario: Slow drip
- **WHEN** the AI service sends a little of its answer every few seconds
- **THEN** the call is still stopped 20 seconds after its start

#### Scenario: Long wait for a place
- **WHEN** a turn has waited 60 seconds because the server is at its limit of AI calls
- **THEN** it counts as failed, and the player sees the retry button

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
The API key SHALL come from an environment variable, stay on the server and have a spend cap of $5, set on the OpenRouter key. It SHALL NOT appear in responses, browser code, error messages, tracebacks, logs or the repository, and SHALL be sent only to OpenRouter.

#### Scenario: AI call fails
- **WHEN** an AI call fails and an error is returned to the browser
- **THEN** the response does not contain the API key

#### Scenario: Every kind of error
- **WHEN** a call fails in each possible way, and the answer of the service repeats the key
- **THEN** the key is in no error text, representation, traceback, attached error, log line or answer

#### Scenario: Redirect or proxy
- **WHEN** the service answers with a redirect, or the environment names a proxy
- **THEN** the redirect is not followed and the proxy is not used

### Requirement: Safe display of AI text
The browser UI SHALL show AI-written text as plain text and SHALL NOT run or render it as HTML.

#### Scenario: AI text contains HTML
- **WHEN** a turn or debrief contains `<script>alert(1)</script>`
- **THEN** the characters are shown as text and no script runs

### Requirement: When live mode is offered
Live runs SHALL be offered only when the server has a usable API key, and starting one SHALL need a login. A missing, empty or malformed key SHALL cause one warning in the log that doesn't show the key. The offline game SHALL work in every case. The start request SHALL name the mode; without it, the run is offline.

#### Scenario: Story list with a key
- **WHEN** a key is set and Dana opens the story list
- **THEN** it also shows "Live incident" with the badge LIVE AI and "Start live incident"

#### Scenario: No usable key
- **WHEN** the key is missing, empty, or `abc`
- **THEN** the server starts, the list shows only the stored stories, and a stored story can be played
- **AND** a request for a live run gets 503 with "live mode is not available", and no run is created

#### Scenario: Live run without login
- **WHEN** a visitor who is not logged in asks for a live run
- **THEN** the request is rejected as not logged in, and no AI call is made

#### Scenario: Mode and story do not fit
- **WHEN** a request asks for a live run with a story ID, or for an offline run without one
- **THEN** it is rejected with 422

### Requirement: Model setting
The model SHALL come from the setting `OPENROUTER_MODEL`, with a default if it is missing or empty. A model that can't give answers in the required format without thinking SHALL fail with a clear error, never with a silent change of the request.

#### Scenario: Unsuitable model
- **WHEN** the setting names a model that does not exist, or none of whose providers supports everything that is sent
- **THEN** the call fails, and the log names the kind of error, the status and the model
- **AND** the player sees that live mode is not available right now

### Requirement: Turns are written in the background
No request SHALL wait for an AI call. Starting, choosing and retrying SHALL answer at once with the run as it is, with the status `writing` if its turn is not ready. The page SHALL ask for the run every second until the status changes. Writing SHALL go on if the page is closed or reloaded.

#### Scenario: Two slow calls
- **WHEN** the first attempt for Turn 1 is stopped after 20 seconds and the second one succeeds after 15
- **THEN** every request of the page was answered at once, and Turn 1 is shown after about 36 seconds, without "Can't reach the server."

#### Scenario: Two tabs
- **WHEN** the same waiting run is open in two tabs and the turn becomes ready
- **THEN** both tabs show the same turn, and the next turns are prepared only once

#### Scenario: Reload while the AI writes
- **WHEN** Dana chooses A in Turn 1 and reloads the page while Turn 2 is being written
- **THEN** the waiting state is shown again with the same meters, their movement and the "You chose A" line, and then Turn 2
- **AND** no additional AI call was made

#### Scenario: One lost answer
- **WHEN** one of the page's questions gets no answer and the next one does
- **THEN** the page goes on waiting. After three in a row without an answer it shows "Can't reach the server." with "Try again"

### Requirement: Waiting for a live turn
Before Turn 1 the page SHALL show the loading screen. After a choice whose turn is not ready, it SHALL show the war room with the new meters, their movement, the "You chose" line and "Writing the next turn", without options. The menu SHALL work in both, and leaving SHALL NOT end the run.

#### Scenario: Waiting for Turn 2
- **WHEN** Dana chooses A in Turn 1 and Turn 2 is not ready
- **THEN** the page shows "TURN 02 / 03", the new meters, "You chose A", "Writing the next turn", and no option
- **AND** a screen reader hears it once, not every second

#### Scenario: Leaving while waiting
- **WHEN** Dana opens "My runs" while Turn 2 is being written, and returns after it is ready
- **THEN** Turn 2 is shown with the last meter movement and the "You chose" line

#### Scenario: Key pressed while waiting
- **WHEN** Dana presses B while waiting, or within 500 ms after Turn 2 appears
- **THEN** no choice is made

#### Scenario: Phone
- **WHEN** the waiting state and the failed state are open on a screen 360 pixels wide
- **THEN** every part is visible and the page does not scroll sideways

### Requirement: Errors that a retry cannot fix
A call that fails because of the key, the credit, the request itself or a refusal by the service SHALL NOT be retried automatically or by a button. The player SHALL see that live mode is not available right now, and be able to choose a story. The player SHALL NOT see the technical reason.

#### Scenario: Wrong key
- **WHEN** the AI service does not accept the key while Turn 1 is written
- **THEN** one call was made, and the page says "Live mode isn't available right now. Trying again won't help." with "Choose a story" and no retry button
- **AND** a retry request gets 409, and no AI call is made

#### Scenario: Spend limit reached
- **WHEN** the service answers that the limit of the key is spent, with 402 or 403
- **THEN** it counts as an error that a retry cannot fix

#### Scenario: Budget for running calls
- **WHEN** the service answers 402 because other calls are still being paid
- **THEN** it counts as busy, and the turn is retried

### Requirement: Limit on AI calls at once
At most 12 AI calls SHALL run at the same time on the whole server. Another one SHALL wait for a free place. A turn that a player is waiting for SHALL go before turns that are only being prepared.

#### Scenario: Limit reached
- **WHEN** 12 calls are running, 3 prepared turns wait, and a player chooses an option whose turn is among those 3
- **THEN** that turn gets the next free place

#### Scenario: Offline game during a rush
- **WHEN** 12 calls are running and more are waiting
- **THEN** offline runs, the store and the page are answered as fast as before

### Requirement: Prepared turns do not pile up
The server SHALL keep at most three prepared turns for each run, and only as long as it keeps the run. When a run is dropped, or the server stops, its running AI calls SHALL be cancelled.

#### Scenario: Player leaves in Turn 1
- **WHEN** a player leaves in Turn 1 and never returns
- **THEN** at most 6 more AI calls are made for that run

#### Scenario: Run is dropped
- **WHEN** a run is dropped because of newer runs while its turn is being written
- **THEN** the call is cancelled, and the page shows "This run is no longer available"

#### Scenario: Server stops
- **WHEN** the server is stopped while 12 calls are running
- **THEN** all are cancelled and the server ends without waiting for them

#### Scenario: Logout while the AI writes
- **WHEN** Dana's login ends while Turn 2 is being written, and Dana logs in again on the same tab
- **THEN** the login screen is shown at the next question of the page, and after the login Turn 2 or the waiting state

### Requirement: Log of AI calls
The system SHALL log each finished AI call with the model, seconds, tokens and cost, or with the kind of error and the status. For a rejected turn it SHALL log the names of the broken rules. It SHALL NOT log the key, a prompt, an answer, the letter of the sound option or data of a player.

#### Scenario: Rejected turn
- **WHEN** a turn is rejected because its option B improves every meter
- **THEN** the log says `trade_off`, and holds no text of the turn

### Requirement: Price limit
Each AI call SHALL go only to a provider that asks for at most $0.30 for a million input tokens and $1.20 for a million output tokens, and SHALL ask for at most 2,000 output tokens.

#### Scenario: Only expensive providers are left
- **WHEN** every provider within the price limit is down
- **THEN** the call fails, and no more expensive provider is used

### Requirement: Debrief of a live run without AI
Until an AI writes the debrief, a live run that has just finished SHALL show the score, rank, results, path and the lessons of the three chosen options, like an offline run. "Play again" SHALL start a new live run.

#### Scenario: Last choice of a live run
- **WHEN** Dana finishes a live run
- **THEN** the debrief shows LIVE AI and the lessons of the three chosen options and no others
- **AND** no rank is lowered because of lost money

#### Scenario: Opened later
- **WHEN** Dana opens that run from "My runs"
- **THEN** it shows the saved result and "The debrief of a live run is not saved."

### Requirement: Manual check of the AI connection
A command SHALL send one tiny request with the configured key and model, and show the model, time, tokens and cost, or the kind of error. It SHALL refuse to run in CI, and no test SHALL start a real call.

#### Scenario: In CI
- **WHEN** the command is started while the variable `CI` is set
- **THEN** it stops with an error before any request

#### Scenario: Test that opens a connection
- **WHEN** a test tries to open a network connection
- **THEN** that test fails, also if the code under test hides the error

### Requirement: A retry corrects the rejected turn
After a turn that has the right format but breaks a rule, the next attempt SHALL get that turn as data, with the real counts of texts that are too long. A press of "Try again" SHALL ask for a new turn and name the faults, without the old turn, because the AI has just failed to correct it. The rejected turn SHALL NOT be logged.

#### Scenario: Lesson too long
- **WHEN** a turn is rejected only because the lesson of option B has 43 words
- **THEN** the second prompt holds the turn and "lesson of B: 43 words, at most 40", and the log says only `length_limits`

#### Scenario: Pressing "Try again" after two rejected attempts
- **WHEN** both attempts broke the same rule and the player presses "Try again"
- **THEN** the next prompt names the rule and asks for a new turn, and does not hold the rejected one
