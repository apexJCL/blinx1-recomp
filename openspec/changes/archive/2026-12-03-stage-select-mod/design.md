## Context

The title runs as `game_mode` 0x81 (mode 1, with 0x80 set once its init
ran; the mode switch at 0x000AF246). Its screen is `title_substate`:

| value | screen |
|---|---|
| 0 | PRESS START |
| 1 | the main menu (3 items) |
| 2 | the stage select, reached by no retail code |
| 0xA | the fade after a pick, then the mode switch |

Screen 2 moves `stage_cursor` with the d-pad (mod 40), starts the entry
on A or START when `stage_enable[i]` is 1 (beeps on 0) and goes back to
screen 1 on B. Its d-pad steps (0x794E4, PAL 0x140DE) are separate ifs
on the pad's edge byte (+0x9A: 1 up -4, 2 down +4, 4 left -1, 8 right +1)
and repeat byte (+0xCE: 4 -4, 8 +4, 2 -1, 1 +1), so one frame can sum
them; the cursor then wraps once mod 40 and the A test follows. Its labels are 40 UTF-16 fields of 0x40 bytes at
`stage_labels`. It reads the pad at `pad_states + pad_index * 0x1E4`;
`pad_index` is 4 (no pad) until PRESS START binds one. The NTSC and PAL
v3 tables are equal: every entry enabled but 38 (`-----`).

## D1: Open only at the main menu

The select is opened only when `game_mode` is 0x81, the screen is 1 and
`pad_index` is below 4. At PRESS START no pad is bound yet, so the
select would read past the pad array and never take input. Inside a
stage there is no safe path back to the title. Elsewhere a request only
toasts where to go, as `debug_menu` does in cat.

## D2: Every guest write on the guest thread

The menu row and the host action only queue a request; `on_frame`, which
`xbox_mod_frame` runs on the guest thread between the pad poll and the
frame's work, makes the writes. The status row reads three dwords from
the menu thread; a stale value there only shows the wrong hint for a
frame.

## D3: Skip the unsafe entries with the cursor

The boss rushes hang on NOW LOADING and 38 is not in the
game. As cat's `debug_menu` does for BLiNX 2's menu, the cursor skips
over the five (a 64-bit mask, `SSEL_UNSAFE`): `on_frame` runs after the
pad poll and before the select's handler, so it reads the same d-pad
bytes and sums the step the handler will add (`ssel_step`). When that
step would land on a skipped entry, the mod puts `stage_cursor` one step
short of the first safe entry past it in the way it moves
(`ssel_cursor_pre`): the game's own step, with its sound, lands there,
and an A in the same frame reads a safe entry. A cursor found on a
skipped entry with no step (a poke, or a frame the handler did not run)
moves off it in the last way travelled (`ssel_cursor_fix`). Up and down
move by a row of 4 and skip by single entries in their way, so down from
20 lands on 28 and up from 28 on 23. The game's tables are never written,
so no other screen can see a change. The cursor the select opens on is
the last one if it is safe and enabled, else 0. The handler applies the
step (0x794E4) before its A test (0x79636, the enable check at 0x79667)
on every frame, so the cursor pre-placed on a skipped entry (27 for
right from 23) is never what A reads: by then the game's step has moved
it to the safe one.

Switched off while the select shows, the mod writes `title_substate` 1
(the main menu) from `on_enable`, which runs on the guest thread: an
unguarded select would let right from 23 then A start a boss rush.

## D4: Names on the status card

Retail shows only a cursor. The card (mod API v7 `status`) shows
`Stage select`, then `<index> <label>` of the entry the cursor is on
after this frame's step (never a skipped one). The label is the UTF-16 field cut at its NUL, other than ASCII shown as `?`.
The card is cleared once the select is gone. It needs the menu enabled
(closed is fine), as every status card.

## D5: The details text names refused entries

The user asked (2026-11-29) that the details text say, in these words:
"If you cannot select an entry (gets skipped over), it's because the
entry has been tested to be broken/unusable". It is kept verbatim, the
same note as BLiNX 2's `debug_menu`: it is the whole help of the
enable row (112 bytes; the menu cuts a help past 159) and ends the
descriptor's summary, so it shows both on the row and in the details.
The cursor steps over the skipped entries (D3), so the sentence says
what the player sees.

## Risks

- A map whose names are wrong would write to the wrong dwords: every
  name is checked against both XBEs and the test checks the table shapes
  in the dumps it finds.
- The skip lives in the mod: a script that pokes the screen to 2 with the
  mod off gets the stock select, boss rushes included.
- A frame where the handler does not run after the pre-placement leaves
  the cursor on a skipped entry until the next frame's fix; A that frame
  is not read either, since the handler is what reads it.
