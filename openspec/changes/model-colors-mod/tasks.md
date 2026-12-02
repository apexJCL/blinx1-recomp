## 1. Spec

- [x] 1.1 proposal, design, spec

## 2. Code (blinx `ITEM/vertex-colors-mod`)

- [x] 2.1 `src/model_colors_mod.c`: the hook's pre zeroes the specular slot; the enable setting with the old env and key; idle to the `mods=` token
- [x] 2.2 `game.toml`: `name:gfx_model_build` hook slot, `[golden] enhance_stock`
- [x] 2.3 drop the wrapper in `recomp_manual.c` and `src/fixes/model_vertex_colors.c`; register the mod in `main.c`
- [x] 2.4 census trace and observe keys, NTSC names for them
- [x] 2.5 `docs/env.md`, `docs/playing.md`, `config.default.toml`, `scripts/test_model_colors.py`

## 3. Census

- [x] 3.1 attract demo and a spread of stages (Mac Metal, observe mode)
- [x] 3.2 A/B crops of the visible cases, fix on and off (PC D3D11)
- [x] 3.3 the diffuse local

## 4. Gates

- [x] 4.1 `uv run pytest scripts`, ruff
- [x] 4.2 Mac build
- [x] 4.3 D3D11 golden on the PC: `mods=none`, `mods.model_colors.enable=on`

## 5. Review fixes

- [x] 5.1 every name read under a plain `#if XBR_HAVE(name)` (helpers,
  stubs otherwise); a test runs the CLI's names scan on the mod sources
  against NTSC and PAL
- [x] 5.2 observe marks the mod active on the `mods=` token
- [x] 5.3 the help and docs/playing.md say a change applies from the next
  stage load
- [x] 5.4 the `enable=on` before init gap noted in design.md
