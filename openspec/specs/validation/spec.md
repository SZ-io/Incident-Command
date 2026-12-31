# validation Specification

## Purpose
Keep every turn realistic, safe and a real trade-off. One validator applies the same rules to live AI turns and offline stories.

## Requirements

### Requirement: Reject bad turns
The validator SHALL check every turn before a player can see it. It SHALL reject a turn that breaks any rule in this spec and SHALL name every broken rule and where it was broken. If the turn format is broken, it SHALL report only the format errors. It SHALL NOT repair a turn, except for removing one code fence around the whole JSON.

#### Scenario: Check 9 - bad AI turns
- **WHEN** the validator receives otherwise valid turns that each have one of these faults: only 2 options; a meter change over +/-25; a real (non-reserved) IP address; an unknown MITRE technique; an option that improves every meter; an option that ruins every meter
- **THEN** it rejects each of them
- **AND** each rejection names the broken rule

#### Scenario: Valid turn
- **WHEN** a turn follows every rule in this spec
- **THEN** the validator accepts it unchanged

#### Scenario: Several broken rules
- **WHEN** a turn has the correct format, but its title is too long and its option B improves every meter
- **THEN** the rejection names both rules
- **AND** it says that the trade-off fault is in option B

### Requirement: Turn format
A turn SHALL be valid JSON matching the turn schema: turn number, title, MITRE ID, situation, log lines, and exactly three options with IDs A, B and C, in that order. Each option SHALL have a text, a short hint, a change for each of the four meters, and a lesson note. Meter changes SHALL be whole numbers. Text SHALL NOT be blank, and fields outside the schema SHALL be rejected.

#### Scenario: Broken format
- **WHEN** a turn is not valid JSON, or a required field such as the title or a hint is missing
- **THEN** it is rejected

#### Scenario: Blank text
- **WHEN** a lesson note is empty or contains only spaces
- **THEN** the turn is rejected

#### Scenario: Meter change is not a whole number
- **WHEN** a meter change is 10.5 or the text "10"
- **THEN** the turn is rejected, and the value is not converted

#### Scenario: Extra field
- **WHEN** a turn has a field that is not in the schema, such as `severity`
- **THEN** it is rejected

#### Scenario: Wrong option order
- **WHEN** the options of a turn come in the order B, A, C, or two of them have the ID A
- **THEN** the turn is rejected

### Requirement: Length limits
A turn SHALL have a title under 8 words, a situation under 60 words, option texts under 15 words each, option hints under 10 words each, lesson notes under 30 words each, and 3-4 log lines of at most 160 characters each. Words SHALL be counted as the parts of a text separated by whitespace.

#### Scenario: Turn too long
- **WHEN** a turn has an 8-word title, a 60-word situation, a 15-word option text, a 10-word hint, or 5 log lines
- **THEN** it is rejected

#### Scenario: Longest allowed turn
- **WHEN** an otherwise valid turn has a 7-word title, a 59-word situation, 14-word option texts, 9-word hints, 29-word lesson notes and 4 log lines of 160 characters
- **THEN** it is accepted

#### Scenario: Lesson note or log line too long
- **WHEN** a turn has a 30-word lesson note or a log line of 161 characters
- **THEN** it is rejected

#### Scenario: Too few log lines
- **WHEN** a turn has 2 log lines
- **THEN** it is rejected

### Requirement: Log line pattern
Every log line SHALL contain a timestamp, level, source and message, in the form `[02:44:12] CRIT aws-iam: message`. The timestamp SHALL be a real 24-hour time. The level SHALL be INFO, WARN, ALERT or CRIT. The source SHALL NOT contain spaces.

#### Scenario: Malformed log line
- **WHEN** a log line has no timestamp, level, source or message
- **THEN** the turn is rejected

#### Scenario: Unknown log level
- **WHEN** a log line has the level DEBUG
- **THEN** the turn is rejected

#### Scenario: Impossible time
- **WHEN** a log line has the timestamp `[25:61:00]`
- **THEN** the turn is rejected

