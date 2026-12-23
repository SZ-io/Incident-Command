# Spec Delta

## MODIFIED Requirements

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

### Requirement: Offline debrief
In offline mode, code SHALL build the debrief from the lesson notes of the three options the player picked. The debrief SHALL be one list in turn order, where each entry holds the turn number and title, the chosen option and its text, and its lesson note.

#### Scenario: Debrief follows the path
- **WHEN** an offline run ends with path A, C, B
- **THEN** the debrief is built from the lesson notes of those three chosen options and no others
- **AND** it lists them in the order Turn 1, Turn 2, Turn 3

## ADDED Requirements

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
