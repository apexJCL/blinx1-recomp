## 1. Spec

- [x] 1.1 proposal, design, spec

## 2. CLI (xboxrecomp-cli `feat/ITEM-hook-names`)

- [x] 2.1 `name:` entries in `[mods] hook_functions`: manifest check, analyze resolves per release, unplaced means no slot
- [x] 2.2 refuse a `name:` entry the manual file defines or wraps (`XBR_FN`/`XBR_GEN`)
- [x] 2.3 tests, `docs/manifest.md`, CHANGELOG

## 3. Code (blinx `feat/ITEM-hor-wrappers`)

- [x] 3.1 `src/wide_fix.c/.h`: the cull factor and the flare nudge
- [x] 3.2 `src/wide_mod.c/.h`: the mod (API v4), on by default
- [x] 3.3 `game.toml [mods]` (analyze resolves the `name:` slots per release into `analysis/hooks/hook_functions.json`, untracked); wrappers out of `recomp_manual.c`
- [x] 3.4 `src/main.c`, CMake sources, env row, `docs/env.md`, `config.default.toml`
- [x] 3.5 `scripts/test_wide.py` (replaces `test_hor_flare.py`)

## 4. Checks

- [x] 4.1 `uv run pytest scripts`, ruff; CLI pytest and ruff (blinx 88 passed; CLI 3673 passed, 4 skipped; ruff clean)
- [x] 4.2 analyze and recomp; Mac build (both slots placed by name, sphere returns in eax)
- [x] 4.3 4:3 A/B against main on Metal and PC D3D11: `mods=none` on both. PC from #28: 4 to 7 of 85 frames differ against main, but the same exe differs from itself by 9 between runs (movie and title idle phase only), and two repeats match each other exactly. Metal runs never repeat at the pixel level (the same exe: 95 of 112)
- [x] 4.4 16:9: `[HORCULL]` x1.3333 and `mods=wide` at init; PC frames from #28 match the old wrappers exactly (0 of 85); `RECOMP_WIDE_FIX=off` gives `mods=none` and 28 frames change, in the bands and at the flare
- [x] 4.5 build-all (active set) with the CLI branch: BLiNX 2 and BLiNX 1 pass on macOS and Windows
