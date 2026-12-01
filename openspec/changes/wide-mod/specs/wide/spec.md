## ADDED Requirements

### Requirement: Stock at 4:3
At `display.aspect` 4:3 or narrower, the wide mod SHALL change no guest
memory, and the `mods=` line SHALL leave it out.

#### Scenario: Default at 4:3
- **WHEN** the shipped config runs at 4:3
- **THEN** every frame from the first gameplay dump on is byte-identical
  to the build before the change

### Requirement: The cull widens
With the mod and `wide.cull` on at a wide aspect, `gfx_sphere_visible`
SHALL run with `cam_proj_11` scaled by (4/3)/A. The game's value SHALL be
back after the call unless the game rewrote it meanwhile.

#### Scenario: 16:9
- **WHEN** the game runs at 16:9 with the defaults
- **THEN** the log has one `[HORCULL]` line with x1.3333, and objects in
  the side bands are drawn

### Requirement: The flare leaves the HUD layer
With the mod and `wide.flare` on at a wide aspect, each vertex record
`gfx_lens_flare` queued whose z is positive, finite and non-zero SHALL get
z one ulp up. A queue run that went back or covers over 4096 records SHALL
be left alone.

#### Scenario: A flare at the edge
- **WHEN** a lens flare runs past the 4:3 edge at 16:9
- **THEN** it continues into the side band

### Requirement: Off is the game's 4:3 behaviour
With the mod off, or a part off, that part's hook SHALL leave the call as
the generated body alone.

#### Scenario: Switched off
- **WHEN** a player turns "Wide screen fixes" off on the Mods page
- **THEN** objects pop in at the 4:3 edge and flares are cut there, as
  before hor-cull
