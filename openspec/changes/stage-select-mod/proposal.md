## Why

The title code holds a developers' stage select that no retail path
reaches: screen 2 of the title (`sub_00078A90`), which lists all 40
stages by their internal names and starts any of them. It is a
quick way to reach a stage for testing and for players who want to replay
one, as cat's `debug_menu` mod does for BLiNX 2. Four of its entries, the
boss rushes (24 to 27), hang the port on NOW LOADING, and entry 38 is
disabled by the game itself. Retail draws no stage names on it.

## What changes

- **The `stage_select` mod** (`src/stage_select.c`, mod API v7 or later,
  default off), "Stage select" on the Mods page. Its page gets an "Open
  the stage select" row and a status row; a host action
  `stage_select.open` (unbound) does the same. At the title's main menu
  the mod sets the title's screen to 2, so the game's own select code runs
  from there: the d-pad picks, A or START starts, B goes back.
- **Unsafe entries skipped:** as cat's `debug_menu` does, the cursor
  steps over the boss rushes and 38: before the game's d-pad step the mod
  places the cursor so the step lands on the next safe entry. The game's
  tables are not written.
- **Names on a card:** the mod's status card at the top left shows the
  index and name of the stage under the cursor, from the game's UTF-16
  label table.
- **The rules** (`src/stage_select_logic.c`): pure C, driven by
  `scripts/test_stage_select.py`.
- Names `game_mode`, `title_substate`, `pad_index`, `stage_cursor`,
  `stage_enable`, `stage_labels`, `pad_dpad_edge` and `pad_dpad_repeat` in `config/names.toml` and
  `config/releases/pal-v3.toml`; gen regenerated.
- Env keys `RECOMP_STAGE_SELECT` and `RECOMP_STAGE_SELECT_KEY` (rows in
  `src/env/recomp_env_game.h` and `docs/env.md`), a commented entry in
  `packaging/config.default.toml`, a CHANGELOG entry.

No toolkit change, no hook and no `recomp_manual.c` change.

## Impact

- Off (the default, every golden), the mod reads and writes nothing.
- On, it writes guest memory only on a request at the main menu and while
  the select shows (`stage_cursor` only), always on the guest thread.
- A toolkit before mod API v7, or a release map missing one of the names,
  builds the game without the mod.
