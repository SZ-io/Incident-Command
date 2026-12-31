# Spec Delta

## ADDED Requirements

### Requirement: Rare unlocks in the debrief
Five unlocks are rare: Perfect command, Casebook, You're fired, The boss and Legend frame. When the third choice of a run brings one of them for the first time, the browser SHALL play its own animation over the debrief, with its name and rule. Several SHALL play one after another, in the order of this list. All other medals SHALL keep their calm look, and the debrief SHALL show every medal and secret as before.

#### Scenario: First rank S
- **WHEN** Dana finishes `cicd-token-leak` with path A, A, C as the first run
- **THEN** the animation of Perfect command plays over the debrief, and no other
- **AND** the debrief shows all six medals of that run

#### Scenario: Two unlocks in one run
- **WHEN** Dana's third story ends with the first rank C, so that the run brings Casebook and You're fired
- **THEN** the animation of Casebook plays first and then the one of You're fired

#### Scenario: Common medals only
- **WHEN** a run earns First response and Good call, and nothing rare
- **THEN** no animation plays

#### Scenario: Earned before
- **WHEN** Dana earned Perfect command in an earlier run, also one from before the animations existed, and finishes another run with rank S
- **THEN** no animation plays

### Requirement: Rare unlocks play once
The server SHALL send the list of rare unlocks only in the answer to the choice that finished the run. In every later answer about that run the list SHALL be empty. The animation SHALL NOT play if the player has left the game before the answer arrives, and leaving the debrief SHALL end it.

#### Scenario: Refresh and saved run
- **WHEN** Dana sees the animation of Perfect command, refreshes the debrief, and later opens the run from "My runs"
- **THEN** no animation plays again, and "Medal earned" with Perfect command is shown both times

#### Scenario: Save failed first
- **WHEN** the save of a run with rank S fails, and Dana chooses again and it works
- **THEN** the animation plays once

#### Scenario: Reply is lost
- **WHEN** the server counts the third choice, the reply is lost, and Dana presses "Try again"
- **THEN** the debrief shows the medal, and no animation plays

#### Scenario: Back button
- **WHEN** Dana presses the browser's Back button before the reply arrives, or while an animation plays
- **THEN** the other page is shown without an animation and without its sound

### Requirement: Length and skipping
Each animation SHALL last about three seconds, and never more than four. A click or Escape SHALL end the one that is playing, with its sound, and the next one SHALL follow. Both SHALL be ignored in the first 500 ms of each animation. The click SHALL NOT reach a button of the debrief below.

#### Scenario: Skipping one of two
- **WHEN** Casebook and You're fired are waiting, and Dana presses Escape one second into the first
- **THEN** You're fired starts at once, and a second Escape after 500 ms shows the debrief

#### Scenario: Double click on the third choice
- **WHEN** Dana double-clicks the third choice of a run with a rare unlock
- **THEN** the animation plays and is not skipped

#### Scenario: Click over a button
- **WHEN** Dana clicks during an animation at the place of "Play again"
- **THEN** the animation ends and no new run starts

### Requirement: Safe and calm animations
No part of an animation SHALL flash more than three times in any one second, for any player and also when animations are skipped. When the browser asks for reduced motion, each rare unlock SHALL be a still card with the same picture, name and rule for the same time, without movement, flashes, shaking or sparks, and with one calm tone.

#### Scenario: Count of flashes
- **WHEN** each of the five animations is recorded and its flashes are counted
- **THEN** no window of one second has more than three

#### Scenario: Reduced motion
- **WHEN** the browser asks for reduced motion and Dana unlocks The boss
- **THEN** a still card with "The boss", its rule and its drawing is shown for about three seconds, and nothing on it moves

### Requirement: Debrief stays readable
While an animation plays, the debrief SHALL stay available to screen readers, and the animation SHALL be hidden from them, because the status line already says what was unlocked. The focus SHALL be on the score heading during and after the animations. Moving the focus into the debrief with Tab SHALL end all animations.

#### Scenario: Screen reader
- **WHEN** a run brings You're fired
- **THEN** the status line says "Medal earned: You're fired." with the other medals, and the score heading can be read while the animation plays

#### Scenario: After the animations
- **WHEN** the last animation ends by itself or is skipped
- **THEN** the focus is on the score heading

#### Scenario: Tab
- **WHEN** Dana presses Tab during the first of two animations
- **THEN** both are gone, and the focus is on the next button, which is visible

## MODIFIED Requirements

### Requirement: Page addresses
The game, "My runs", each opened saved run, the leaderboard, the profile, the store and the story map SHALL have their own address in the browser. A refresh SHALL show the page of the address, and the browser's Back and Forward buttons SHALL move between these pages. An address that is none of them SHALL show the game. If the address changes while a request is on its way, the new page SHALL be shown once that request has ended.

#### Scenario: Back button
- **WHEN** Dana goes from the debrief to "My runs", opens a run and presses the browser's Back button twice
- **THEN** "My runs" is shown first, and then the debrief

#### Scenario: Refresh on My runs
- **WHEN** Dana refreshes the page on "My runs" or on an opened run
- **THEN** the same page is shown again

#### Scenario: Leaderboard address
- **WHEN** Dana goes from "My runs" to the leaderboard, refreshes the page and presses the browser's Back button
- **THEN** the leaderboard is shown after the refresh, and "My runs" after Back

#### Scenario: Back button during a choice
- **WHEN** Dana came to Turn 2 from "My runs", chooses A and presses the browser's Back button before the reply arrives
- **THEN** the choice counts once, and "My runs" is shown after the reply

#### Scenario: Profile address
- **WHEN** Dana goes from the leaderboard to the profile, chooses a picture, refreshes the page and presses the browser's Back button
- **THEN** the profile with the new picture is shown after the refresh, and the leaderboard after Back

#### Scenario: Store address
- **WHEN** Dana goes from the profile to the store, buys an item, refreshes the page and presses the browser's Back button
- **THEN** the store with the item as owned is shown after the refresh, nothing is bought again, and the profile is shown after Back

#### Scenario: Story map address
- **WHEN** Dana goes from "My runs" to the story map, refreshes the page and presses the browser's Back button
- **THEN** the story map is shown after the refresh, and "My runs" after Back

### Requirement: Leaving a run in progress
Opening "My runs", a saved run, the leaderboard, the profile, the store or the story map SHALL NOT change or end the run in progress, and SHALL NOT need a confirm step. Returning to the game SHALL show the run at the same turn, with the last meter movement and the "You chose" line.

#### Scenario: Turn 2, My runs and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens "My runs", opens an old run and then returns to the game
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, leaderboard and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the leaderboard and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, leaderboard and Back to the game
- **WHEN** Dana is in Turn 2, opens the leaderboard, then "My runs", and presses "Back to the game"
- **THEN** the same Turn 2 is shown

#### Scenario: Server restarted in the meantime
- **WHEN** Dana is in Turn 2, opens "My runs", the server restarts and Dana presses "Back to the game"
- **THEN** the "This run is no longer available" screen is shown

#### Scenario: Turn 2, profile and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the profile, chooses a picture and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, store and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the store, buys an item and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line

#### Scenario: Turn 2, story map and back
- **WHEN** Dana chooses A in Turn 1 of `cicd-token-leak`, opens the story map from "My runs", opens a point and presses "Play"
- **THEN** Turn 2 is shown with −5, +10, +20 and +10 and the "You chose A" line