#### Scenario: Source with a space
- **WHEN** a log line is `[02:44:25] INFO backup job: bucket being read`
- **THEN** the turn is rejected

### Requirement: Safe IP addresses
Every IP address in any text of a turn, including hints and lesson notes, SHALL be in 203.0.113.x or 198.51.100.x and written in plain dotted form. IPv6 addresses and disguised addresses such as `185.220.101[.]44` SHALL be rejected. Any number with four dot-separated parts SHALL count as an IP address.

#### Scenario: Allowed address
- **WHEN** a turn that is otherwise valid mentions 203.0.113.7
- **THEN** it is accepted

#### Scenario: Address outside the log lines
- **WHEN** the situation or an option mentions 185.220.101.44
- **THEN** the turn is rejected

#### Scenario: Address with a port
- **WHEN** one log line mentions 198.51.100.20:443 and, in another turn, a log line mentions 185.220.101.44:443
- **THEN** the first turn is accepted and the second is rejected

#### Scenario: IPv6 or disguised address
- **WHEN** a turn mentions 2001:db8::1 or 185.220.101[.]44
- **THEN** it is rejected

#### Scenario: Text that only looks like an address
- **WHEN** an otherwise valid turn mentions the time 02:44:12, the version 1.29.3 and the resource `arn:aws:s3:::env-backups`
- **THEN** it is accepted

### Requirement: Allowed MITRE techniques
The MITRE ID of a turn SHALL be exactly one of the allowed techniques: T1078, T1190, T1195, T1552, T1530, T1567, T1486 or T1496. Sub-technique IDs SHALL be rejected.

#### Scenario: Real technique that is not on the list
- **WHEN** a turn uses T1059, a real MITRE ID that is not on the allowed list
- **THEN** it is rejected

#### Scenario: Sub-technique
- **WHEN** a turn uses T1552.001
- **THEN** it is rejected

### Requirement: Real trade-off
Every option SHALL improve at least one meter and worsen at least one. Higher is better for uptime, evidence and speed; lower is better for exposure. A change of 0 SHALL count as neither. The rule SHALL use the change written in the turn, whatever the current meters are.

#### Scenario: Exposure counts in reverse
- **WHEN** an option has uptime +10, exposure -10, evidence +5 and speed +5
- **THEN** the turn is rejected, because the option improves every meter

#### Scenario: No downside
- **WHEN** an option improves one meter and leaves the other three unchanged
- **THEN** the turn is rejected

### Requirement: Distinct options
The three options of a turn SHALL differ clearly from each other: no two options have the same text, ignoring upper and lower case and extra spaces, and every pair differs by at least 10 points in the change to at least one meter.

#### Scenario: Repeated option
- **WHEN** two options have the same text
- **THEN** the turn is rejected

#### Scenario: Same text in another case
- **WHEN** two options have the texts "Revoke the role" and "revoke  the ROLE"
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
An offline story SHALL be a full tree of 13 turns (1 for Turn 1, 3 for Turn 2, 9 for Turn 3), and every turn in it SHALL pass the same validator as live turns. A story SHALL be one JSON file, named by its ID, holding only a title, an intro, the turns and, optionally, `money`, with no blank title or intro. Each turn SHALL be keyed by the choices that lead to it, such as `AB`. A rejection SHALL list every problem with its story, branch and option. One bad story SHALL make loading fail.

#### Scenario: Check 12 - stored stories
- **WHEN** the validator checks every stored offline story
- **THEN** it accepts all of them

#### Scenario: Incomplete story
- **WHEN** a story is missing one of its Turn 3 branches
- **THEN** the story is rejected
- **AND** the rejection names the missing branch

#### Scenario: Valid story
- **WHEN** the file `cicd-token-leak.json` has a title, an intro and 13 valid turns with the keys `""`, `A` to `C` and `AA` to `CC`
- **THEN** the story loads with the ID `cicd-token-leak`, and its title, intro and turns are unchanged

