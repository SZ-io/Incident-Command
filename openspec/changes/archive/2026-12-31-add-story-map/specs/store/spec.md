# Spec Delta

## MODIFIED Requirements

### Requirement: Locked secret
For a secret that the user has not unlocked, the server SHALL send only "???" and whether it is a picture or a frame. It SHALL NOT send the name, the rule or the drawing.

#### Scenario: Both locked
- **WHEN** Omer, who has unlocked nothing, asks for the store, the profile and a finished run
- **THEN** no answer holds the name, the rule or the address of the drawing of either secret
- **AND** the store holds one secret picture and one secret frame, both named "???"

#### Scenario: One unlocked
- **WHEN** Dana has unlocked The boss but not Legend frame, and asks for the store
- **THEN** it holds The boss with its rule "Get fired in 3 different ways" and its drawing, and "???" for the frame

#### Scenario: Just unlocked
- **WHEN** Dana's third different run with rank C unlocks The boss
- **THEN** the answer to its last choice holds the name, the rule, the drawing and a neutral effect name
- **AND** the answers of Dana's first two runs held none of them

#### Scenario: Page files
- **WHEN** every page, script, style and drawing that the server gives to any visitor is searched
- **THEN** none holds the name or the rule of either secret, also not in a comment, a class or a name in the code
