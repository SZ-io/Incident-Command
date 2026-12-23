# game Specification

## Purpose
Define how a run is played and scored by code: three turns, four meters, score, rank and offline mode.

## Requirements

### Requirement: Three-turn run
A run SHALL have exactly three turns. Each turn SHALL show a title, situation, log lines, a MITRE technique, the current meters and three options (A, B, C) with their hints, and SHALL accept exactly one choice.

#### Scenario: Playing to the end
- **WHEN** a player makes one valid choice in each of three turns
- **THEN** the run finishes and shows the final score, rank, meters, path and debrief

#### Scenario: Invalid choice
- **WHEN** a player submits a choice other than A, B or C, or a choice for a turn that is not the current one
- **THEN** the choice is rejected
- **AND** the turn, path and meters are unchanged

#### Scenario: Same choice sent twice
- **WHEN** a player's choice of A for Turn 1 is sent twice, one after the other or at the same moment
- **THEN** one is accepted and the other is rejected
- **AND** the run is at Turn 2 with path A, and the meters changed only once

#### Scenario: Choice after the end
- **WHEN** a player submits a choice for a finished run
- **THEN** the choice is rejected
- **AND** the path, meters, score, rank and debrief are unchanged

### Requirement: Meters
Every run SHALL start with uptime 95, exposure 10, evidence 50 and speed 50. Code SHALL add the chosen option's changes to the meters after each choice and keep every meter within 0-100.

#### Scenario: Applying a choice
- **WHEN** a player at the starting meters picks an option with uptime -10, exposure -5, evidence 0 and speed +10
- **THEN** the meters become uptime 85, exposure 5, evidence 50 and speed 60

#### Scenario: Meter at its limit
- **WHEN** uptime is 95 and the chosen option changes it by +20
- **THEN** uptime becomes 100

### Requirement: Score
Code SHALL compute the final score as the equal-weight average of uptime, 100 minus exposure, evidence and speed, rounded to a whole number with halves rounded up. The AI SHALL NOT set or change the score.

#### Scenario: Score calculation
- **WHEN** a run ends with uptime 80, exposure 20, evidence 70 and speed 70
- **THEN** the score is 75

#### Scenario: Rounding
- **WHEN** the averages of three runs are 73.25, 74.5 and 76.5
- **THEN** their scores are 73, 75 and 77

#### Scenario: Check 8 - same path, same score
- **WHEN** the same turns are played twice with the same choices
- **THEN** both runs end with the same meters, score and rank

### Requirement: Rank
Code SHALL set the rank from the rounded score: S for 90 and above, A for 75 and above, B for 60 and above, and C below 60.

#### Scenario: Rank boundaries
- **WHEN** runs end with scores 90, 75, 60 and 59
- **THEN** their ranks are S, A, B and C

#### Scenario: Rank after rounding
- **WHEN** the average of a run is 89.5
- **THEN** the score is 90 and the rank is S

### Requirement: Offline mode
The game SHALL be fully playable without an API key, and the player SHALL be able to choose offline mode even when a key is set. In offline mode the player SHALL pick one of the 2-3 stored stories, and the run SHALL make no AI calls and be marked OFFLINE on screen.

#### Scenario: Check 10 - offline run without a key
- **WHEN** no API key is set and a logged-in user picks a stored story and plays all three turns
- **THEN** the run finishes with a score, rank and debrief, without any AI call
- **AND** it is saved with mode offline

#### Scenario: Offline by choice
- **WHEN** an API key is set and a logged-in user chooses offline mode
- **THEN** the run uses a stored story, makes no AI call and is saved with mode offline

### Requirement: Offline debrief
In offline mode, code SHALL build the debrief from the lesson notes of the three options the player picked. The debrief SHALL be one list in turn order, where each entry holds the turn number and title, the chosen option and its text, and its lesson note.

#### Scenario: Debrief follows the path
- **WHEN** an offline run ends with path A, C, B
- **THEN** the debrief is built from the lesson notes of those three chosen options and no others
- **AND** it lists them in the order Turn 1, Turn 2, Turn 3

### Requirement: Unknown run or story
The system SHALL reject a request for a run or story that does not exist as not found.

#### Scenario: Unknown story
- **WHEN** a player starts an offline run with a story ID that does not exist
- **THEN** the request is rejected as not found
- **AND** no run is created

#### Scenario: Unknown run
- **WHEN** a player reads a run that does not exist, or makes a choice in it
- **THEN** the request is rejected as not found

### Requirement: Losing a run in progress
A run in progress SHALL NOT be kept across a server restart. The system SHALL keep at least the 1,000 most recently started runs while it is running. A run that is no longer kept SHALL be treated as an unknown run.

#### Scenario: Server restarts during a run
- **WHEN** the server restarts after Turn 1 and the player sends the choice for Turn 2
- **THEN** the choice is rejected as not found
- **AND** the player can start a new run

#### Scenario: Older run is dropped
- **WHEN** 1,000 newer runs have been started since a run began
- **THEN** that run may be treated as unknown, and the 1,000 newer runs can still be played

### Requirement: Hidden effects and lessons
The system SHALL NOT send any option's meter changes to the player, before or after a choice. It SHALL send lesson notes only in the debrief of a finished run, and only those of the chosen options.

#### Scenario: While playing
- **WHEN** a player lists the stories, starts a run, reads it or makes the first or second choice
- **THEN** the response contains no option's meter changes and no lesson note

#### Scenario: After the last choice
- **WHEN** a player makes the third choice of an offline run
- **THEN** the response contains the lesson notes of the three chosen options and no others
- **AND** it contains no option's meter changes

### Requirement: Raw exposure
The game API SHALL return exposure as the raw meter, where lower is better. Only the score calculation and the debrief screen reverse it.

#### Scenario: Exposure in a finished run
- **WHEN** a run ends with exposure 5
- **THEN** the API returns exposure 5, not 95
