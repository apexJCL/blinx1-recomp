/*
 * soften.h - fx.soften and fx.soften_intensity: the game's full-frame
 * soften (openspec change soften-mod).
 *
 * Every frame the game draws the scene into a 640x480 texture, then
 * gfx_focus_composite (sub_000A1B70) copies it to the back buffer through
 * the pixel shader psFocusBase: out = 0.5 * t0 + 0.5 * t1, the same texture
 * on both stages, with t1's u one texel to the left of t0's (the quad at
 * focus_base_quad). At 1x that is a one-pixel horizontal blur.
 *
 * The texture is a linear one, so its coordinates are guest texels, which
 * the renderer maps onto the scaled target in proportion: at render.scale n
 * the second copy lands n host pixels to the left, a half-weight ghost of
 * the frame (xemu issue 993 shows the same).
 *
 * The wrapper in recomp_manual.c moves t1's u from t0 - 1 to t0 - d for the
 * call, d the offset soften_offset gives. With the texture's linear filter
 * a pixel is then (1 - d/2) * F(x) + (d/2) * F(x - 1), x in texels at the
 * texture's resolution: d 1 is the game's, 0 a plain copy. Upscaled by n,
 * with d * n <= 1, that is (1 - dn/2) * F(x) + (dn/2) * F(x - 1 host
 * pixel), so d 1/n is the game's one-pixel soften at the host resolution
 * ("fine", stock at 1x).
 *
 * Plain C with no guest state, so scripts/test_soften.py can compile it
 * alone.
 */
#ifndef BLINX_SOFTEN_H
#define BLINX_SOFTEN_H

#include <stdint.h>

/* fx.soften's choices, in the mod's order. */
enum { SOFTEN_OFF, SOFTEN_ON, SOFTEN_FINE };

/* One vertex's t1.u for offset d (texels), as float bits, from its t0.u and
 * t1.u bits. Returns 1 and writes *out when the pair is the game's layout
 * (t1 == t0 - 1, both finite); 0, *out untouched, for anything else, which
 * the wrapper leaves alone. d is clamped to 0..1. */
int soften_tap(uint32_t t0u, uint32_t t1u, double d, uint32_t *out);

/* The four vertices of the quad at q (host memory, stride bytes apart, t0.u
 * at t0off and t1.u at t1off in each): each t1.u soften_tap moves to a new
 * value is written, its old and new bits kept in orig and ours. Returns 1
 * when any word was written, so soften_quad_restore is needed. */
int soften_quad_move(uint8_t *q, uint32_t stride, uint32_t t0off, uint32_t t1off,
                     double d, uint32_t orig[4], uint32_t ours[4]);

/* Puts orig back in each t1.u that still holds ours: a word another thread
 * wrote between the two calls is kept. */
void soften_quad_restore(uint8_t *q, uint32_t stride, uint32_t t1off,
                         const uint32_t orig[4], const uint32_t ours[4]);

/* From the soften mod (soften_mod.c: its init, then the mod frame on a
 * live change). mode is SOFTEN_*, k the intensity. Any thread. */
void soften_configure(int mode, double k);

/* The offset in texels at render scale `scale`: 0 for off, k for on, k /
 * scale for fine. 1 (the game's, nothing to move) until soften_configure,
 * so a build without the layer stays stock. Any thread. */
double soften_offset(unsigned scale);

#endif
