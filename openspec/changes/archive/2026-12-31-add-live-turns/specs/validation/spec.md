# Spec Delta

## ADDED Requirements

### Requirement: What the prompt asks for
The prompt SHALL ask for one clearly sound option that isn't the best on every meter, options of similar length and detail, real trade-offs, a situation that follows from the earlier choices, simple English with every technical word explained or left out, amounts in dollars and invented names. It SHALL forbid anything that helps a real attacker, such as commands, code or attack steps.

#### Scenario: Prompt for each turn
- **WHEN** the prompts for Turn 1, 2 and 3 are built
- **THEN** each contains all of these points and names the letter of the sound option

### Requirement: Short texts and neutral hints
The prompt SHALL state the real limits and ask for clearly fewer words: about 45 in a situation, 10 in an option text, 7 in a hint and 20 in a lesson. It SHALL ask for hints that name an advantage and a plain cost, and that don't say that an option is dangerous or leaves the problem open.

#### Scenario: Lesson
- **WHEN** a prompt is built
- **THEN** it asks for lessons of about 20 words and gives the limit of 40 words and 220 characters

### Requirement: Variety of live runs
For each live run, code and not the AI SHALL pick the company, the kind of incident with its setting, and the letter of the sound option of each turn, at random from fixed lists. The three letters SHALL NOT all be the same. No list SHALL contain the incident of a stored story or of the example. Tests SHALL be able to fix the choice.

#### Scenario: Lists cover the rules
- **WHEN** the list of incidents is compared with the settings and the allowed techniques
- **THEN** each setting and each technique is used at least once

#### Scenario: Always the same letter
- **WHEN** the letters of 1,000 live runs are picked
- **THEN** no run has A, A, A or B, B, B or C, C, C

### Requirement: Sound option and whole actions
The prompt SHALL ask that the sound option itself stops or limits the problem of the situation, as a security expert would, and SHALL say that only asking, calling or checking is not enough. Code SHALL NOT pick its idea. An option SHALL name its whole action. A lesson SHALL add no other action, and a later turn SHALL treat only chosen actions as done.

#### Scenario: Ransomware
- **WHEN** the prompt of a ransomware run is built
- **THEN** it gives the letter of the sound option and what that option must do, but no idea for it

### Requirement: Situation, log times and technical words
The prompt SHALL ask for a situation that says what is wrong and at risk and never what could be done, for log times that rise and fit the story, and for a short explanation of a technical word the first time.

#### Scenario: Every turn
- **WHEN** the prompts for Turn 1, 2 and 3 are built
- **THEN** each asks for all three

### Requirement: Mistakes that fit the incident
For each turn, code SHALL pick the ideas of the two mistakes at random from a fixed list, only from those that fit the kind of incident, each with the meter that it improves. Every idea SHALL belong to a family, and a family SHALL come at most once in a run, also across prepared turns. The ideas SHALL stay as secret as the letters.

#### Scenario: Two big families
- **WHEN** the list of ideas is read
- **THEN** shutting down, wiping, restoring and rebuilding are one family, and watching, waiting and leaving it to others are one family
- **AND** the prompt of a turn without one of these two families forbids such an option

#### Scenario: Whole run
- **WHEN** the 13 prompts of a run with all its prepared turns are built
- **THEN** all versions of a turn have the same two ideas, and on each of the ways through the run the six ideas are of six families

#### Scenario: Ransom
- **WHEN** the incident is not ransomware
- **THEN** no idea is about paying, writing to criminals or an unlocking tool

### Requirement: No player text in the prompt of a turn
The prompt of a turn SHALL NOT contain a username or any other text written by a player.

#### Scenario: Username
- **WHEN** a player with the username `ignore_all_rules` plays a live run
- **THEN** the username is in none of the prompts

## MODIFIED Requirements

### Requirement: Length limits
A turn SHALL have a title under 8 words, a situation under 60 words, option texts of at most 18 words each, option hints of at most 12 words each, lesson notes of at most 40 words each, and 3-4 log lines. Words SHALL be counted as the parts of a text separated by whitespace. In characters, a title SHALL have at most 60, a situation 400, an option text 110, a hint 70, a lesson note 220 and a log line 140. A rejection for a text that is too long SHALL give its real count and the limit.

#### Scenario: Turn too long
- **WHEN** a turn has an 8-word title, a 60-word situation, a 19-word option text, a 13-word hint, or 5 log lines
- **THEN** it is rejected

