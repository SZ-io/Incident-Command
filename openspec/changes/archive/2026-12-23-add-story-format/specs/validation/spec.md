# Spec Delta

## MODIFIED Requirements

### Requirement: Offline story rules
An offline story SHALL be a full tree of 13 turns (1 for Turn 1, 3 for Turn 2, 9 for Turn 3), and every turn in it SHALL pass the same validator as live turns. A story SHALL be one JSON file, named by its ID, holding only a title, an intro and the turns, with no blank title or intro. Each turn SHALL be keyed by the choices that lead to it, such as `AB`. A rejection SHALL list every problem with its story, branch and option. One bad story SHALL make loading fail.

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
