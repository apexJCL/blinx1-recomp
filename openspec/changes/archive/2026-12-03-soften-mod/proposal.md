## Why

The user saw a smear over the whole BLiNX 1 picture, worst at render scale
2x and 3x. It is the game's own pass, not ours: every frame
`gfx_focus_composite` (`sub_000A1B70`) copies the scene's 640x480 texture
to the back buffer through the pixel shader psFocusBase,
`out = 0.5 x t0 + 0.5 x t1`, with t1 one texel to the left of t0. At 1x
that is a one-pixel horizontal blur. The texture is a linear one, so its
coordinates are guest texels and the renderer scales them: at scale n the
second tap lands n host pixels away, a half-weight ghost of the frame. xemu
issue 993 shows the same ghosting under upscale.

The fix needs the game's quad and the game's composite, so it is a mod in
the game repo, not a toolkit change (the shared layer has no way to tell
this offset from any other texel offset a game means).

## What changes

- **The `soften` mod** (`src/soften_mod.c`, mod API v4), shown as "Soften
  filter" on the Mods page, all settings live:
  - `fx.soften`: `on` (stock), `fine` or `off`. `fine` moves the second tap
    to 1/n texel at scale n: the game's one-pixel soften at the host
    resolution, and the stock frame, byte for byte, at 1x. `off` draws a
    plain copy.
  - `fx.soften_intensity`: 0..1 step 0.05, a multiplier on the tap offset
    (1 is the game's).
- **The wrapper** on `gfx_focus_composite` in `src/recomp_manual.c` moves
  t1's u on the quad `focus_base_quad` for the call and puts the game's
  values back after. Names in `config/names.toml`; analyze and recomp emit
  the `_gen` body.
- **The maths** in `src/soften.c` (pure C), driven by
  `scripts/test_soften.py`.
- Env keys `RECOMP_SOFTEN` and `RECOMP_SOFTEN_INTENSITY` (rows in
  `src/env/recomp_env_game.h` and `docs/env.md`), and `[fx]` in
  `packaging/config.default.toml`.

**Default exception.** `fx.soften = "fine"` ships as the default, against
the rule that opt-in features default off (the user, 2026-11-07).
At scale 1, the goldens' scale, fine is the stock frame; it only changes
upscaled frames, where stock is the ghost.

## Impact

- Scale 1: no change in any mode but `off` and a non-1 intensity.
  Goldens unchanged.
- Scale 2 to 4: the default removes the ghost; `on` keeps it.
- No toolkit change. PAL v3 has no names for the composite yet, so the mod
  is absent there (follow-up).