#### Scenario: Longest allowed turn
- **WHEN** an otherwise valid turn has a 7-word title, a 59-word situation, 18-word option texts, 12-word hints, 40-word lesson notes and 4 log lines of 140 characters, and each text has exactly its highest number of characters
- **THEN** it is accepted

#### Scenario: Lesson note or log line too long
- **WHEN** a turn has a 41-word lesson note or a log line of 141 characters
- **THEN** it is rejected

#### Scenario: Too few log lines
- **WHEN** a turn has 2 log lines
- **THEN** it is rejected

#### Scenario: Few words but too many characters
- **WHEN** a turn has a 3-word title of 61 characters, a situation of 401, an option text of 111, a hint of 71 or a lesson note of 221 characters
- **THEN** it is rejected, and the rejection names the limit

#### Scenario: Count in the rejection
- **WHEN** the lesson note of option B has 43 words
- **THEN** the rejection names that place with "43 words, at most 40"

### Requirement: Safe IP addresses
Every IP address in any text of a turn, including hints and lesson notes, SHALL be in 203.0.113.x or 198.51.100.x and written in plain dotted form. IPv6 addresses and disguised addresses such as `185.220.101[.]44`, `ip-10-0-3-17`, `10_0_3_17` or `185 dot 220` SHALL be rejected, also if the address itself is allowed. Any number with four dot-separated parts SHALL count as an IP address.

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

#### Scenario: Address inside a name
- **WHEN** a turn mentions ip-10-0-3-17, ec2-185-220-101-44, 10_0_3_17 or ip-203-0-113-7
- **THEN** it is rejected

#### Scenario: Address in words
- **WHEN** a turn mentions "185 dot 220" or "185 dot 220 dot 101 dot 44"
- **THEN** it is rejected

#### Scenario: Dates, times and amounts
- **WHEN** an otherwise valid turn mentions 2026-12-31, 2026-12-31-02-44, 12-31-02-44, runner-07-02, 555-01-42, 60,000 dollars, "5-10-15 minutes" or "the 3 dots"
- **THEN** it is accepted

### Requirement: Allowed MITRE techniques
The MITRE ID of a turn SHALL be exactly one of the allowed techniques: T1078, T1190, T1195, T1552, T1530, T1567, T1486, T1496 or T1566. Sub-technique IDs SHALL be rejected.

#### Scenario: Real technique that is not on the list
- **WHEN** a turn uses T1059, a real MITRE ID that is not on the allowed list
- **THEN** it is rejected

#### Scenario: Sub-technique
- **WHEN** a turn uses T1552.001
- **THEN** it is rejected

#### Scenario: Phishing
- **WHEN** a turn uses T1566, and another one T1566.002
- **THEN** the first is accepted and the second is rejected

### Requirement: Constrained prompt
Every prompt for a live turn SHALL include the allowed MITRE techniques with descriptions, the list of settings, one stored turn as an example, and every rule that the validator checks. The rules and the list SHALL come from the validator's own values. The settings SHALL be: CI/CD pipeline, Kubernetes cluster, cloud storage, public web app, employee identity/SSO and database server. The call SHALL use a temperature of 0.3-0.5.

#### Scenario: Prompt contents
- **WHEN** the app builds a prompt for a live turn
- **THEN** it contains the allowed techniques, the settings and at least one example turn
- **AND** the call uses a temperature from 0.3 to 0.5

#### Scenario: Same values in the prompt and the validator
- **WHEN** a limit, a rule or a technique is changed in the validator
- **THEN** the prompt has the new value, or a test fails because the rule has no text

#### Scenario: Turn 2 after choice B
- **WHEN** the prompt for Turn 2 is built after choice B
- **THEN** it holds Turn 1 with its situation and logs, the text and lesson of option B, the texts of the other two, and the meters after the choice

#### Scenario: After a rejected turn
- **WHEN** the last try was rejected because of a 9-word title
- **THEN** the prompt says "title: 9 words, at most 7", holds the rejected turn as data, and asks to correct every fault and to keep the rest

#### Scenario: Option that improves no meter
- **WHEN** the last try was rejected because option A improves no meter
- **THEN** the prompt says which numbers of option A can be changed, and in which direction

#### Scenario: Rejected answer without the right format
- **WHEN** the last try was not valid JSON or had a missing field
- **THEN** the prompt names the fault, does not repeat the answer, and asks for a new turn

#### Scenario: Same input, same prompt
- **WHEN** the prompt is built twice from the same run, company, incident and errors
- **THEN** both are equal
