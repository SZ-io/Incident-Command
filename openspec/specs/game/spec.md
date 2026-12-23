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
In offline mode, code SHALL build the debrief from the lesson notes of the three options the player picked.

#### Scenario: Debrief follows the path
- **WHEN** an offline run ends with path A, C, B
- **THEN** the debrief is built from the lesson notes of those three chosen options and no others
