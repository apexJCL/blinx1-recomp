## 1. Spec

- [x] 1.1 proposal, design, spec

## 2. Code (blinx `feat/b1-stage-select`)

- [x] 2.1 `src/stage_select_logic.c/.h`: where it opens, the d-pad step, the cursor skip (pre, fix, guard), the open cursor, the label and the card
- [x] 2.2 `src/stage_select.c/.h`: the mod (API v7, v10 pad-fireable action), off by default, help and About text
- [x] 2.3 `src/main.c`: the mod in the table (7 slots)
- [x] 2.4 Names in `config/names.toml` and `config/releases/pal-v3.toml`; gen regenerated
- [x] 2.5 CMake sources, env rows, `docs/env.md`, `config.default.toml`, CHANGELOG
- [x] 2.6 `scripts/test_stage_select.py`

## 3. Checks

- [x] 3.1 `uv run pytest scripts`, ruff
- [x] 3.2 Mac build
- [x] 3.3 Metal run: opened at the main menu with the action (F7), the card names the stage, rd1-1 reaches gameplay (mode 0x89); frames in `runs/ITEM/frames/`
- [x] 3.4 Windows exe built natively on the PC (sha256 29d8f5bdce5f); BLiNX 1 has no golden.json, so no golden runs
- [x] 3.5 Review: skip the entries with the cursor instead of zeroing `stage_enable`
- [x] 3.6 Re-run the checks: pytest (109 passed, 1 skipped), ruff, Mac build; Metal run (`runs/ITEM/run4`): right from 23 lands on 28, left from 28 on 23, right from 37 on 39, down from 20 on 28, up from 28 on 23, the cursor never read 24..27 or 38; rd1-1 reaches gameplay (mode 0x89); frames 4 to 6 in `runs/ITEM/frames/`; Windows exe built natively on the PC (sha256 5e45aa4ca420)
