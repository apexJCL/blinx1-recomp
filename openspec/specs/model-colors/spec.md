# model-colors Specification

## Purpose
TBD - created by archiving change model-colors-mod. Update Purpose after archive.

## Requirements

### Requirement: The unset specular starts at zero
With the `model_colors` mod on, each call of `gfx_model_build` SHALL find
its specular colour local (`gfx_model_build_spec_slot` below the caller's
esp at entry) zeroed before the game's body runs. A stream that sets the
specular colour SHALL be unchanged.

#### Scenario: The 2-2 floater
- **WHEN** stage 2-2 runs with the defaults
- **THEN** the floater's body is blue with no black blotch, as in the
  hardware captures

### Requirement: On by default, on the menu
The mod SHALL default on, be listed on the Mods page as "Model colour fix"
with its info and a live switch, and Save SHALL keep the switch. The
switch SHALL read `RECOMP_FIX_MODEL_VERTEX_COLORS` and the old key
`fix.model_vertex_colors`.

#### Scenario: Switched off
- **WHEN** a player turns "Model colour fix" off
- **THEN** models built from then on get the original's stale specular

### Requirement: Off is the original
With the mod off, in a build without the enhancements layer, or for a
release whose names lack `gfx_model_build` or its slot (the mod is then
NULL), the game SHALL run `gfx_model_build` as the generated body alone.
Every name the mod reads SHALL sit under a plain `#if XBR_HAVE(name)`, so
each release's names scan passes.

#### Scenario: Off by env
- **WHEN** `RECOMP_FIX_MODEL_VERTEX_COLORS=0`
- **THEN** the log says `[ENHANCE] mods.model_colors.enable=off` and the
  2-2 floater is cyan again

### Requirement: Goldens hold it on
On SHALL be the golden reference: the mod SHALL report itself idle to the
`mods=` token unless the census keeps the stale word
(`model_colors_observe`), and a golden run with it off SHALL be refused.

#### Scenario: A golden run
- **WHEN** a golden runs with the defaults
- **THEN** its log has `mods=none` and `mods.model_colors.enable=on`

### Requirement: Census trace
With `RECOMP_TRACE=model_colors` the mod SHALL log one `[MODELCOL]` line
per call, and with `RECOMP_DEBUG=model_colors_observe=1` it SHALL keep the
stale word instead of zeroing it.

#### Scenario: A census run
- **WHEN** a stage loads with both set
- **THEN** each model build logs its stale words, whether its stream set
  them, and in NTSC how many of its batches got a nonzero specular
