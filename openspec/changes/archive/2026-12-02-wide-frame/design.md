## Context

`gfx_shutter` (0xA91C0) takes no arguments. It reads the shutter's
progress (0x63EE88), its kind (0x51A074) and the fade (0x51A5E4), and
queues 4-vertex quads through `sub_00091D40` from texture group 0x24AA88
(`h_flame_all_1layer`, `h_title_flame_hikari`, `h_nowloading_xx`). Its
only other callees are `sin` (0xA3BE0), the texture binds, a colour
builder and `sub_000A8F30`, which queues through `sub_00091D40` too. Nothing
in it drains or resets the 2D queue (only `sub_00094660` and
`sub_00094800` reset it), so the records it queued are exactly
[`hud_2d_queue_ptr` at entry, at return), as for `gfx_lens_flare`.

## Decisions

### D1. Stretch, not anchor
The frame's pieces slide in from the sides and meet; their art is one
512x512 sheet. Moving the side pieces out by the pad would open gaps in
the middle when the frame is shut, and the fade quad has to cover the
whole width anyway. Scaling every x by the same factor keeps every
piece's place relative to the others and the animation's timing; the art
is 1.33x wider at 16:9. BLiNX 2's loading bands take the same `stretch`
kind in the hud-anchors change.

### D2. Centred x
The records hold x about the screen's centre: the fade quad is
-320..320 and the toolkit trace shows it at 0..640. So x * k, with no
offset. k is 1 / `wide_cull_scale`, the exact aspect ratio over 4:3, not
(640 + 2 pad) / 640: the two differ by the pad's rounding, 0.3 px at most.

### D3. Off both 2D layers
A record's z becomes oPos.w. A whole w is the toolkit's HUD layer
(`nv2a_aspect_layer_w`), and the fade's w 0.5 a flat near layer
(`nv2a_aspect_flat_w`, within 1e-6 of 1/n). Either is centred and clipped
to the 4:3 columns. One ulp (the flare's nudge) clears the first only:
at 0.5 one ulp is 1.2e-7 of w n. 64 ulps (7.6e-6) clear both, and a 2D
vertex's position does not depend on w. Off the layers the batch draws
as 3D, x + pad, unclipped, so guest x -427..1067 (16:9) lands on the
wide frame's edges.

### D4. No undo
The queue is rebuilt every frame and the records are read once, by the
2D pass after the scene, so the scaled values need no restore. A post
the menu's switch-off mutes leaves that frame's records at 4:3.

## Risks

- A future caller of `sub_00091D40` inside `gfx_shutter` that queues
  screen-space (not centred) records would be scaled about the wrong
  point. The disassembly has none today; the frame captures check it.
- The CPU rasteriser draws 4:3 only under Hor+ (hor-cull 4.3); not a
  gate.
