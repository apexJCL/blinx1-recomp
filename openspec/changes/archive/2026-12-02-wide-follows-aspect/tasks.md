## 1. Toolkit (`feat/ITEM-mod-follows-aspect`)

- [x] 1.1 `mod.h`: `XBOX_SET_FOLLOWS_ASPECT`, `xbox_mod_setting_forced_by`
- [x] 1.2 `mod.c`: resolve from `nv2a_host_opts()`, source `aspect`, forced; refuse the flag off the enable setting or on a one-choice enum; not inited when held off by it; the `[ENHANCE]` line says `(follows display.aspect)`
- [x] 1.3 `enhance_menu.c`: "set by display.aspect"; State "On/Off at restart" after an aspect change
- [x] 1.4 `docs/runtime/config.md`; `tests/mod_desc` cases

## 2. BLiNX 1 (`feat/ITEM-wide-follows-aspect`)

- [x] 2.1 `src/wide_mod.c`: the switch takes the flag where the toolkit has it
- [x] 2.2 `docs/env.md`, `packaging/config.default.toml`, CHANGELOG, `scripts/test_wide.py`

## 3. Checks

- [x] 3.1 toolkit ctests (200 pass, 0 FAIL; mod_desc 365 checks); blinx pytest 152 passed, ruff clean
- [x] 3.2 analyze, recomp and Mac build of BLiNX 1 against the toolkit branch; Windows exe built on the PC (bench host-win)
- [x] 3.3 4:3 (BLiNX 1 has no golden.json, so A/B as the tracker item did): the default run (`wide.enable=off (follows display.aspect)`, 1 hooked function, `mods=none`) against `RECOMP_WIDE_FIX=on` (the old path: 3 hooked, `mods=none`). PC D3D11: 32 of 110 differ, all in the intro and attract FMVs (movie phase); Metal never repeats at the pixel level. Runs `runs/ITEM/`
- [x] 3.4 16:9 headless: `wide.enable=on (follows display.aspect)`, `[HORCULL]` x1.3333, `mods=wide` on Metal and D3D11; against `RECOMP_WIDE_FIX=off` 28 of 113 PC frames differ at the sides, as in the tracker item; a user `"wide.enable" = "off"` is ignored with its line
- [x] 3.5 build-all with the toolkit branch: combined with the tracker item, BLiNX 2 and 1 macOS + native Windows pass (runs/build-all/20261202-integ1202)
- [x] 3.6 rebased on main 1315869 (the tracker item's frame part, `wide.frame`): pytest 161 passed, ruff clean; analyze, recomp, Mac build; 16:9 headless `wide.enable=on (follows display.aspect)`, `[HORCULL]` x1.3333, 4 hooked functions (cull, flare, frame and model_colors), `mods=wide`; 4:3 `wide.enable=off (follows display.aspect)`, 1 hooked function, `mods=none`. Runs `runs/ITEM-rebase/`
