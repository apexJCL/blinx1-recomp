# soften Specification

## Purpose
TBD - created by archiving change soften-mod. Update Purpose after archive.

## Requirements

### Requirement: Fine is stock at scale 1
With `fx.soften = "fine"` and intensity 1 at render scale 1, the composite
SHALL run the generated body only, with the game's quad untouched.

#### Scenario: Default at 1x
- **WHEN** the shipped config runs at `render.scale = 1`
- **THEN** every frame is byte-identical to the stock build's

### Requirement: Fine follows the scale
With `fx.soften = "fine"` at scale n > 1, t1's u SHALL be t0's minus k/n
texels for the composite call.

#### Scenario: 3x
- **WHEN** the game runs at `render.scale = 3` with the default config
- **THEN** the second tap is one host pixel to the left, and no 3-pixel ghost shows

### Requirement: On is the game's
With `fx.soften = "on"` and intensity 1, the quad SHALL keep the game's
values.

#### Scenario: Stock look
- **WHEN** a player sets `fx.soften = "on"`
- **THEN** the frame is the stock build's at every scale

### Requirement: The game's quad comes back
The wrapper SHALL move only vertices whose t1.u is t0.u - 1 and SHALL put
the game's values back after the call.

#### Scenario: Other layout
- **WHEN** a vertex's t1.u is not t0.u - 1
- **THEN** the wrapper leaves it as is

### Requirement: Off is a plain copy
With `fx.soften = "off"` and the mod on, t1's u SHALL equal t0's for the
composite call (d = 0).

#### Scenario: Sharp
- **WHEN** a player sets `fx.soften = "off"`
- **THEN** each frame is the scene's texture without the soften, at every scale

### Requirement: The switch keeps the game's soften
With `mods."soften.enable" = "off"`, the composite SHALL run with the
game's quad whatever `[fx]` says.

#### Scenario: Mod off
- **WHEN** `mods."soften.enable"` is `off` and `fx.soften` is `fine` or `off`
- **THEN** the frame is the stock build's at every scale
