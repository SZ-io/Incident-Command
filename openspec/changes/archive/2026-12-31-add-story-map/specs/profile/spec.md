# Spec Delta

## MODIFIED Requirements

### Requirement: Secret medal
The API SHALL send the secret medal with its name and rule only to a user who has earned it. To every other user it SHALL send only "???" and "A secret. Find it yourself.", also when another player displays it. A try to display it before it is earned SHALL get the same answer as a medal that does not exist.

#### Scenario: Not earned
- **WHEN** Dana has no run with rank C and asks for the profile
- **THEN** the last medal is "???" with "A secret. Find it yourself."
- **AND** "You're fired" and its rule appear nowhere in the answer

#### Scenario: Earned
- **WHEN** Dana finishes `cicd-token-leak` with path A, B, B, which gives rank C, and asks for the profile
- **THEN** the last medal is "You're fired" with "Finish with rank C"

#### Scenario: Displayed by another player
- **WHEN** Dana displays You're fired, Omer has not earned it, and both open the leaderboard
- **THEN** Omer gets "???" as Dana's medal, and Dana gets "You're fired"

#### Scenario: Guessing
- **WHEN** Omer, who has not earned it, tries to display the secret medal, and then a medal that does not exist
- **THEN** both answers are the same

#### Scenario: Just earned
- **WHEN** Dana finishes the first run with rank C, and Omer finishes a first run with rank B
- **THEN** Dana's answer holds the name, the rule and a neutral effect name for the animation
- **AND** Omer's answer holds none of them

#### Scenario: Page files
- **WHEN** every page, script, style and drawing that the server gives to any visitor is searched
- **THEN** none holds the name or the rule of the secret medal, also not in a comment, a stamp, a class or a name in the code
