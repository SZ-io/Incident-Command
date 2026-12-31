# Spec Delta

## MODIFIED Requirements

### Requirement: Rank
Code SHALL set the rank from the rounded score: S for 90 and above, A for 75 and above, B for 60 and above, and C below 60. On a path of an offline story on which money is lost, the rank SHALL be at most C, and on which money may be lost, at most B. The cap SHALL NOT change the score, the meters or the points. The saved record SHALL hold the capped rank.

#### Scenario: Rank boundaries
- **WHEN** runs end with scores 90, 75, 60 and 59
- **THEN** their ranks are S, A, B and C

#### Scenario: Rank after rounding
- **WHEN** the average of a run is 89.5
- **THEN** the score is 90 and the rank is S

#### Scenario: Money is lost
- **WHEN** a player finishes `mailbox-takeover` with path B, A, A and score 74
- **THEN** the rank is C, and My runs and the leaderboard show score 74 and rank C

#### Scenario: Money may be lost
- **WHEN** a player finishes `mailbox-takeover` with path C, C, B and score 75
- **THEN** the rank is B

#### Scenario: Rank already within the cap
- **WHEN** a player finishes `mailbox-takeover` with path C, C, C and score 64, or with path A, B, B and score 53
- **THEN** the ranks are B and C, as without the cap

## ADDED Requirements

### Requirement: Reason for a lowered rank
When the cap lowers a rank, the debrief and the status line SHALL say why in one line, also after a refresh, after a server restart and when the run is opened from "My runs". Without a lowered rank, no such line SHALL be shown.

#### Scenario: Lowered to C
- **WHEN** a player finishes `mailbox-takeover` with path B, A, A
- **THEN** the debrief shows "Rank lowered from B to C because the money was lost."

#### Scenario: Lowered to B
- **WHEN** a player finishes `mailbox-takeover` with path C, C, B
- **THEN** the debrief shows "Rank lowered from A to B because the money may be lost."

#### Scenario: Not lowered
- **WHEN** a player finishes `mailbox-takeover` with path A, B, B, on which the money is lost, or with path B, A, B
- **THEN** the debrief shows no such line
