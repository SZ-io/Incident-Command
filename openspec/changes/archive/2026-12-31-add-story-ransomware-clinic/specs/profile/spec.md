# Spec Delta

## ADDED Requirements

### Requirement: Casebook counts offline stories
Casebook SHALL be earned by finishing `cicd-token-leak`, `mailbox-takeover` and `ransomware-clinic` at least once each, with any path and rank. Each story SHALL count once, and live runs SHALL NOT count. A story that is added later SHALL NOT change this rule. Its rule text SHALL be "Finish all three offline stories", and its place SHALL be after Explorer and before the secret medal.

#### Scenario: Two stories
- **WHEN** Dana has finished `cicd-token-leak` and `mailbox-takeover`, and asks for the profile
- **THEN** Casebook is not earned and shows 2 of 3

#### Scenario: All three stories
- **WHEN** Dana then finishes `ransomware-clinic` with rank C
- **THEN** that run earns Casebook, and its debrief shows "Medal earned" with Casebook

#### Scenario: Repeated story
- **WHEN** Omer finishes `cicd-token-leak` twice, on two different paths, and `mailbox-takeover` once
- **THEN** Casebook shows 2 of 3

#### Scenario: Live run
- **WHEN** Dana has finished two of the three stories and then finishes a live run
- **THEN** Casebook still shows 2 of 3

#### Scenario: Old runs
- **WHEN** Dana finished `cicd-token-leak` and `mailbox-takeover` before Casebook existed, and finishes `ransomware-clinic` after it
- **THEN** Casebook is earned by the run of `ransomware-clinic`

#### Scenario: Story added later
- **WHEN** Dana has earned Casebook and a fourth offline story is added
- **THEN** Casebook is still earned, by the same run

#### Scenario: Place on the profile page
- **WHEN** Omer, who has not earned the secret medal, asks for the profile
- **THEN** it holds ten medals: Explorer is the eighth, Casebook the ninth, and "???" the last

## MODIFIED Requirements

### Requirement: Medal rules
The system SHALL have these medals, earned by finished runs: First response (any run), Good call (rank A or S), Perfect command (rank S), Always online (uptime 95 or more), Evidence keeper (evidence 95 or more), Locked down (exposure 0), Rapid response (speed 90 or more), Explorer (10 different paths of offline stories), Casebook (all three offline stories), and the secret medal You're fired (rank C). Meters are the final ones, and exposure is the raw meter. One run MAY earn several medals.

#### Scenario: First response
- **WHEN** Dana has no finished run, and then finishes one with any result
- **THEN** First response is not earned before it, and is earned after it

#### Scenario: Ranks
- **WHEN** four users each finish one run, with scores 90 (rank S), 89 (rank A), 74 (rank B) and 59 (rank C)
- **THEN** the first has Good call and Perfect command, the second has Good call only, the third has neither, and the fourth has You're fired
- **AND** none of the first three has You're fired

#### Scenario: Lowest scores of the ranks
- **WHEN** two users each finish one run, with scores 75 (rank A) and 60 (rank B)
- **THEN** the first has Good call, and the second has neither Good call nor You're fired

#### Scenario: Uptime border
- **WHEN** one run ends with uptime 94 and another user's run with uptime 95
- **THEN** only the run with 95 earns Always online

#### Scenario: Evidence border
- **WHEN** one run ends with evidence 94 and another user's run with evidence 95
- **THEN** only the run with 95 earns Evidence keeper

#### Scenario: Exposure border
- **WHEN** one run ends with exposure 1 and another user's run with exposure 0
- **THEN** only the run with 0 earns Locked down

#### Scenario: Speed border
- **WHEN** one run ends with speed 89 and another user's run with speed 90
- **THEN** only the run with 90 earns Rapid response

#### Scenario: Several medals in one run
- **WHEN** Dana's first run is `cicd-token-leak` with path A, A, C, which ends with uptime 95, exposure 0, evidence 95, speed 70 and rank S
- **THEN** it earns First response, Good call, Perfect command, Always online, Evidence keeper and Locked down, and not Rapid response
