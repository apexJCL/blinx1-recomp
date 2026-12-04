## D1. In the toolkit, as a descriptor flag

The rule "on at a wide aspect, off at 4:3" needs the aspect the run uses,
which the toolkit parses just before the mods' init, and it needs the menu
to show the switch as fixed. A game-side mod cannot do either: it has no
say over its switch's value before init, and a mod that flips its own
switch (`xbox_mod_set_enabled`) would leave a menu Save writing
`wide.enable = false` at 4:3, which a later 16:9 start would read. So the
toolkit resolves the value (shared layer first), and the game only marks
its switch. Any game's wide-only mod can do the same.

## D2. What still moves it

- The env row (`RECOMP_WIDE_FIX`) still forces it, so an A/B run can have
  the mod off at 16:9 (the tracker item's check did exactly that).
- `mods."wide" = false` still holds it off: that key is the toolkit's
  per-mod kill switch, never written by the menu for a descriptor mod.
- The user files' key and its aliases are read (so they are not reported
  as unknown keys) and ignored, with one line when they disagree. A
  defaults file's value is the game's own and is not named.

## D3. Not inited at 4:3

A switch held off by the aspect cannot turn on during the run: the aspect
is a restart item. So the init rule leaves such a mod out entirely
instead of initing it dormant, and a 4:3 run registers none of its hooks
(strictly the stock path, menu on or off).

## D4. The menu

The switch reuses the env-forced path: read-only, Save skips it, the row
says "set by display.aspect". The aspect row says "applies at restart";
the mod's State follows it, "On at restart" or "Off at restart", while
the menu's aspect and the run's sit on different sides of 4:3.

## D5. The parts stay

`wide.cull`, `wide.flare` and `wide.frame` (the loading shutter,
The tracker item) keep their live switches: they are the A/B knobs for each
part, and the ticket asks only that the mod itself follow the aspect. All
three hang off the switch, so the frame too is on at a wide aspect and
idle at 4:3. All default on, so "on and enabled" holds by default.

## D6. Older toolkits

`wide_mod.c` uses the flag only under `#ifdef XBOX_SET_FOLLOWS_ASPECT`.
On the pinned toolkit (blinx2-v0.17.1) the switch is the old one, on by
default, which at 4:3 is a no-op: the change is safe to merge before the
pin moves.
