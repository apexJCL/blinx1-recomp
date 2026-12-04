# wide Specification

## Purpose
TBD - created by archiving change wide-frame. Update Purpose after archive.

## Requirements

### Requirement: The loading frame spans the wide frame
With the mod and `wide.frame` on at a wide aspect, each vertex record
`gfx_shutter` queued SHALL get its x scaled by aspect/(4/3) and, when its
z is positive, finite and non-zero, z 64 ulps up. A queue run that went
back or covers over 4096 records SHALL be left alone. At 4:3 or narrower
the records SHALL be left as the game wrote them.

#### Scenario: NOW LOADING at 16:9
- **WHEN** the frame closes for NOW LOADING at 16:9 with the defaults
- **THEN** it covers the side bands as well as the 4:3 middle, and opens
  over the whole width

#### Scenario: Off
- **WHEN** `wide.frame` is off
- **THEN** the frame covers the 4:3 middle only, as before
