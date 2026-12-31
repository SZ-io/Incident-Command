# Spec Delta

## MODIFIED Requirements

### Requirement: The saved record decides
Once a run has a record, the system SHALL never change it or add another one for that run. If the server had not noticed that the save worked, the same choice sent again SHALL return the saved result, and another choice SHALL be rejected because the run is finished. Reading the run SHALL show the saved result. This SHALL also hold when two saves of one run reach the database at the same moment, on Postgres and on SQLite.

#### Scenario: Reply is lost
- **WHEN** Dana's third choice C is saved, but the reply never reaches the browser, and Dana presses "Try again"
- **THEN** the debrief of path A, A, C is shown with score 90, and there is one record

#### Scenario: Same option after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and C is sent again
- **THEN** the answer is the finished run with path A, A, C and score 90
- **AND** there is one record, with its first finish time

#### Scenario: Different option after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and Dana chooses B
- **THEN** the choice is rejected with 409, and the record is unchanged
- **AND** Dana sees the debrief of path A, A, C with "That choice was already counted."

#### Scenario: Reading after an unnoticed save
- **WHEN** the record of path A, A, C exists, the server still has the run at Turn 3, and Dana reads the run
- **THEN** the answer is the finished run with path A, A, C

#### Scenario: Two saves at the same moment
- **WHEN** path A, A, C and path A, A, B of the same run are written to the database at the same moment
- **THEN** there is one record, with one of the two paths
- **AND** both saves report the path of that record
