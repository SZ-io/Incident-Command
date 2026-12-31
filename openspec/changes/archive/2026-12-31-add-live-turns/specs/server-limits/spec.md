# Spec Delta

## ADDED Requirements

### Requirement: No waiting for the AI while holding something
The server SHALL NOT wait for an AI call, or for a place to make one, while a request holds a database place, a thread or the lock of a run.

#### Scenario: Twenty slow calls
- **WHEN** 20 live runs are waiting for an AI that does not answer, and 40 requests for offline runs arrive
- **THEN** all 15 database places are free before them, and all 40 requests succeed

#### Scenario: Reading a run that waits
- **WHEN** a run waits for its turn and Dana reads it
- **THEN** the answer comes at once with the status `writing`

## MODIFIED Requirements

### Requirement: Page and health check during a rush
Requests that do not need the database SHALL be answered without waiting for a place: the page, its files, the list of stories, whether live mode is offered, and `GET /health`.

#### Scenario: All places are taken
- **WHEN** all 15 places are taken and other requests wait for one
- **THEN** `/health`, the page, its styles and the list of stories are still answered at once
