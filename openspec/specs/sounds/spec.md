# sounds Specification

## Purpose
Give the main moments of the game a short, quiet sound that the player can turn off, without sound files and without ever getting in the way of the game.

## Requirements

### Requirement: Events with a sound
The browser SHALL play a short sound at the start of an incident, at a choice, and in the debrief when a run has just earned a common medal. Each of the five rare unlocks SHALL have its own sound. All sounds SHALL be made by code, without sound files, and SHALL be on but quiet until the player mutes them.

#### Scenario: One run
- **WHEN** Dana starts an incident, makes three choices and earns two common medals
- **THEN** the start sound plays once, the choice sound three times, and the medal sound once

#### Scenario: Rare and common together
- **WHEN** a run earns Good call and Perfect command for the first time
- **THEN** only the sound of Perfect command plays in the debrief

#### Scenario: No medal
- **WHEN** a run earns no medal and unlocks nothing
- **THEN** no sound plays in the debrief

#### Scenario: Shown again
- **WHEN** Dana refreshes the debrief of a run that earned a medal, or opens the run from "My runs"
- **THEN** no sound plays

### Requirement: No sound before the first click
The browser SHALL NOT play or prepare any sound before the player's first click or key press on the page.

#### Scenario: Page just opened
- **WHEN** Dana opens or refreshes any page of the game and presses nothing
- **THEN** no sound plays, and the browser reports no blocked sound

### Requirement: Browser without audio
If the browser has no audio, or refuses to play it, the game SHALL work as before, without an error message and without an error in the console. A sound that could not play in time SHALL be dropped, not played later.

#### Scenario: No audio at all
- **WHEN** the browser has no audio support and Dana plays a run with a rare unlock
- **THEN** every screen and the animation work, and the console has no error

#### Scenario: Audio is held back
- **WHEN** the browser holds back audio during two choices and allows it at the third
- **THEN** only the sound of the third choice plays

### Requirement: Mute button
The menu SHALL have a button named "Mute sounds" that turns all sounds off and on. It SHALL show its state to the eye and to screen readers. Muting SHALL also stop a sound that is playing. It SHALL work while a request is on its way.

#### Scenario: Mute and unmute
- **WHEN** Dana presses "Mute sounds", makes a choice, and presses the button again
- **THEN** the choice has no sound, and after the second press the choice sound plays once, so that Dana hears that sounds are on

#### Scenario: Screen reader
- **WHEN** a screen reader reaches the button while sounds are off
- **THEN** it reads "Mute sounds" as a pressed button

#### Scenario: During the loading screen
- **WHEN** Dana presses "Mute sounds" while the loading screen is shown
- **THEN** sounds are off at once, and the start of the incident goes on

### Requirement: Mute is remembered
The browser SHALL remember the mute setting after a refresh, in a new tab, after logging out and for the next user of the same browser. Nothing else SHALL be remembered with it. If the browser cannot store it, the setting SHALL last until the page is closed or refreshed.

#### Scenario: Refresh and new tab
- **WHEN** Dana mutes the sounds, refreshes the page, and then opens the game in a new tab
- **THEN** sounds are off in both

#### Scenario: Storage is blocked
- **WHEN** the browser blocks storage and Dana presses "Mute sounds"
- **THEN** sounds are off on this page, and nothing else changes
