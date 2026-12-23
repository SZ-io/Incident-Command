# validation Specification

## Purpose
Keep every turn realistic, safe and a real trade-off. One validator applies the same rules to live AI turns and offline stories.

## Requirements

### Requirement: Reject bad turns
The validator SHALL check every turn before a player can see it. It SHALL reject a turn that breaks any rule in this spec, without repairing it, and SHALL name the broken rule.

#### Scenario: Check 9 - bad AI turns
- **WHEN** the validator receives otherwise valid turns that each have one of these faults: only 2 options; a meter change over +/-25; a real (non-reserved) IP address; an unknown MITRE technique; an option that improves every meter; an option that ruins every meter
- **THEN** it rejects each of them
- **AND** each rejection names the broken rule

#### Scenario: Valid turn
- **WHEN** a turn follows every rule in this spec
- **THEN** the validator accepts it unchanged

### Requirement: Turn format
A turn SHALL be valid JSON matching the turn schema: turn number, title, MITRE ID, situation, log lines, and exactly three options with IDs A, B and C. Each option SHALL have a text, a short hint, a change for each of the four meters, and a lesson note.

#### Scenario: Broken format
- **WHEN** a turn is not valid JSON, or a required field such as the title or a hint is missing
- **THEN** it is rejected

### Requirement: Length limits
A turn SHALL have a title under 8 words, a situation under 60 words, option texts under 15 words each, option hints under 10 words each, and 3-4 log lines.

#### Scenario: Turn too long
- **WHEN** a turn has an 8-word title, a 60-word situation, a 15-word option text, a 10-word hint, or 5 log lines
- **THEN** it is rejected

### Requirement: Log line pattern
Every log line SHALL contain a timestamp, level, source and message, in the form `[02:44:12] CRIT aws-iam: message`. The level SHALL be INFO, WARN, ALERT or CRIT.

#### Scenario: Malformed log line
- **WHEN** a log line has no timestamp, level, source or message
- **THEN** the turn is rejected

#### Scenario: Unknown log level
- **WHEN** a log line has the level DEBUG
- **THEN** the turn is rejected

### Requirement: Safe IP addresses
Every IP address in any text of a turn SHALL be in 203.0.113.x or 198.51.100.x.

#### Scenario: Allowed address
- **WHEN** a turn that is otherwise valid mentions 203.0.113.7
- **THEN** it is accepted

#### Scenario: Address outside the log lines
- **WHEN** the situation or an option mentions 185.220.101.44
- **THEN** the turn is rejected

### Requirement: Allowed MITRE techniques
The MITRE ID of a turn SHALL be one of the allowed techniques: T1078, T1190, T1195, T1552, T1530, T1567, T1486 or T1496.

#### Scenario: Real technique that is not on the list
- **WHEN** a turn uses T1059, a real MITRE ID that is not on the allowed list
- **THEN** it is rejected

### Requirement: Real trade-off
Every option SHALL improve at least one meter and worsen at least one. Higher is better for uptime, evidence and speed; lower is better for exposure.

#### Scenario: Exposure counts in reverse
- **WHEN** an option has uptime +10, exposure -10, evidence +5 and speed +5
- **THEN** the turn is rejected, because the option improves every meter

#### Scenario: No downside
- **WHEN** an option improves one meter and leaves the other three unchanged
- **THEN** the turn is rejected

### Requirement: Distinct options
The three options of a turn SHALL differ clearly from each other: no two options have the same text, and every pair differs by at least 10 points in the change to at least one meter.

#### Scenario: Repeated option
- **WHEN** two options have the same text
- **THEN** the turn is rejected

#### Scenario: Nearly equal effects
- **WHEN** the changes of two options differ by 9 points or less on every meter
- **THEN** the turn is rejected

### Requirement: Bounded changes
Each meter change SHALL be between -25 and +25. A change outside this range SHALL be rejected, not clamped.

#### Scenario: Boundary values
- **WHEN** one turn has a change of -25 and another has a change of -26
- **THEN** the first passes this rule
- **AND** the second is rejected, not changed to -25

### Requirement: Offline story rules
An offline story SHALL be a full tree of 13 turns (1 for Turn 1, 3 for Turn 2, 9 for Turn 3), and every turn in it SHALL pass the same validator as live turns.

#### Scenario: Check 12 - stored stories
- **WHEN** the validator checks every stored offline story
- **THEN** it accepts all of them

#### Scenario: Incomplete story
- **WHEN** a story is missing one of its Turn 3 branches
- **THEN** the story is rejected

### Requirement: Constrained prompt
Every prompt for a live turn SHALL include the allowed MITRE techniques with descriptions, the list of settings, and one or two example turns. The settings SHALL be: CI/CD pipeline, Kubernetes cluster, cloud storage, public web app, employee identity/SSO and database server. The call SHALL use a temperature of 0.3-0.5.

#### Scenario: Prompt contents
- **WHEN** the app builds a prompt for a live turn
- **THEN** it contains the allowed techniques, the settings and at least one example turn
- **AND** the call uses a temperature from 0.3 to 0.5

### Requirement: 30-turn quality test
A script SHALL generate 30 live turns with a chosen model and report how many the validator accepts on the first attempt. The model SHALL pass only if at least 27 of the 30 are accepted without a retry.

#### Scenario: Pass mark
- **WHEN** one model has 27 of 30 turns accepted on the first attempt and another has 26
- **THEN** the first model passes and the second fails
