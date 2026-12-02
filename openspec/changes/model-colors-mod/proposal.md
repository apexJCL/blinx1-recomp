## Why

`fix.model_vertex_colors` (BLiNX 1 main 94aeee5) zeroes
the specular colour local that `gfx_model_build` leaves unset when a
model's command stream has no specular command. Without it, our stack's
stale word (a pointer on stage 2-2) lights the 2-2 floater cyan with a
black blotch where the Xbox draws it blue.

It went in as a wrapper in `src/recomp_manual.c` and a game key read in
`main.c`. That holds the function for good (no mod can hook it), has no
place on the in-game menu, and is not where the user wants it: "I also
think it should be exposed as a mod, default ON" (2026-12-02).
The user also asked whether the bug reaches other entities, which needs a
census of the builder's calls across scenes.

## What changes

- **The `model_colors` mod** (`src/model_colors_mod.c`, mod API v4),
  shown as "Model colour fix" on the Mods page with its info and a live
  switch, `mods."model_colors.enable"`, on by default (an approved
  exception to opt-in: it fixes a bug the Xbox hides). The switch keeps
  `RECOMP_FIX_MODEL_VERTEX_COLORS` as its env and reads the old
  `fix.model_vertex_colors` as an alias. Off runs the original.
- **A hook slot by name**: `game.toml [mods] hook_functions` gains
  `name:gfx_model_build`, so NTSC (0x971F0, slot 0x64) and PAL (0x31230,
  slot 0x20) each get theirs. The wrapper leaves `recomp_manual.c`, and
  `src/fixes/model_vertex_colors.c` goes.
- **Goldens**: on is the reference (it matches the hardware captures), so
  the mod reports itself idle to the `mods=` token, and `game.toml
  [golden] enhance_stock` holds `mods.model_colors.enable = on`: a run
  with the fix off is refused as a golden.
- **A census trace**: `RECOMP_TRACE=model_colors` logs one `[MODELCOL]`
  line per call (stale words, whether the stream set each colour, and in
  NTSC the model slot, stage and how many batches got the stale
  specular). `RECOMP_DEBUG=model_colors_observe=1` keeps the stale word so
  the census sees the original. NTSC-only names for it in `names.toml`.
- `docs/env.md`, `docs/playing.md`, `config.default.toml`, the env rows,
  `scripts/test_model_colors.py`.

## Impact

- Default runs: unchanged against main 94aeee5 (the slot is zeroed at the
  same point, before the body).
- A build without the enhancements layer has no mod and runs the
  original. Every shipped build has the layer (`stock_cmake`).
- The census answers the tracker item's question; see design.md.
