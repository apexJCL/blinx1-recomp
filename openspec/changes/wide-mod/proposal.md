## Why

Two wrappers in `src/recomp_manual.c` adapt BLiNX 1 to a wide
`display.aspect` (openspec change hor-cull):

- `gfx_sphere_visible` scales the projection's `_11` for the call, so the
  bounding-sphere cull keeps objects out to the padded edges;
- `gfx_lens_flare` moves its 2D records' z one ulp up, so the toolkit's
  Hor+ does not take the flare for the HUD layer and clip it to the 4:3
  columns.

Neither is a mod, neither has a switch, and each holds its function for
good: no mod can hook it. They are the game's behaviour at a wide aspect,
not a fix for a stock-game crash, so by the mod-connectivity rules they
belong in a mod over the toolkit's mod API, with settings on the menu.


The tracker item's hud mod is not a fit: it does not exist yet, and these two are
not HUD placement. One owns 3D culling and the other keeps a scene effect
out of the HUD layer.

## What changes

- **The `wide` mod** (`src/wide_mod.c`, mod API v4), shown as "Wide screen
  fixes" on the Mods page. Its switch `mods."wide.enable"`
  (`RECOMP_WIDE_FIX`) and its parts `mods."wide.cull"` and
  `mods."wide.flare"` are all on by default and all live. The pure maths
  lives in `src/wide_fix.c`.
- **BLiNX 1's first hook slots**: `game.toml [mods] hook_functions` names
  both functions. The wrappers leave `recomp_manual.c`.
- **Hook entries by port name (CLI).** NTSC and PAL code differ: no one VA
  or signature fits both releases. So the CLI gains `name:<name>`
  entries, which analyze places at the name's address in the dump's
  release. A release whose map leaves the name unplaced gets no slot.
- `docs/env.md`, `config.default.toml` and the env row.
  `scripts/test_wide.py` replaces `scripts/test_hor_flare.py`.

## Impact

- Stock 4:3: the factor is 0, both hooks return at their first test, and
  the `mods=` line leaves the mod out. The frames are those of the build
  before the change (A/B at 4:3).
- Wide: the same cull and flare as the wrappers gave, now with switches.
- This needs a CLI with `name:` entries (xboxrecomp-cli
  `feat/ITEM-hook-names`). Until the next push round moves `[cli]`, a
  build uses the local CLI (`XBOXRECOMP_CLI_DIR`).
