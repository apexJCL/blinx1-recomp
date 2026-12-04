## 1. Spec

- [x] 1.1 proposal, design, spec

## 2. Code (blinx `feat/b1-bloom`)

- [x] 2.1 `src/soften.c/.h`: tap and offset maths
- [x] 2.2 `src/soften_mod.c/.h`: the mod (API v4), fine by default
- [x] 2.3 `src/recomp_manual.c`: the `gfx_focus_composite` wrapper; names in `config/names.toml`
- [x] 2.4 `src/main.c`: register the mod
- [x] 2.5 CMake sources, env rows, `docs/env.md`, `config.default.toml`
- [x] 2.6 `scripts/test_soften.py`

## 3. Checks

- [x] 3.1 `uv run pytest scripts`, ruff
- [x] 3.2 analyze and recomp; Mac build
- [x] 3.3 Metal: fine at 1x leaves the quad alone (mods=none); at 3x the ghost is gone (lag-3 -0.01)
- [x] 3.4 PC D3D11: bench golden (none: game.toml sets no golden.json); stills at 1x and 3x, on, fine and off (design D6)
- [x] 3.5 build-all (active set: all pass)
- [x] 3.6 Follow-up item: PAL v3 names

## 4. Follow-ups

- [ ] 4.1 CPU renderer: treat a render scale the backend does not apply as
  1, so fine is stock on `RECOMP_PB_BACKEND=cpu` (now a weaker soften
  above 1x). For cat/TASKS.md-style tracking; not a merge blocker.
