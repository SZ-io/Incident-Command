# Spec Delta

## MODIFIED Requirements

### Requirement: Secret frame
The secret frame Legend frame SHALL be unlocked once the user has earned these nine medals: First response, Good call, Perfect command, Always online, Evidence keeper, Locked down, Rapid response, Explorer and You're fired. A medal that is added later SHALL NOT change this rule. Its rule text SHALL be "Earn the nine original medals".

#### Scenario: Eight and nine medals
- **WHEN** Dana has earned eight of the nine medals, and then finishes a run that earns the ninth
- **THEN** Legend frame is locked before that run and unlocked by it

#### Scenario: New medal
- **WHEN** a tenth medal is added to the game and Dana has the nine but not the tenth
- **THEN** Legend frame is still unlocked for Dana

#### Scenario: Casebook does not count
- **WHEN** Dana has earned Casebook and eight of the nine original medals
- **THEN** Legend frame is still locked

#### Scenario: Unlocked before Casebook existed
- **WHEN** Dana had unlocked Legend frame before Casebook was added, and has not earned Casebook
- **THEN** Legend frame is still unlocked, and Dana can still use it

#### Scenario: Text of the unlocked frame
- **WHEN** Dana has unlocked Legend frame and opens the store
- **THEN** its card shows "Legend frame" and "Earn the nine original medals"