#### Scenario: Unexpected branch
- **WHEN** a story has all 13 turns and one more with the key `ABC`
- **THEN** the story is rejected, and the rejection names `ABC`

#### Scenario: Turn number does not match the branch
- **WHEN** the turn with the key `B` has the number 3
- **THEN** the story is rejected, because Turn 2 is expected there

#### Scenario: Story details
- **WHEN** a story has no title, has an intro of only spaces, or has another field such as `start`
- **THEN** it is rejected, and the rejection names the field

#### Scenario: Several problems
- **WHEN** a story has no title, the branch `CB` is missing, and option B of the turn `AC` improves every meter
- **THEN** the rejection lists all three problems
- **AND** each one names the story, and the last one names branch `AC` and option B

#### Scenario: Broken story file
- **WHEN** a story file is not valid JSON
- **THEN** it is rejected, and the rejection names the story

#### Scenario: One bad story
- **WHEN** a folder has one valid story and two bad ones
- **THEN** loading fails, and the rejection lists the problems of both bad stories

### Requirement: Offline story ranks
Every stored offline story SHALL have at least one path that ends in rank S and at least one that ends in rank C, using the meters, score and rank rules of the game spec.

#### Scenario: Best and worst rank can be reached
- **WHEN** all 27 paths of each stored story are played and scored
- **THEN** every story has at least one path with rank S and at least one with rank C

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

### Requirement: Code fence around a turn
When the text of a turn is wrapped in a single Markdown code fence, the validator SHALL remove the fence before parsing the JSON. The opening line SHALL be three backticks, alone or followed by `json`, and the closing line three backticks. Only whitespace is allowed outside the fence.

#### Scenario: Fenced turn
- **WHEN** a valid turn is wrapped in one code fence, with or without the `json` label
- **THEN** it is accepted, with the same content as without the fence

#### Scenario: Text outside the fence
- **WHEN** a fenced turn has a sentence before or after the fence, such as "Here is the turn:"
- **THEN** it is rejected

#### Scenario: Fence is broken or repeated
- **WHEN** the fence is not closed, or the turn is wrapped in two fences
- **THEN** the turn is rejected

#### Scenario: Broken JSON inside a fence
- **WHEN** the JSON inside the fence has a trailing comma
- **THEN** the turn is rejected, and the comma is not removed

### Requirement: Turn number
The turn number SHALL be 1, 2 or 3, and SHALL match the turn that the run or story expects at that point.

#### Scenario: Wrong turn number
- **WHEN** Turn 2 is expected and the turn has the number 3
- **THEN** it is rejected

#### Scenario: Turn number out of range
- **WHEN** a turn has the number 0 or 4
- **THEN** it is rejected

### Requirement: Same letter in an offline story
In every stored offline story, a run that chooses the same letter in all three turns SHALL NOT end with a rank higher than B, using the meters, score and rank rules of the game spec.

#### Scenario: Always the same letter
- **WHEN** the paths A, A, A and B, B, B and C, C, C of each stored story are played and scored
- **THEN** each of them ends in rank B or C

### Requirement: No clearly better option in an offline story
In every turn of a stored offline story, no option SHALL be at least as good as another option of the same turn on all four meters. Higher is better for uptime, evidence and speed; lower is better for exposure. Equal changes SHALL count as at least as good. The rule SHALL use the changes written in the turn, whatever the current meters are.

#### Scenario: Every option has an advantage
- **WHEN** each option in each of the 13 turns of every stored story is compared with the other two options of its turn
- **THEN** each option has a better change than the other one on at least one meter

### Requirement: Lost money in an offline story
The optional field `money` of a story SHALL map full paths, such as `BAA`, to `lost` or `at_risk`. Anything else in it SHALL make the story bad.

#### Scenario: Money of a path
- **WHEN** a story has a `money` field with the path `BA`, or with the value `gone` for the path `BAA`
- **THEN** the story is rejected, and the rejection names the path

#### Scenario: Story without a money field
- **WHEN** a story has no `money` field
- **THEN** it loads, and no path has a rank cap
