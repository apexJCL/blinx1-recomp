## Why

At a wide `display.aspect` the metal frame BLiNX 1 closes over the screen
for NOW LOADING, and opens again on the title's menus and at the start of
each stage, covers only the 4:3 middle: whatever was on screen before
stays visible in the side bands while the frame slides in and while it
holds (the user 2026-12-02: "the game menu frame and the
loading screen stay 4:3; they should adjust to the display aspect").

The frame is `gfx_shutter` (`sub_000A91C0` NTSC, `sub_000A4EC0` PAL v3).
It queues its pieces and its fade as 2D records through the same emitter
as the lens flare (`sub_00091D40`), so the toolkit's Hor+ takes them for
the HUD layer (a whole w) or a flat near layer (w 0.5), centres them and
clips them to the 4:3 columns.

## What changes

- **The `wide` mod gets a third part**, `mods."wide.frame"` ("Loading
  frame at the sides"), on by default and live like `cull` and `flare`.
  A pre and a post on `gfx_shutter` take the run of records it queued
  and, at a wide aspect, scale each vertex's x by aspect/(4/3) about the
  screen's centre and move its z 64 ulps up, off both of the toolkit's 2D
  tests (`wide_shutter_stretch` in `src/wide_fix.c`). The frame then
  closes over the whole wide frame, its art stretched horizontally, the
  `stretch` kind the hud-anchors change gives BLiNX 2's loading bands.
- **A hook slot by name**: `gfx_shutter` in `config/names.toml`,
  `config/releases/pal-v3.toml` (reviewed by hand) and `game.toml [mods]
  hook_functions`.

## Not in scope

- The pause panel and the title's menu text, which keep their 4:3 layout
  like the rest of the HUD (the HUD mod).
- The title movie behind the main menu: `display.movie` already decides
  how a movie fills a wide frame.
- Any toolkit change: the frame is game code over the mod API, as the
  flare is.

## Impact

- blinx only: `src/wide_mod.c`, `src/wide_fix.{c,h}`, `config/names.toml`,
  `config/releases/pal-v3.toml`, `game.toml`, `docs/env.md`,
  `packaging/config.default.toml`, `scripts/test_wide.py`, CHANGELOG.
- At 4:3 nothing changes: the factor is 0 and the hooks return at their
  first test. No golden applies (BLiNX 1 has no golden.json scenario for
  a wide aspect, and the stock run is unchanged).
