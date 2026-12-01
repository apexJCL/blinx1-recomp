## Context

hor-cull's design has the measurements and the reasons for both changes.
This change moves them onto hook slots without altering what they do.

## D1. A mod, on by default

Both parts change the game only at a wide aspect: `wide_cull_scale` is 0
at 4:3, narrower, or with no layer, and each pre returns at that test. The
mod rules let a mod default on when it does nothing on the stock
configuration (`docs/runtime/mods.md`, the hud mod's precedent). The
wrappers were always on, so players keep what they had. `api->active`
lists the mod in `mods=` only while it changes something (wide, on, and
at least one part on), so a stock run still prints `mods=none`.

## D2. Hooks, not wrappers

A wrapper runs whatever the mod's state, can have no slot, and no other
mod can share its function. Hooks fix all three, at the cost of one load
and a branch per call while no mod hooks the function. The cull's pre
scales `_11` and records the scaled value. Its post puts the old value
back only if `_11` still holds the scaled one, as the wrapper did. The
flare's pre records the queue pointer, and its post nudges `[p, end)`.

## D3. State across pre and post

The pre and post share plain statics. The main game thread is the only
caller of both functions and the only reader of `cam_proj_11` (hor-cull
D-thread), neither function calls itself, and the frame callbacks run on
that thread too. An armed flag keeps a post from acting on a pre that did
nothing, or on a toggle between the two. The menu mutes the hooks at once,
from its own thread, but on_enable runs at the next frame on the game
thread: a switch-off during the cull's call skips its post, so on_enable(0)
puts `_11` back when the cull is still armed, under the post's test.

## D4. Per-release slots by name

`[mods] hook_functions` was VAs or byte signatures. PAL's two functions
differ from NTSC's from the first byte (sphere: `83 EC 18 56` vs `55 8B EC
83 EC 18`), so neither form fits both. A `name:` entry resolves through
`[pipeline] names` and the selected release map, as `XBR_VA` does. An
unplaced name gets no slot, matching the mod's `#if XBR_HAVE` guards. The
CLI also refuses a `name:` entry that the manual file defines or wraps as
`XBR_FN`/`XBR_GEN`: the `sub_X` scans cannot see those.

Such slots differ by release, so analyze writes them to
`analysis/hooks/hook_functions.json` with the release id and the entries
left unplaced, not to the tracked `config/hook_functions.json`: a PAL
analyze must leave the clone clean, as the wizard's Ensure and bench
integrate refuse a modified one. recomp refuses that file for another
release's dump.

## D5. The log

The `[HORCULL] display.aspect=W:H: visibility side planes xF` line is
kept word for word. It now prints at mod init, not at the first call:
`display.aspect` is fixed by then, and the init's `api->active` call
keeps the first `mods=` line free of the mod at 4:3.
