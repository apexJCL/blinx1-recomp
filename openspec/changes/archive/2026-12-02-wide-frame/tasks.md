## 1. Find the frame

- [x] 1.1 Metal captures at 16:9: title, main menu, stage select, NOW
  LOADING, stage start, pause (`runs/ITEM/base-169`, `base2-169`)
- [x] 1.2 The draw: texture group 0x24AA88 pushed by `sub_000A91C0` only
  (and the static loader `sub_000A9CE0`); its queue run and callees
- [x] 1.3 PAL v3: `sub_000A4EC0` (same prologue, pushes 0x23B700, the
  same group)

## 2. The mod part

- [x] 2.1 `wide_shutter_stretch` in `src/wide_fix.c`, tests in
  `scripts/test_wide.py`
- [x] 2.2 `wide.frame` in `src/wide_mod.c`; hook slot by name; docs,
  config.default.toml, CHANGELOG
- [x] 2.3 `blinx1 analyze && blinx1 recomp` for the slot

## 3. Gates

- [x] 3.1 Mac build; `uv run pytest scripts` (158 passed), ruff check and
  format
- [x] 3.2 Metal captures before and after at 16:9 and 16:10 through the
  frame closing, holding and opening (`runs/ITEM/{before,after}-169`,
  `-1610`, sheets in `runs/ITEM/compare/`), and at 4:3: `mods=none`,
  and after vs before match as often as two runs of the stock exe do
  (107 and 123 of 574 dumps identical; the title's timing varies)
- [x] 3.2b D3D11 on the PC (native Windows), 16:9: the frame spans the
  width as on Metal (bench-logs/20261202-172410, 0/1497 presents
  mismatched)
- [x] 3.3 (moved to the tracker item) Proton on the Deck at 16:9 after the merge (runtime-adjacent:
  a mod over the toolkit's hooks)
- [x] 3.4 The user's hands-on check (done 2026-12-02 on the Mac at 16:9: full width) of the frame's animation at 16:9
