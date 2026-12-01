/*
 * wide_fix.h - the wide mod's maths (wide_fix.c), with no guest access, so
 * scripts/test_wide.py can run it standalone (openspec change wide-mod).
 */
#ifndef BLINX_WIDE_FIX_H
#define BLINX_WIDE_FIX_H

#include <stdint.h>

/* The factor for the projection's _11 that widens gfx_sphere_visible's side
 * planes to display.aspect aw:ah, (4/3)/(aw/ah); 0 at 4:3, narrower or
 * unset: no change. */
float wide_cull_scale(unsigned aw, unsigned ah);

/* The 2D records gfx_lens_flare queued, [p, end) in guest memory at mem
 * (0x34 bytes each): every vertex record (type 2) whose z (+0x18) is a
 * positive, finite, non-zero float moves one ulp up, off the toolkit's
 * whole-w HUD layer. Returns the records moved, or -1 when [p, end) is not
 * a plausible queue run (end before p, or over 4096 records), left alone. */
int wide_flare_nudge(uint8_t *mem, uint32_t p, uint32_t end);

#endif
