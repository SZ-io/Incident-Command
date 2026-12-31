# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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
