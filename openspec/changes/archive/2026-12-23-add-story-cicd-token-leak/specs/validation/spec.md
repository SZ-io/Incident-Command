# Spec Delta

## ADDED Requirements

### Requirement: Offline story ranks
Every stored offline story SHALL have at least one path that ends in rank S and at least one that ends in rank C, using the meters, score and rank rules of the game spec.

#### Scenario: Best and worst rank can be reached
- **WHEN** all 27 paths of each stored story are played and scored
- **THEN** every story has at least one path with rank S and at least one with rank C
