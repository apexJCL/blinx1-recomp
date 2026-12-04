## Why

The user, 2026-12-02: the wide mod's state should follow the
aspect ratio. Whenever `display.aspect` is anything other than 4:3 the
mod is on and enabled; at 4:3 it stays off. The stock 4:3 default does
not change.

Until now the "Wide screen fixes" switch was an ordinary one, on by
default: at 4:3 the Mods page said "On" while the mod did nothing, and at
16:9 a player could turn it off and get the game's 4:3 cull and flare clip
on a wide screen.

## What changes

- **Toolkit (`xboxrecomp` `feat/ITEM-mod-follows-aspect`).** A new
  descriptor setting flag, `XBOX_SET_FOLLOWS_ASPECT`, for an enable
  setting: the switch is the run's `display.aspect` (on when wider than
  4:3, off at 4:3), source `aspect`, read-only on the Mods page ("set by
  display.aspect"). A mod held off by it is not inited. The env row still
  forces it. The mod's State says "On at restart" or "Off at restart"
  once the menu's aspect crosses 4:3. Shared, so any game's wide-only mod
  can use it. `xbox_mod_setting_forced_by` names what forces a setting.
- **BLiNX 1 (`blinx` `feat/ITEM-wide-follows-aspect`).** The wide
  mod's switch takes the flag where the toolkit has it, else it stays an
  ordinary switch, so the game builds on its pinned toolkit. The parts
  (`wide.cull`, `wide.flare`) stay the player's switches. Docs, the
  defaults file, CHANGELOG and `scripts/test_wide.py`.

## Impact

- Stock 4:3: the mod is off and not inited, so its hooks are never
  registered; `mods=none` as before. Goldens run at 4:3 and must match.
- Wide: always on (unless `RECOMP_WIDE_FIX=off` or `mods.wide = false`);
  `mods=wide` with the `[HORCULL]` line, as before by default.
- BLiNX 1 gets the behaviour when its `[toolkit]` pin moves past the
  toolkit merge (next push round). Until then, a build against the local
  toolkit (`XBOXRECOMP_DIR`) has it.
