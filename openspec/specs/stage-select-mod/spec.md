# stage-select-mod Specification

## Purpose
TBD - created by archiving change stage-select-mod. Update Purpose after archive.

## Requirements

### Requirement: The stage select is opt-in
The `stage_select` mod SHALL default to off and, off, SHALL neither read
nor write guest memory.

#### Scenario: Default
- **WHEN** neither `RECOMP_STAGE_SELECT` nor `mods."stage_select.enable"` is set
- **THEN** no row opens the select and the game is stock

### Requirement: It opens only at the main menu
On a request from the Mods page row or the `stage_select.open` action,
the mod SHALL open the game's stage select only when the title shows its
main menu with a pad bound, and SHALL otherwise toast where to go.

#### Scenario: At the main menu
- **WHEN** the mod is on and a request comes at the title's main menu
- **THEN** the title's screen becomes 2 and the game's select code runs

#### Scenario: At PRESS START
- **WHEN** a request comes at PRESS START
- **THEN** nothing is written and the toast says to press START first

### Requirement: Unsafe entries are skipped
While the select shows, the cursor SHALL never rest on entries 24 to 27
(the boss rushes) or 38: a d-pad step toward them SHALL land on the
first safe entry past them in the way it moves, wrapping mod 40. The
mod SHALL NOT write the game's enable table.

#### Scenario: Right from 23
- **WHEN** the cursor is on 23 and the player presses right
- **THEN** the cursor lands on 28

#### Scenario: Left from 28
- **WHEN** the cursor is on 28 and the player presses left
- **THEN** the cursor lands on 23

#### Scenario: Right from 37
- **WHEN** the cursor is on 37 and the player presses right
- **THEN** the cursor lands on 39

### Requirement: The card names the stage
While the select shows, the status card SHALL show the index and label
of the entry under the cursor.

#### Scenario: Cursor moves
- **WHEN** the select shows and the cursor moves to an entry
- **THEN** the status card shows that entry's index and label

### Requirement: The details text explains refused entries
The mod's details text on the Mods page (its descriptor summary) and the enable row's help, whole, SHALL
say, in these words: "If you cannot select an entry (gets skipped over),
it's because the entry has been tested to be broken/unusable".

#### Scenario: Details view
- **WHEN** the player opens the Stage select mod's details on the Mods page
- **THEN** the text includes that sentence
