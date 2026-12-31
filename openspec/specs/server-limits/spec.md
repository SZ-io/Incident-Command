# server-limits Specification

## Purpose
Keep the server answering when many requests arrive at once, when clients are slow, and when a request is too large.

## Requirements

### Requirement: Requests that use the database at once
At most 15 requests SHALL use the database at the same time. Another one SHALL wait up to 5 seconds for a free place. If none gets free, the server SHALL answer 503 with `{"detail": "the server is busy"}` and the header `Retry-After: 5`, and the request SHALL have changed nothing. This limit comes before the login check, because that check uses the database too.

#### Scenario: Many players with a slow database
- **WHEN** 70 logged-in requests for the store arrive at the same moment, and each query takes 0.1 seconds
- **THEN** all 70 get the store, and none waits for a 30-second timeout

#### Scenario: No place gets free
- **WHEN** 15 requests use the database for longer than 5 seconds, and Dana starts a run
- **THEN** Dana's request is answered after about 5 seconds with 503, "the server is busy" and `Retry-After: 5`
- **AND** no run was started

#### Scenario: Busy during a choice
- **WHEN** Dana's choice in Turn 2 gets this 503
- **THEN** the choice was not counted, and the run is still at Turn 2 with the same path and meters
- **AND** Dana sees "Can't reach the server. Your choice may not have been counted." with "Try again"

#### Scenario: Place after a failed request
- **WHEN** a request is rejected or fails while it has a place
- **THEN** the place is free again for the next request

### Requirement: Page and health check during a rush
Requests that do not need the database SHALL be answered without waiting for a place: the page, its files, the list of stories, whether live mode is offered, and `GET /health`.

#### Scenario: All places are taken
- **WHEN** all 15 places are taken and other requests wait for one
- **THEN** `/health`, the page, its styles and the list of stories are still answered at once

### Requirement: Clients that do not read their answer
A request SHALL give its place back before its answer is sent, so a client that reads slowly or not at all SHALL NOT keep others waiting.

#### Scenario: Twenty silent readers
- **WHEN** 20 clients ask for an uploaded picture and never read the answer, and Dana opens the store
- **THEN** Dana gets the store at once

### Requirement: Largest request
The body of a request SHALL be at most 16 KB (16,384 bytes), and at most 300 KB (307,200 bytes) for a picture upload. A larger one SHALL be answered with 413 before the login check, and before more than the limit is kept in memory. This SHALL hold for every address, also when the request declares no length or a false one.

#### Scenario: Border of a normal request
- **WHEN** a login of 16,384 bytes arrives, and then one of 16,385 bytes
- **THEN** the first is checked as a normal login
- **AND** the second gets 413 with `{"detail": "the request is larger than 16 KB"}`

#### Scenario: Border of an upload
- **WHEN** an upload of 307,201 bytes arrives
- **THEN** it gets 413 with `{"detail": "the picture is larger than 300 KB"}`

#### Scenario: Huge request without a login
- **WHEN** a visitor sends a login of 300 MB with its true length
- **THEN** the answer is 413, and the memory of the server grows by less than 20 MB

#### Scenario: No declared length
- **WHEN** a visitor sends 300 MB in pieces and declares no length
- **THEN** the answer is 413, and the memory of the server grows by less than 20 MB

#### Scenario: Declared length is too large
- **WHEN** a request declares 300 MB and sends 1 KB
- **THEN** it gets 413 at once, without waiting for the rest

#### Scenario: Declared length is too small
- **WHEN** a request declares 10 bytes and sends 1 MB
- **THEN** only the 10 bytes are used, and the rest does not reach the game

### Requirement: Answer to a request that is too large
A 413 answer SHALL have the format of the other errors, `{"detail": <text>}`, and SHALL NOT repeat anything that was sent.

#### Scenario: Password in a request that is too large
- **WHEN** a registration of more than 16 KB contains the password `secret7`
- **THEN** the answer is 413, and `secret7` appears nowhere in it

### Requirement: No waiting for the AI while holding something
The server SHALL NOT wait for an AI call, or for a place to make one, while a request holds a database place, a thread or the lock of a run.

#### Scenario: Twenty slow calls
- **WHEN** 20 live runs are waiting for an AI that does not answer, and 40 requests for offline runs arrive
- **THEN** all 15 database places are free before them, and all 40 requests succeed

#### Scenario: Reading a run that waits
- **WHEN** a run waits for its turn and Dana reads it
- **THEN** the answer comes at once with the status `writing`
